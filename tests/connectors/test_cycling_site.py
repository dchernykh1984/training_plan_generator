import datetime
from unittest.mock import MagicMock, patch

import pytest
import requests

from app.connectors.cycling_site import CyclingSiteConnector, site_host
from app.credentials.base import Credentials

_SITE = "https://universalbicycle.team"
_API = f"{_SITE}/api/v1/training"
_TOKEN = "0f8e2c7a-token"


def _response(json_body=None, status=200, text=""):
    response = MagicMock(ok=status < 400, status_code=status, text=text)
    response.json.return_value = json_body
    return response


def _connector(member=None, site=_SITE):
    connector = CyclingSiteConnector()
    connector.site, connector.member = site, member
    return connector


def _logged_in(*answers, member=None, token=_TOKEN, posts=()):
    """Log in against a fake Session: ``answers`` its GETs, ``posts`` its POSTs."""
    session = MagicMock()
    session.headers = {}
    session.get.side_effect = list(answers)
    session.post.side_effect = list(posts)
    connector = _connector(member)
    with patch("app.connectors.cycling_site.requests.Session", return_value=session):
        connector.login(Credentials(login="rider", password=token))
    return connector, session


def test_login_sends_the_personal_token_and_reads_the_ftp_to_check_it():
    _, session = _logged_in(_response({"accepted": None}), token=f" {_TOKEN}\n")
    assert session.headers["Authorization"] == f"Bearer {_TOKEN}"
    assert session.headers["User-Agent"] == "training-plan-generator"
    session.get.assert_called_once_with(f"{_API}/ftp", params={}, timeout=30)


def test_a_coach_logs_in_for_the_member_they_mentor():
    _, session = _logged_in(_response({}), member=7)
    session.get.assert_called_once_with(f"{_API}/ftp", params={"member": 7}, timeout=30)


@pytest.mark.parametrize(
    ("answer", "member", "said"),
    [
        (_response(status=401), None, "does not take the token of 'rider'"),
        (_response(status=404), 7, "'rider' does not mentor member 7"),
        (
            _response({"detail": "Down for a deploy"}, 503),
            None,
            "HTTP 503 Down for a deploy",
        ),
    ],
)
def test_a_refused_login_says_why(answer, member, said):
    with pytest.raises(RuntimeError, match=said):
        _logged_in(answer, member=member)


def test_an_unreachable_site_says_so():
    with pytest.raises(RuntimeError, match="could not be reached"):
        _logged_in(requests.ConnectionError("no route"))


def test_an_address_without_its_scheme_is_refused_before_any_request():
    with patch("app.connectors.cycling_site.requests.Session") as session:
        with pytest.raises(RuntimeError, match="https://host"):
            _connector(site="universalbicycle.team").login(Credentials("rider", _TOKEN))
    session.assert_not_called()


def test_the_site_s_host_finds_its_account_however_its_address_was_written():
    assert site_host("https://universalbicycle.team/ru/") == "universalbicycle.team"
    assert site_host("http://127.0.0.1:8000") == "127.0.0.1:8000"
    with pytest.raises(RuntimeError):
        site_host("ftp://universalbicycle.team")


def test_upload_takes_the_workout_into_the_member_s_training_on_its_day():
    connector, session = _logged_in(
        _response({}), member=7, posts=[_response([{"id": 42, "name": "W"}], 201)]
    )
    workout_id = connector.upload(
        {"name": "W", "steps": []}, datetime.date(2026, 12, 24)
    )
    assert workout_id == "42"
    session.post.assert_called_once_with(
        f"{_API}/workouts/import",
        params={"member": 7},
        json={"name": "W", "steps": [], "date": "2026-12-24"},
        timeout=30,
    )


def test_a_refused_workout_says_the_site_s_reason():
    connector, _ = _logged_in(
        _response({}), posts=[_response({"detail": "steps[0].w: 1 to 2000"}, 422)]
    )
    with pytest.raises(RuntimeError, match="refused 'W': HTTP 422 steps"):
        connector.upload({"name": "W", "steps": []})


def test_upload_needs_a_login_first():
    with pytest.raises(RuntimeError, match="Not logged in"):
        _connector().upload({"name": "W"})
