import datetime
import json
from pathlib import Path

import pytest

from app.adapters.cycling_site_workout import CyclingSiteWorkoutAdapter
from app.connectors.registry import get_adapter, get_connector
from app.models.parser import parse_workout

_EXAMPLE = Path(__file__).parents[2] / "examples" / "cycling_intervals.json"


def _example() -> dict:
    return json.loads(_EXAMPLE.read_text(encoding="utf-8"))


def test_the_payload_is_the_plan_file_s_own_workout_read_back_the_same():
    """The site reads this tool's plan files, so the payload must parse to the plan:
    distance and open steps, ranges, heart rate, cadence and repeats included."""
    plan = parse_workout(_example())
    payload = CyclingSiteWorkoutAdapter().to_payload(plan).payload
    back = parse_workout(json.loads(json.dumps(payload)))
    assert (back.name, back.sport, back.description) == (
        plan.name,
        plan.sport,
        plan.description,
    )
    assert back.steps == plan.steps


def test_the_workout_s_day_goes_with_it():
    plan = parse_workout({**_example(), "date": "2026-12-24"})
    payload = CyclingSiteWorkoutAdapter().to_payload(plan).payload
    assert payload["date"] == "2026-12-24"
    assert parse_workout(payload).date == datetime.date(2026, 12, 24)
    assert (
        "date"
        not in CyclingSiteWorkoutAdapter().to_payload(parse_workout(_example())).payload
    )


def test_only_cycling_workouts_go_to_the_site():
    plan = parse_workout({**_example(), "sport": "running"})
    with pytest.raises(ValueError, match="cycling workouts only"):
        CyclingSiteWorkoutAdapter().to_payload(plan)


def test_the_site_is_registered_as_a_connector_with_its_adapter():
    assert get_connector("cycling-site").connector_name == "cycling-site"
    assert get_adapter("cycling-site").connector_name == "cycling-site"
