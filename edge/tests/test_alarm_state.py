"""The cab state machine and episodes: hysteresis, minimum durations, cooldowns and one alert per episode."""

from __future__ import annotations

from edge_agent.alarm.episodes import EpisodeTracker
from edge_agent.alarm.state_machine import AlarmStateMachine, Transition
from guard_contracts.config import AlarmTiming
from guard_contracts.enums import AlarmLevel, EventKind, EventType

FPS = 15.0
MICROSLEEP = [EventKind.MICROSLEEP]
PERCLOS = [EventKind.PERCLOS_HIGH]
NONE: list[EventKind] = []


def drive(
    machine: AlarmStateMachine, plan: list[tuple[float, list[EventKind]]], start: float = 0.0
) -> list[Transition]:
    """Feeds ``(seconds, active conditions)`` segments at 15 fps and returns the transitions."""
    transitions: list[Transition] = []
    t = start
    for seconds, active in plan:
        for _ in range(round(seconds * FPS)):
            transition = machine.update(t, active)
            if transition is not None:
                transitions.append(transition)
            t += 1 / FPS
    return transitions


def levels(transitions: list[Transition]) -> list[AlarmLevel]:
    return [transition.current for transition in transitions]


def test_an_alarm_condition_raises_the_alarm_on_the_same_frame() -> None:
    machine = AlarmStateMachine(AlarmTiming())
    assert machine.update(0.0, MICROSLEEP) == Transition(
        0.0, AlarmLevel.NORMAL, AlarmLevel.ALARM, (EventKind.MICROSLEEP,)
    )


def test_caution_needs_its_condition_for_the_enter_delay() -> None:
    machine = AlarmStateMachine(AlarmTiming(caution_enter_s=1.0))
    assert drive(machine, [(0.9, PERCLOS), (1.0, NONE)]) == []
    transitions = drive(machine, [(1.2, PERCLOS)], start=5.0)
    assert levels(transitions) == [AlarmLevel.CAUTION]
    assert transitions[0].t >= 6.0


def test_a_flickering_condition_gives_one_state_change_not_one_per_flicker() -> None:
    machine = AlarmStateMachine(AlarmTiming())
    flicker = [(0.4, PERCLOS), (0.2, NONE)] * 4 + [(2.0, PERCLOS)] + [(0.3, NONE), (0.3, PERCLOS)] * 10
    assert levels(drive(machine, flicker)) == [AlarmLevel.CAUTION]


def test_alarm_holds_its_minimum_time_then_steps_down_through_caution() -> None:
    timing = AlarmTiming(alarm_min_s=3.0, alarm_clear_s=2.0, caution_clear_s=15.0)
    transitions = drive(AlarmStateMachine(timing), [(0.6, MICROSLEEP), (40.0, NONE)])
    assert levels(transitions) == [AlarmLevel.ALARM, AlarmLevel.CAUTION, AlarmLevel.NORMAL]
    assert transitions[1].t - transitions[0].t >= 3.0
    assert transitions[2].t >= 0.6 + 15.0 - 1e-6


def test_a_repeat_inside_the_alarm_hold_does_not_toggle_the_cab_alarm() -> None:
    transitions = drive(AlarmStateMachine(AlarmTiming()), [(0.6, MICROSLEEP), (0.5, NONE), (0.6, MICROSLEEP)])
    assert levels(transitions) == [AlarmLevel.ALARM]


def make_tracker(cooldown: float = 60.0) -> EpisodeTracker:
    ids = iter(f"ep-{index}" for index in range(100))
    return EpisodeTracker(cooldown, lambda: next(ids))


def test_one_episode_with_repeats_is_one_alert_with_a_count() -> None:
    tracker = make_tracker()
    opened = tracker.activate(10.0, MICROSLEEP)
    repeat = tracker.activate(20.0, MICROSLEEP, retrigger=True)
    quiet = tracker.activate(21.0, MICROSLEEP)
    assert opened is not None and opened.type == EventType.EPISODE_OPENED
    assert repeat is not None and repeat.type == EventType.EPISODE_UPDATED
    assert repeat.episode_id == opened.episode_id and repeat.occurrences == 2
    assert quiet is None


def test_a_new_trigger_inside_the_cooldown_reopens_the_same_episode() -> None:
    tracker = make_tracker(cooldown=60.0)
    opened = tracker.activate(0.0, MICROSLEEP)
    cleared = tracker.clear(20.0)
    reopened = tracker.activate(70.0, MICROSLEEP, retrigger=True)
    assert opened is not None and cleared is not None and reopened is not None
    assert cleared.type == EventType.EPISODE_CLEARED
    assert reopened.type == EventType.EPISODE_UPDATED
    assert reopened.episode_id == opened.episode_id
    assert reopened.occurrences == 2


def test_after_the_cooldown_a_trigger_starts_a_new_episode() -> None:
    tracker = make_tracker(cooldown=60.0)
    first = tracker.activate(0.0, MICROSLEEP)
    tracker.clear(20.0)
    second = tracker.activate(81.0, MICROSLEEP)
    assert first is not None and second is not None
    assert second.type == EventType.EPISODE_OPENED and second.episode_id != first.episode_id


def test_an_escalating_cause_updates_the_episode_kind_to_the_most_severe() -> None:
    tracker = make_tracker()
    tracker.activate(0.0, PERCLOS)
    escalated = tracker.activate(5.0, [EventKind.PERCLOS_HIGH, EventKind.MICROSLEEP], retrigger=True)
    assert escalated is not None
    assert escalated.kind == EventKind.MICROSLEEP
    assert escalated.causes == (EventKind.PERCLOS_HIGH, EventKind.MICROSLEEP)


def test_clearing_twice_reports_once() -> None:
    tracker = make_tracker()
    tracker.activate(0.0, MICROSLEEP)
    assert tracker.clear(10.0) is not None
    assert tracker.clear(11.0) is None


def test_a_caution_that_reopens_an_episode_does_not_count_as_a_repeat() -> None:
    tracker = make_tracker(cooldown=60.0)
    tracker.activate(0.0, MICROSLEEP)
    tracker.clear(20.0)
    reopened = tracker.activate(40.0, [EventKind.SLOW_BLINKS], retrigger=False)
    assert reopened is not None and reopened.type == EventType.EPISODE_UPDATED
    assert reopened.occurrences == 1 and reopened.kind == EventKind.MICROSLEEP
