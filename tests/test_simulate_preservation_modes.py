"""The offline comparison model of the preservation modes: deterministic, calibrated to in7, and the claims the design record makes of it.

A model, not a measurement of production: these tests pin what the record quotes (and that the model reproduces the loss measured in in7:
cycles in which the first request waited 4,751 to 5,874 s), so that a changed model cannot silently change the record's numbers.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("simulate_preservation_modes_under_test", REPO / "scripts" / "simulate_preservation_modes.py")
model = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = model                                   # a dataclass looks its module up
spec.loader.exec_module(model)


def modes(**changes):
    c = model.Conditions(**changes)
    return c, [model.summarize(n, r, c) for n, r in (("5", model.run_inline("5", c)), ("6", model.run_inline("6", c)), ("worker", model.run_worker(c)))]


def test_the_model_reproduces_the_measured_wait_of_in7_for_the_old_controller():
    _, (five, _, _) = modes()
    assert five["max_wait_before_first_request_s"] == 6000                 # 200 packs at 30 s: in7 measured 5,083 / 5,874 / 4,751 s for 144 / 200 / 169 packs
    assert five["acquisition_seconds_lost"] > 0 and five["cycles_waiting_over_120s"] >= 3


def test_the_worker_never_delays_a_first_request_beyond_its_bound_and_loses_no_acquisition():
    _, (_, previous, worker) = modes()
    assert worker["max_wait_before_first_request_s"] <= model.PRE_CYCLE and worker["acquisition_seconds_lost"] == 0
    assert previous["max_wait_before_first_request_s"] == 0 and previous["acquisition_seconds_lost"] == 0


def test_the_backlog_after_the_night_clears_no_later_with_the_worker_and_the_model_is_deterministic():
    c, (five, previous, worker) = modes()
    assert worker["hour_when_pending_first_below_50_after_08"] <= previous["hour_when_pending_first_below_50_after_08"]
    assert worker["hour_when_pending_first_below_50_after_08"] <= five["hour_when_pending_first_below_50_after_08"]
    assert worker["pending_at_end_of_day"] <= previous["pending_at_end_of_day"]
    assert modes()[1] == modes()[1]


def test_on_a_healthy_share_the_old_controller_loses_no_acquisition_and_the_worker_is_still_not_worse():
    _, (five, previous, worker) = modes(seconds_per_pack=3.0)
    assert five["acquisition_seconds_lost"] == 0
    assert worker["max_wait_before_first_request_s"] <= five["max_wait_before_first_request_s"]
    assert worker["pending_at_end_of_day"] <= previous["pending_at_end_of_day"]
