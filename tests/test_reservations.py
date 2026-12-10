"""Document reservations (CPD-0058): the rule is fixed by address, window and stratum; a missing register refuses."""

from __future__ import annotations

import pytest

from coprepan import reservations as R


def record(outlet, url, at="2026-12-08T09:00:00.000000Z"):
    return {"outlet_id": outlet, "fetch_started_at": at, "request": {"requested_url": url}}


def share(register, outlet, n=4000):
    return sum(R.reserved(record(outlet, f"https://example.org/{outlet}/{i}"), register) is not None for i in range(n)) / n


def test_the_registered_reservation_draws_its_stated_shares():
    register = [dict(e, status=R.OPEN) for e in R.load()]       # closed on 2026-12-10 (CPD-0060); the rule itself stays
    assert [e["status"] for e in R.load()] == [R.CLOSED] and R.load()[0]["closure"]["decision"] == "CPD-0060"
    assert abs(share(register, "ar_perfil") - 0.35) < 0.03 and abs(share(register, "co_semana") - 0.35) < 0.03
    assert abs(share(register, "es_abc") - 0.10) < 0.02 and abs(share(register, "uy_x") - 0.05) < 0.015


def test_the_draw_depends_on_the_address_only_and_stays_inside_its_window():
    register = [dict(e, status=R.OPEN) for e in R.load()]
    url = next(f"https://www.perfil.com/{i}" for i in range(100) if R.reserved(record("ar_perfil", f"https://www.perfil.com/{i}"), register))
    assert R.reserved(record("ar_perfil", url, "2026-12-11T23:59:59.000000Z"), register) == ("RSV-2026-12-07-1", "q6_candidate")
    assert R.reserved(record("ar_perfil", url, "2026-12-07T23:59:59.000000Z"), register) is None
    assert R.reserved(record("ar_perfil", url, "2026-12-12T00:00:00.000000Z"), register) is None
    closed = [dict(register[0], status=R.CLOSED)]
    assert R.reserved(record("ar_perfil", url), closed) is None


def test_a_missing_or_foreign_register_refuses(tmp_path):
    with pytest.raises(R.ReservationError):
        R.load(tmp_path)
    (tmp_path / "config" / "validation").mkdir(parents=True)
    (tmp_path / R.PATH).write_text('{"schema": "other", "reservations": []}', encoding="utf-8")
    with pytest.raises(R.ReservationError):
        R.load(tmp_path)
