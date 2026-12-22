from __future__ import annotations

import argparse
from abc import ABC, abstractmethod
from dataclasses import dataclass
from urllib.parse import urlparse

_DEFAULT_PORTS = {"https": 443, "http": 80}


def host_of(url: str) -> str:
    """An address's host as the site's own, however it was written: lower case,
    without its scheme, path, trailing dot or the scheme's own port --
    ``https://UniversalBicycle.team:443/ru/`` is ``universalbicycle.team``; "" for
    none."""
    url = url.strip()
    try:
        address = urlparse(url if "://" in url else f"https://{url}")
        host, port = (address.hostname or "").rstrip("."), address.port
    except ValueError:  # an address urllib cannot read: an open bracket, a port
        return ""
    host = f"[{host}]" if ":" in host else host
    return (
        host if port in (None, _DEFAULT_PORTS.get(address.scheme)) else f"{host}:{port}"
    )


def best_first(entries: list, url_of, request_url: str) -> list:
    """The matched entries, one whose host is the request's own first: a host that
    merely appears in another's address is another site's."""
    return sorted(entries, key=lambda e: host_of(url_of(e)) != request_url.lower())


@dataclass(frozen=True)
class CredentialRequest:
    service: str
    url: str
    login: str | None = None


@dataclass(frozen=True)
class Credentials:
    login: str
    password: str
    # The stored account's own address: a connector whose destination is an
    # address (cycling-site) sends the password nowhere else.
    url: str = ""


class CredentialsNotFoundError(Exception):
    pass


class InvalidMasterPasswordError(Exception):
    pass


class CredentialProvider(ABC):
    @abstractmethod
    def get(self, request: CredentialRequest) -> Credentials: ...


class CredentialProviderFactory(ABC):
    @property
    @abstractmethod
    def provider_name(self) -> str: ...

    @abstractmethod
    def add_cli_args(self, parser: argparse.ArgumentParser) -> None: ...

    @abstractmethod
    def build_from_args(self, args: argparse.Namespace) -> CredentialProvider: ...
