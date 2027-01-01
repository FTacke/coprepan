"""Unattended operation, the pure part (decision CPD-0093): the slots of a schedule, the state of a slot, the window
authorisation record, and the status document. No file, no git, no clock and no request: everything is an argument.

A **slot** is a planned collection window of a schedule file. Its intake id is a function of its local start
(``q1-20270108T0800``), so a slot has one plan, one record, one baseline and one state directory, each written once.
What a slot's state is follows from facts on disk and in git; nothing the scheduler remembers decides it alone.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from typing import Any, Mapping, Sequence
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from . import intake, naming, quarter_release
from .canonical import record_json, sha256_bytes

SCHEDULE_SCHEMA = naming.schema_id("intake-schedule", 1)
STATUS_SCHEMA = naming.schema_id("scheduler-status", 1)
SCHEDULE_RECORDS = "config/intake/schedules"
PLAN_RECORDS = "config/intake/plans"
TASK_NAME = "coprepan-intake-scheduler"
#: The line every commit of the scheduler carries; with the two paths of a window it is what makes a commit "its own".
TRAILER = f"Scheduler: {TASK_NAME}"
#: The sentence a quarter release has to carry, word for word, among its conditions before any window is written unattended.
SCHEDULER_CONDITION = f"window records may be written and their windows started unattended by the scheduled task {TASK_NAME} (CPD-0093)"
#: The sentence that permits one repetition of a failed start, word for word among the same conditions; without it none.
REPEAT_CONDITION = "a start of the scheduled task that stopped before any publisher request may be repeated once for the same slot"
#: A tick older than this means the scheduler is not running. The consumer of the status file has to show that itself.
STALE_AFTER_MINUTES = 45
FAILED_STARTS_FOR_A_PERSON = 2

UPCOMING, OPEN, WAITING, WRITTEN, STARTING = "UPCOMING", "OPEN", "WAITING", "WRITTEN", "STARTING"
RUNNING, CLOSING, DONE = "RUNNING", "CLOSING", "DONE"
FAILED_START, ENDED_EARLY, MISSED, UNREADABLE = "FAILED_START", "ENDED_EARLY", "MISSED", "UNREADABLE"
REPEATABLE = "REPEATABLE"                            # the first start failed, and its one repetition is due
STARTABLE = (OPEN, WRITTEN, REPEATABLE)
RAN = (RUNNING, CLOSING, DONE, ENDED_EARLY)          # a window that was handed to its controller

_WEEKDAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
_KEYS = {"schema", "quarter", "timezone", "release", "collection_set", "pattern", "exceptions", "minimum_hours",
         "maximum_overrun_hours", "budget"}
_TIME = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")


@dataclass(frozen=True)
class Slot:
    intake_id: str
    start: datetime          # aware, in the schedule's time zone
    end: datetime            # aware, UTC: the start plus the slot's hours of elapsed time, across a change of the clocks
    hours: int

    @property
    def plan_path(self) -> str:
        return f"{PLAN_RECORDS}/{self.intake_id}.json"

    @property
    def record_path(self) -> str:
        return f"{intake.AUTHORIZATION_RECORDS}/{self.start.date().isoformat()}_{self.intake_id}.json"

    def as_record(self) -> dict[str, str]:
        return {"intake_id": self.intake_id, "start": self.start.isoformat(timespec="seconds"),
                "end": self.end.astimezone(self.start.tzinfo).isoformat(timespec="seconds")}


# --- the schedule ---------------------------------------------------------------------------------------------


def _hours(value: Any, name: str, *, minimum: int = 1) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise intake.IntakeStopped(f"{name} is a whole number of hours, at least {minimum}")
    return value


def _clock(value: Any) -> time:
    found = _TIME.match(value) if isinstance(value, str) else None
    if found is None:
        raise intake.IntakeStopped(f"a time of the schedule is written HH:MM, not {value!r}")
    return time(int(found.group(1)), int(found.group(2)))


def validate_schedule(schedule: Any) -> None:
    """The form of a schedule file, and that its slots follow one another without overlapping."""
    if not isinstance(schedule, Mapping) or set(schedule) != _KEYS:
        raise intake.IntakeStopped(f"a schedule has exactly the fields {sorted(_KEYS)}")
    if schedule["schema"] != SCHEDULE_SCHEMA:
        raise intake.IntakeStopped(f"not a {SCHEDULE_SCHEMA}")
    quarter_release.quarter_days(schedule["quarter"])
    try:
        ZoneInfo(schedule["timezone"])
    except (ZoneInfoNotFoundError, ValueError, TypeError) as error:
        raise intake.IntakeStopped(f"not a time zone: {schedule['timezone']!r}") from error
    if schedule["release"] is not None:
        quarter_release.release_reference({"source": {"quarter_release": schedule["release"]}})
    if not isinstance(schedule["collection_set"], str) or not schedule["collection_set"].startswith("config/intake/"):
        raise intake.IntakeStopped("a schedule names its collection set below config/intake/")
    _hours(schedule["minimum_hours"], "minimum_hours", minimum=2)
    _hours(schedule["maximum_overrun_hours"], "maximum_overrun_hours", minimum=0)
    budget = schedule["budget"]
    if not isinstance(budget, Mapping) or "duration_seconds" in budget:
        raise intake.IntakeStopped("the budget of a schedule names ceilings of the plan; the duration comes from the slot")
    for entry in schedule["pattern"]:
        if not isinstance(entry, Mapping) or set(entry) != {"weekday", "time", "hours"} or entry["weekday"] not in _WEEKDAYS:
            raise intake.IntakeStopped("a pattern entry is {weekday: mon..sun, time: HH:MM, hours: n}")
    for entry in schedule["exceptions"]:
        keys = set(entry) - {"why"} if isinstance(entry, Mapping) else set()
        if keys != {"date", "skip"} and keys != {"date", "time", "hours"} or keys == {"date", "skip"} and entry["skip"] is not True:
            raise intake.IntakeStopped("an exception is {date, skip: true} or {date, time, hours}, with or without why")
    slots(schedule, checked=True)


def slots(schedule: Mapping[str, Any], *, checked: bool = False) -> list[Slot]:
    """Every slot that begins inside the schedule's quarter, in order."""
    if not checked:
        validate_schedule(schedule)
    zone = ZoneInfo(schedule["timezone"])
    first, last = quarter_release.quarter_days(schedule["quarter"])
    number = schedule["quarter"].rsplit("-Q", 1)[1]
    by_day: dict[date, tuple[time, int]] = {}
    day = first
    while day <= last:
        for entry in schedule["pattern"]:
            if _WEEKDAYS[day.weekday()] == entry["weekday"]:
                if day in by_day:
                    raise intake.IntakeStopped("a day holds one slot")
                by_day[day] = (_clock(entry["time"]), _hours(entry["hours"], "hours"))
        day += timedelta(days=1)
    for entry in schedule["exceptions"]:
        try:
            day = date.fromisoformat(entry["date"])
        except (TypeError, ValueError) as error:
            raise intake.IntakeStopped("an exception names a date") from error
        if not first <= day <= last:
            raise intake.IntakeStopped(f"an exception outside the quarter: {entry['date']}")
        if entry.get("skip"):
            by_day.pop(day, None)
        else:
            by_day[day] = (_clock(entry["time"]), _hours(entry["hours"], "hours"))
    found: list[Slot] = []
    for day, (at, hours) in sorted(by_day.items()):
        start = datetime.combine(day, at, zone)
        end = start.astimezone(timezone.utc) + timedelta(hours=hours)
        if found and start < found[-1].end:
            raise intake.IntakeStopped(f"the slots of {found[-1].start.date()} and {day} overlap")
        found.append(Slot(f"q{number}-{day:%Y%m%d}T{at:%H%M}", start, end, hours))
    return found


