"""A site of the cycling-site project (universalbicycle.team, say).

Workouts go into a member's Training. The site takes this tool's plan files as
they are (``POST /api/v1/training/workouts/import``) with the member's personal
API token, made on the site in the profile's "API access" card. A workout of the
same name on the same day as one already there replaces it; an undated one is
added. A coach puts workouts into the Training of a member they mentor with
their own token and the member's id (``member``).
"""

from __future__ import annotations

import datetime
from typing import Any
from urllib.parse import urlparse

import requests

from app.connectors.base import WorkoutConnector
from app.credentials.base import Credentials, host_of

_API = "/api/v1/training"
_TIMEOUT_SECONDS = 30
# A token crosses no network to this computer: plain http only there.
_LOCAL = frozenset({"localhost", "127.0.0.1", "::1"})


def site_origin(site: str) -> str:
    """The site's own address, scheme and host: the API sits there, outside a reader
    page's language path (``https://host/ru/`` is ``https://host``)."""
    needed = f"The site's address is needed as https://host, not {site!r}"
    try:
        address = urlparse(site)
        host, port = (address.hostname or "").lower(), address.port
    except ValueError:  # an address urllib cannot read: an open bracket, a port
        raise RuntimeError(needed) from None
    # Nothing but the host and its port before the path: a user part or a
    # backslash there sends a request elsewhere than the host read here.
    if (
        address.scheme not in ("http", "https")
        or not host
        or "@" in address.netloc
        or "\\" in site
        # a label left empty or a space inside: no host a request could reach
        or ".." in host
        or any(ch.isspace() for ch in host)
    ):
        raise RuntimeError(needed)
    if address.scheme == "http" and host not in _LOCAL:
        raise RuntimeError(
            f"Use https://{host}: over http the token would cross the network"
            " unencrypted"
        )
    # Built from what was read, not the address as typed.
    shown = f"[{host}]" if ":" in host else host
    return f"{address.scheme}://{shown}" + (f":{port}" if port else "")


def site_host(site: str) -> str:
    """The site's host, which also finds its account among the credentials.

    A stored credential's address is matched by containing the request's, so
    the host finds the site's account whether it was saved with its scheme, a
    slash or a language's path or without them.
    """
    return host_of(site_origin(site))


class _Bearer(requests.auth.AuthBase):
    """The token as the requests' own auth: requests then reads no ~/.netrc entry
    over it, which would send another password in its place."""

    def __init__(self, token: str) -> None:
        self._token = token

    def __call__(self, request: requests.PreparedRequest) -> requests.PreparedRequest:
        request.headers["Authorization"] = f"Bearer {self._token}"
        return request


def _json_detail(response: requests.Response) -> str | None:
    """The API's own words for an error, None for an answer that is not its JSON."""
    try:
        said = response.json()
    except ValueError:
        return None
    return str(said["detail"]) if isinstance(said, dict) and "detail" in said else None


def _detail(response: requests.Response) -> str:
    return _json_detail(response) or " ".join(response.text.split())[:200]


