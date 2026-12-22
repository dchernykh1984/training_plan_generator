"""WorkoutPlan -> a workout of a cycling-site Training plan file.

A site of the cycling-site project takes the plan files this tool reads, one
workout or a list, into a member's Training
(``POST /api/v1/training/workouts/import``). The payload is the workout as that
file holds it, so the site keeps it whole within its own limits: its steps' types
and names, time, distance and open steps, power, heart-rate and cadence ranges,
repeats, its day and its description. The site rides cycling workouts alone.
"""

from __future__ import annotations

from app.adapters.base import AdapterResult, PayloadAdapter
from app.models.workout import RepeatStep, Target, WorkoutPlan, WorkoutStep

_CYCLING = "cycling"


def _number(value: float) -> float | int:
    return int(value) if float(value).is_integer() else value


def _target(target: Target) -> dict:
    return {
        "type": target.type,
        "low": _number(target.low),
        "high": _number(target.high),
    }


def _step(step: WorkoutStep | RepeatStep) -> dict:
    if isinstance(step, RepeatStep):
        return {
            "type": "repeat",
            "count": step.count,
            "steps": [_step(s) for s in step.steps],
        }
    out: dict = {"type": step.type, "duration_type": step.duration_type}
    if step.name:
        out["name"] = step.name
    if step.duration_seconds is not None:
        out["duration_seconds"] = step.duration_seconds
    out["targets"] = [_target(t) for t in step.targets]
    return out


class CyclingSiteWorkoutAdapter(PayloadAdapter):
    @property
    def connector_name(self) -> str:
        return "cycling-site"

    def to_payload(self, plan: WorkoutPlan) -> AdapterResult:
        if plan.sport != _CYCLING:
            raise ValueError(
                f"The site's Training rides cycling workouts only, not {plan.sport!r}"
            )
        payload: dict = {
            "name": plan.name,
            "sport": plan.sport,
            "description": plan.description,
            "steps": [_step(s) for s in plan.steps],
        }
        if plan.date is not None:
            payload["date"] = plan.date.isoformat()
        return AdapterResult(payload=payload, warnings=[])
