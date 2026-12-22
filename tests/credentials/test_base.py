import pytest

from app.credentials.base import host_of


@pytest.mark.parametrize(
    ("address", "host"),
    [
        ("https://UniversalBicycle.team:443/ru/", "universalbicycle.team"),
        ("universalbicycle.team.", "universalbicycle.team"),
        (" https://universalbicycle.team/ ", "universalbicycle.team"),
        ("http://localhost:8000", "localhost:8000"),
        ("http://[::1]:8000/en/", "[::1]:8000"),
        ("https://universalbicycle.team:x", ""),
        ("", ""),
    ],
)
def test_an_address_s_host_as_the_site_s_own(address, host):
    assert host_of(address) == host