class CyclingSiteConnector(WorkoutConnector):
    """Uploads workouts to a member's Training on a cycling-site site.

    ``site`` is the site's address (``https://universalbicycle.team``);
    ``member``, for a coach, the id of the member whose Training takes the
    workouts. Both are set before ``login``.
    """

    def __init__(self) -> None:
        self.site = ""
        self.member: int | None = None
        self._origin = ""
        self._session: requests.Session | None = None
        # The workouts this run sent, by the id the site gave each, and their
        # names and days: the site keeps one workout of a name a day.
        self._sent: dict[str, str] = {}
        self._days: set[tuple[str, datetime.date]] = set()

    @property
    def connector_name(self) -> str:
        return "cycling-site"

    def _url(self, path: str) -> str:
        return f"{self._origin}{_API}/{path}"

    def _params(self) -> dict[str, Any]:
        return {"member": self.member} if self.member is not None else {}

    def _answer(self, response: requests.Response) -> requests.Response:
        """A redirect is not followed: a POST would come back a GET, and the token
        would go where the site sent it."""
        if response.is_redirect:
            moved = response.headers.get("Location", "")
            raise RuntimeError(f"{self._origin} moved to {moved}: use that address")
        return response

    def login(self, creds: Credentials) -> None:
        origin = site_origin(self.site)
        # The token goes only to the site its account was kept for: a host that
        # merely appears in the stored address is another site.
        if (
            not creds.url
            or not host_of(origin)
            or host_of(creds.url) != host_of(origin)
        ):
            raise RuntimeError(
                f"The account {creds.login!r} is kept for"
                f" {creds.url or 'no address'}, not {origin}"
            )
        token = (creds.password or "").strip()  # KeePass gives None for none
        # A token is printable ASCII: anything else -- a space, a line break, a
        # letter of another script -- is not one, and no header carries it.
        if not token or not all("!" <= ch <= "~" for ch in token):
            raise RuntimeError(
                f"The token of {creds.login!r} is empty or has what no token has (a"
                " space, a line break, a letter outside ASCII): keep the token alone"
                " as the password"
            )
        self._origin = origin
        session = requests.Session()
        # Plain http (a local site's alone) stays on this computer: no proxy the
        # environment names is asked to carry its token; over https the
        # environment's CA bundle is kept.
        session.trust_env = urlparse(origin).scheme == "https"
        session.auth = _Bearer(token)
        session.headers["User-Agent"] = "training-plan-generator"
        try:
            # Reading the FTP checks the token -- and a coach's right to the
            # member's Training -- and changes nothing.
            response = self._answer(
                session.get(
                    self._url("ftp"),
                    params=self._params(),
                    timeout=_TIMEOUT_SECONDS,
                    allow_redirects=False,
                )
            )
        except (
            requests.RequestException,
            ValueError,
        ) as e:  # urllib3 refuses some hosts
            raise RuntimeError(f"{origin} could not be reached: {e}") from e
        if response.status_code == 401:
            raise RuntimeError(f"{origin} does not take the token of {creds.login!r}")
        if response.status_code == 404:
            # The API's own 404 hides a member one does not mentor; any other is
            # an address with no Training API.
            if _json_detail(response) is not None and self.member is not None:
                raise RuntimeError(
                    f"{creds.login!r} does not mentor member {self.member} on {origin}"
                )
            raise RuntimeError(
                f"{origin} has no Training API: check the address, or the site is"
                " older than its Training"
            )
        if not response.ok:
            raise RuntimeError(
                f"{origin} login failed: HTTP {response.status_code} "
                f"{_detail(response)}"
            )
        self._session = session

    def upload(self, payload: dict, day: datetime.date | None = None) -> str:
        if self._session is None:
            raise RuntimeError("Not logged in; call login() first")
        body = {**payload}
        if day is not None:
            body["date"] = day.isoformat()
            # A second workout of a name on a day would replace the first there:
            # it is not sent (the site keeps one workout of a name a day).
            named = (str(payload.get("name", "")).strip(), day)
            if named in self._days:
                raise RuntimeError(
                    f"{payload.get('name')!r} on {day}: a workout of that name was"
                    " sent for that day already, and the site keeps one -- not sent"
                )
            self._days.add(named)
        response = self._answer(
            self._session.post(
                self._url("workouts/import"),
                params=self._params(),
                json=body,
                timeout=_TIMEOUT_SECONDS,
                allow_redirects=False,
            )
        )
        if not response.ok:
            raise RuntimeError(
                f"{self._origin} refused {payload.get('name')!r}: "
                f"HTTP {response.status_code} {_detail(response)}"
            )
        workout_id = str(response.json()[0]["id"])
        # The site keeps one workout of a name a day: a second one replaced the first.
        if workout_id in self._sent:
            raise RuntimeError(
                f"{payload.get('name')!r} on {day} replaced the workout of that name"
                " sent before it: the site keeps one workout of a name a day"
            )
        self._sent[workout_id] = str(payload.get("name"))
        return workout_id
