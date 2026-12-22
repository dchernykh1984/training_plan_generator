import datetime
from unittest.mock import MagicMock, patch

import pytest
import requests

from app.connectors.cycling_site import CyclingSiteConnector, site_host, site_origin
from app.credentials.base import Credentials

_SITE = "https://universalbicycle.team"
_API = f"{_SITE}/api/v1/training"
_TOKEN = "0f8e2c7a-token"


def _response(json_body=None, status=200, text="", location=""):
    response = MagicMock(ok=status < 400, status_code=status, text=text)
    response.is_redirect = 300 <= status < 400
    response.headers = {"Location": location} if location else {}
    response.json.return_value = json_body
    return response


def _connector(member=None, site=_SITE):
    connector = CyclingSiteConnector()
    connector.site, connector.member = site, member
    return connector


def _creds(token=_TOKEN, url=_SITE):
    return Credentials(login="rider", password=token, url=url)


def _logged_in(*answers, member=None, site=_SITE, creds=None, posts=()):
    """Log in against a fake Session: ``answers`` its GETs, ``posts`` its POSTs."""
    session = MagicMock()
    session.headers = {}
    session.get.side_effect = list(answers)
    session.post.side_effect = list(posts)
    connector = _connector(member, site)
    with patch("app.connectors.cycling_site.requests.Session", return_value=session):
        connector.login(creds or _creds())
    return connector, session


def test_login_sends_the_personal_token_and_reads_the_ftp_to_check_it():
    _, session = _logged_in(_response({"accepted": None}), creds=_creds(f" {_TOKEN}\n"))
    # the token as the requests' own auth: no ~/.netrc entry is read over it
    sent = session.auth(requests.Request("GET", f"{_API}/ftp").prepare())
    assert sent.headers["Authorization"] == f"Bearer {_TOKEN}"
    assert session.headers["User-Agent"] == "training-plan-generator"
    session.get.assert_called_once_with(
        f"{_API}/ftp", params={}, timeout=30, allow_redirects=False
    )


def test_a_coach_logs_in_for_the_member_they_mentor():
    _, session = _logged_in(_response({}), member=7)
    session.get.assert_called_once_with(
        f"{_API}/ftp", params={"member": 7}, timeout=30, allow_redirects=False
    )


def test_an_address_copied_from_a_page_goes_to_the_site_s_own_api():
    # A reader page's address carries its language; the API sits outside it.
    _, session = _logged_in(_response({}), site=f"{_SITE}/ru/")
    assert session.get.call_args.args[0] == f"{_API}/ftp"


@pytest.mark.parametrize(
    ("answer", "member", "said"),
    [
        (_response(status=401), None, "does not take the token of 'rider'"),
        (
            _response({"detail": "Not Found"}, 404),
            7,
            "'rider' does not mentor member 7",
        ),
        (_response(None, 404, "<!DOCTYPE html>"), 7, "has no Training API"),
        (_response(None, 404, "<!DOCTYPE html>"), None, "has no Training API"),
        (_response({"detail": "Down for a deploy"}, 503), None, "HTTP 503 Down"),
        (_response(status=301, location=f"{_SITE}/x"), None, "moved to"),
    ],
)
def test_a_refused_login_says_why(answer, member, said):
    with pytest.raises(RuntimeError, match=said):
        _logged_in(answer, member=member)


def test_an_unreachable_site_says_so():
    with pytest.raises(RuntimeError, match="could not be reached"):
        _logged_in(requests.ConnectionError("no route"))


@pytest.mark.parametrize(
    ("site", "said"),
    [
        ("universalbicycle.team", "https://host"),
        ("ftp://universalbicycle.team", "https://host"),
        ("http://universalbicycle.team", "Use https://universalbicycle.team"),
        # (review) a backslash or a user part: requests would go to evil.example
        ("https://evil.example\\@universalbicycle.team", "https://host"),
        ("https://evil.example@universalbicycle.team", "https://host"),
        ("http://[::1:8000", "https://host"),  # unreadable: refused, no traceback
        ("https://universalbicycle.team..", "https://host"),  # an empty label
        ("https://universalbicycle.team\u3000", "https://host"),  # a space in the host
    ],
)
def test_an_address_the_token_should_not_go_to_is_refused_before_any_request(
    site, said
):
    with patch("app.connectors.cycling_site.requests.Session") as session:
        with pytest.raises(RuntimeError, match=said):
            _connector(site=site).login(_creds(url=site))
    session.assert_not_called()


@pytest.mark.parametrize(
    "stored",
    ["https://universalbicycle.team.example", "https://bicycle.team", "", "team"],
)
def test_the_token_goes_only_to_the_site_its_account_was_kept_for(stored):
    # The credential is found by the host inside its address; a typed site that only
    # appears there is another site, and gets nothing.
    with patch("app.connectors.cycling_site.requests.Session") as session:
        with pytest.raises(RuntimeError, match="is kept for"):
            _connector(site="https://bicycle.team.example").login(_creds(url=stored))
    session.assert_not_called()