def current_slot(found: Sequence[Slot], now: datetime) -> Slot | None:
    return next((slot for slot in found if slot.start <= now < slot.end), None)


def next_slot(found: Sequence[Slot], now: datetime) -> Slot | None:
    return next((slot for slot in found if slot.start > now), None)


def whole_hours(slot: Slot, now: datetime) -> int:
    """The duration a window written now gets: a late start shortens the window, the slot's end stays where it is."""
    return max(0, int((slot.end - now).total_seconds() // 3600))


# --- the state of a slot --------------------------------------------------------------------------------------


def slot_state(slot: Slot, now: datetime, *, minimum_hours: int, maximum_overrun_hours: int, intake_state: Mapping[str, Any] | None = None,
               unreadable: bool = False, armed: bool = False, starting: bool = False, written_seconds: int | None = None,
               repeatable: bool = False) -> tuple[str, str | None]:
    """``(state, reason)`` from facts. ``armed``: an arming for this slot happened (the switch was turned on for it);
    ``starting``: the process of its start is alive; ``written_seconds``: the duration of the scheduler's committed plan;
    ``repeatable``: it is proven that the failed start made no publisher request and the release permits one repetition.
    A repetition keeps to the slot like a first start; without the time for it the slot stays ``FAILED_START``, never
    ``MISSED``: it failed."""
    if unreadable:
        return UNREADABLE, "the state file of the window cannot be read"
    if intake_state is not None:
        status, finalized = intake_state.get("status"), intake_state.get("finalized")
        if finalized is not None and finalized.get("at") is None:
            return FAILED_START, intake_state.get("stopped_because")
        if status == intake.RUNNING:
            return RUNNING, None
        if status in (intake.STOPPED, intake.FAILED, intake.BLOCKED):
            return ENDED_EARLY, intake_state.get("stopped_because") or status
        return (CLOSING, None) if finalized is None else (DONE, None)
    too_short = (slot.end - now).total_seconds() < minimum_hours * 3600
    too_late = written_seconds is not None and now + timedelta(seconds=written_seconds) > slot.end + timedelta(hours=maximum_overrun_hours)
    if armed:
        if starting:
            return STARTING, None
        if not repeatable or written_seconds is None:
            return FAILED_START, "armed, and no intake came of it: the slot is closed, there is no second attempt"
        if too_short or too_late:
            return FAILED_START, "armed, and no intake came of it: the slot is closed, there is no time left in it for the repetition"
        return REPEATABLE, "armed, and stopped before any publisher request: the release permits one repetition"
    if now < slot.start:
        return UPCOMING, None
    if too_short:
        return MISSED, f"fewer than {minimum_hours} hours of the slot are left and nothing was armed"
    if written_seconds is None:
        return OPEN, None
    if too_late:
        return MISSED, f"the written window would now end more than {maximum_overrun_hours} hours after its slot"
    return WRITTEN, None


def failed_starts_in_a_row(rows: Sequence[Mapping[str, Any]], acknowledged: Sequence[str]) -> list[str]:
    """The failed slots of the unbroken run of failed starts that ends the history. A window that ran ends a run, and so
    does a person's ``resume``; a missed or a future slot is not a start and changes nothing.

    A slot counts once, whether it was armed once or twice, and it counts from its first failure on: also while its
    repetition is due or waiting. A slot that failed twice is named ``<intake_id>#2``, so that an answer given after its
    first failure does not also answer the second."""
    streak: list[str] = []
    for row in rows:
        attempts = row.get("attempts", 0)
        if row["state"] in RAN:
            streak = []
        elif row["state"] == FAILED_START or attempts and row["state"] in (REPEATABLE, WAITING):
            key = row["intake_id"] + ("#2" if attempts > 1 else "")
            streak = [] if key in acknowledged else streak + [key]
    return streak


# --- the release and the window record ------------------------------------------------------------------------


def release_refusal(release: Mapping[str, Any], *, quarter: str, day: date) -> str | None:
    """Why no window is written under this release on ``day``, or ``None``. It adds to the gate of a start, never instead of it."""
    try:
        quarter_release.validate_release(release)
    except intake.IntakeStopped as refusal:
        return f"the release is not a valid record: {refusal}"
    if release["quarter"] != quarter:
        return f"the release is for {release['quarter']}, the schedule for {quarter}"
    if not release["valid_from"] <= day.isoformat() <= release["valid_until"]:
        return f"the release is valid from {release['valid_from']} to {release['valid_until']}; the day is {day.isoformat()}"
    if SCHEDULER_CONDITION not in release["conditions"]:
        return f"the release does not let the scheduled task write windows; its conditions need the sentence: {SCHEDULER_CONDITION}"
    return None


def window_record(release: Mapping[str, Any], reference: Mapping[str, str], plan: Mapping[str, Any], *, slot: Slot, today: date,
                  latest_start: date, excluded: Sequence[str]) -> dict[str, Any]:
    """The write-once authorisation of one window, under the release and no wider than its own plan."""
    names = release["limits"]["per_window"]
    missing = [name for name in names if not plan["budget"].get(name)]
    if missing:
        raise intake.IntakeStopped(f"the plan states no {', '.join(missing)}: the window cannot state every ceiling of the release")
    return {
        "schema": intake.AUTHORIZATION_SCHEMA, "kind": intake.MODE_DELEGATED_INTAKE, "authorization_id": f"DIA-{release['release_id']}-{slot.intake_id}",
        "issued_on": today.isoformat(), "issued_by": release["issued_by"], "issued_to": release["issued_to"],
        "valid_until": min(latest_start.isoformat(), release["valid_until"]), "policy_versions": [plan["policy_version"]],
        "source": {"commission": release["source"]["commission"], "quarter_release": dict(reference),
                   "what_this_record_is": f"one window of the schedule, written by the scheduled task {TASK_NAME} under the release it names"},
        "conditions": ["exactly one window: one start under this record, and no second attempt after an arming"
                       + (", except the one repetition of a start that stopped before any publisher request" if REPEAT_CONDITION in release["conditions"] else ""),
                       *release["conditions"]],
        "intake": {"intake_id": slot.intake_id, "plan": slot.plan_path, "plan_sha256": sha256_bytes(record_json(dict(plan))),
                   "ceilings": {name: plan["budget"][name] for name in sorted(names)}, "excluded_outlets": sorted(set(excluded))},
    }


# --- the status document --------------------------------------------------------------------------------------


def status_document(*, now: datetime, quarter: str, schedule: Mapping[str, str], needs_a_person: bool, reason: str | None,
                    release: Mapping[str, Any] | None, records: Sequence[Mapping[str, Any]], rows: Sequence[Mapping[str, Any]],
                    current: str | None, upcoming: Mapping[str, Any] | None) -> dict[str, Any]:
    """``<RUNTIME>/scheduler/status.json``: a view for people and for the Observatory export. It is never the authority."""
    instant = now.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {
        "schema": STATUS_SCHEMA, "written_at": instant, "quarter": quarter, "schedule": dict(schedule),
        "scheduler": {"last_tick_at": instant, "stale_after_minutes": STALE_AFTER_MINUTES, "needs_a_person": needs_a_person, "reason": reason},
        "release": None if release is None else {"release_id": release["release_id"], "valid_until": release["valid_until"]},
        "current_slot": next((dict(row) for row in rows if row["intake_id"] == current), None),
        "next_slot": None if upcoming is None else dict(upcoming),
        "slots": [dict(row) for row in rows],
        "windows": {"used": len(records), "released": None if release is None else release["limits"]["windows_max"]},
        "requests": {"authorised": sum(record["intake"]["ceilings"]["total_requests"] for record in records),
                     "released": None if release is None else release["limits"]["total_requests_quarter"]},
    }
