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
from app.credentials.base import Credentials

_API = "/api/v1/training"
_TIMEOUT_SECONDS = 30


def site_host(site: str) -> str:
    """The site's host, which also finds its account among the credentials.

    A stored credential's address is matched by containing the request's, so
    the host finds the site's account whether it was saved with its scheme, a
    slash or a language's path or without them.
    """
    address = urlparse(site)
    if address.scheme not in ("http", "https") or not address.netloc:
        raise RuntimeError(
            f"The site's address is needed as https://host, not {site!r}"
        )
    return address.netloc


def _detail(response: requests.Response) -> str:
    try:
        said = response.json().get("detail")
    except ValueError, AttributeError:
        said = None
    return str(said) if said else response.text[:200]


class CyclingSiteConnector(WorkoutConnector):
    """Uploads workouts to a member's Training on a cycling-site site.

    ``site`` is the site's address (``https://universalbicycle.team``);
    ``member``, for a coach, the id of the member whose Training takes the
    workouts. Both are set before ``login``.
    """

    def __init__(self) -> None:
        self.site = ""
        self.member: int | None = None
        self._session: requests.Session | None = None

    @property
    def connector_name(self) -> str:
        return "cycling-site"

    def _url(self, path: str) -> str:
        return f"{self.site.rstrip('/')}{_API}/{path}"

    def _params(self) -> dict[str, Any]:
        return {"member": self.member} if self.member is not None else {}

    def login(self, creds: Credentials) -> None:
        site_host(self.site)
        session = requests.Session()
        # A token has no whitespace: a pasted trailing space would only cause a 401.
        session.headers["Authorization"] = f"Bearer {creds.password.strip()}"
        session.headers["User-Agent"] = "training-plan-generator"
        try:
            # Reading the FTP checks the token -- and a coach's right to the
            # member's Training -- and changes nothing.
            response = session.get(
                self._url("ftp"), params=self._params(), timeout=_TIMEOUT_SECONDS
            )
        except requests.RequestException as e:
            raise RuntimeError(f"{self.site} could not be reached: {e}") from e
        if response.status_code == 401:
            raise RuntimeError(
                f"{self.site} does not take the token of {creds.login!r}"
            )
        if response.status_code == 404 and self.member is not None:
            raise RuntimeError(
                f"{creds.login!r} does not mentor member {self.member} on {self.site}"
            )
        if not response.ok:
            raise RuntimeError(
                f"{self.site} login failed: HTTP {response.status_code} "
                f"{_detail(response)}"
            )
        self._session = session

    def upload(self, payload: dict, day: datetime.date | None = None) -> str:
        if self._session is None:
            raise RuntimeError("Not logged in; call login() first")
        body = {**payload}
        if day is not None:
            body["date"] = day.isoformat()
        response = self._session.post(
            self._url("workouts/import"),
            params=self._params(),
            json=body,
            timeout=_TIMEOUT_SECONDS,
        )
        if not response.ok:
            raise RuntimeError(
                f"{self.site} refused {payload.get('name')!r}: "
                f"HTTP {response.status_code} {_detail(response)}"
            )
        return str(response.json()[0]["id"])