def test_an_account_kept_without_its_scheme_or_with_a_page_s_path_is_the_site_s():
    for stored in (
        "universalbicycle.team",
        f"{_SITE}/ru/",
        "UniversalBicycle.team",
        "https://universalbicycle.team.:443/ ",  # a trailing dot, its own port, a space
    ):
        _logged_in(_response({}), creds=_creds(url=stored))


def test_a_token_with_a_line_break_inside_is_refused_without_saying_it():
    with patch("app.connectors.cycling_site.requests.Session") as session:
        with pytest.raises(RuntimeError, match="a line break") as refused:
            _connector().login(_creds(token="SECRET-1\nSECOND"))
    assert "SECRET" not in str(refused.value)
    session.assert_not_called()


def test_the_site_s_address_and_host():
    assert site_origin(f"{_SITE}/ru/") == _SITE
    assert site_origin("http://127.0.0.1:8000/en/") == "http://127.0.0.1:8000"
    assert site_host("https://UniversalBicycle.team/ru/") == "universalbicycle.team"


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
        allow_redirects=False,
    )


def test_a_refused_workout_says_the_site_s_reason():
    connector, _ = _logged_in(
        _response({}), posts=[_response({"detail": "steps[0].w: 1 to 2000"}, 422)]
    )
    with pytest.raises(RuntimeError, match="refused 'W': HTTP 422 steps"):
        connector.upload({"name": "W", "steps": []})


def test_a_second_workout_of_a_name_and_day_in_one_run_is_not_sent():
    # The site keeps one workout of a name a day: sent, the second would replace the
    # first there, and the run would report the first as uploaded.
    day = datetime.date(2026, 12, 24)
    connector, session = _logged_in(_response({}), posts=[_response([{"id": 42}], 201)])
    assert connector.upload({"name": "Endurance"}, day) == "42"
    with pytest.raises(RuntimeError, match="sent for that day already"):
        connector.upload({"name": " Endurance "}, day)
    assert session.post.call_count == 1


def test_an_id_given_back_twice_says_the_first_was_replaced():
    # Whatever named them alike on the site, the second came back with the first
    # one's id, and the first was gone.
    connector, _ = _logged_in(
        _response({}),
        posts=[_response([{"id": 42}], 201), _response([{"id": 42}], 201)],
    )
    assert connector.upload({"name": "W"}) == "42"
    with pytest.raises(RuntimeError, match="replaced the workout of that name"):
        connector.upload({"name": "W2"})


def test_a_token_that_is_empty_or_not_ascii_is_refused_without_saying_it():
    # None: a KeePass entry with no password
    for token, said in (
        ("", "is empty"),
        (None, "is empty"),
        ("\ufeffSECRET", "outside ASCII"),
    ):
        with patch("app.connectors.cycling_site.requests.Session") as session:
            with pytest.raises(RuntimeError, match=said) as refused:
                _connector().login(_creds(token=token))
        assert "SECRET" not in str(refused.value)
        session.assert_not_called()


def test_upload_needs_a_login_first():
    with pytest.raises(RuntimeError, match="Not logged in"):
        _connector().upload({"name": "W"})


def test_a_local_site_s_token_is_not_handed_to_a_proxy():
    # (review) with HTTP_PROXY set, plain http to localhost went through the
    # proxy, the token in clear
    local = "http://127.0.0.1:8000"
    _, session = _logged_in(_response({}), site=local, creds=_creds(url=local))
    assert session.trust_env is False
    _, remote = _logged_in(_response({}))
    assert remote.trust_env is True
    # (review) a local https site keeps the environment: its CA bundle among it
    tls = "https://localhost:8443"
    _, local_tls = _logged_in(_response({}), site=tls, creds=_creds(url=tls))
    assert local_tls.trust_env is True


def test_a_host_urllib3_refuses_says_the_site_could_not_be_reached():
    # (review) urllib3's own refusal, a ValueError, ended the CLI in a traceback
    with pytest.raises(RuntimeError, match="could not be reached"):
        _logged_in(ValueError("label empty or too long"))


def test_a_netrc_entry_never_takes_the_token_s_place(tmp_path, monkeypatch):
    # (review) a ~/.netrc entry for the site, or a default one, replaced the Bearer
    # token with Basic auth: the site refused it, and the netrc password went there
    from app.connectors.cycling_site import _Bearer

    netrc = tmp_path / "netrc"
    netrc.write_text("default login someone password netrc-secret\n")
    monkeypatch.setenv("NETRC", str(netrc))
    session = requests.Session()
    session.auth = _Bearer(_TOKEN)
    sent = session.prepare_request(requests.Request("GET", f"{_API}/ftp"))
    assert sent.headers["Authorization"] == f"Bearer {_TOKEN}"
