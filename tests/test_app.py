import pytest
import requests

import app as webapp

SAMPLE_REPLY = {
    "ietf-interfaces:interfaces": {
        "interface": [
            {
                "name": "GigabitEthernet1",
                "description": "WAN link",
                "enabled": True,
                "ietf-ip:ipv4": {"address": [{"ip": "192.168.1.129", "netmask": "255.255.255.0"}]},
            },
            {
                "name": "GigabitEthernet2",
                "enabled": False,
                "ietf-ip:ipv4": {"address": [{"ip": "10.0.0.1", "netmask": "255.255.255.252"}]},
            },
            {"name": "GigabitEthernet3", "enabled": True, "ietf-ip:ipv4": {}},
            {"name": "Loopback0", "enabled": True},
        ]
    }
}


@pytest.mark.parametrize(
    "netmask, expected",
    [("255.255.255.0", 24), ("255.255.255.252", 30), ("255.0.0.0", 8), ("0.0.0.0", 0), ("255.255.255.255", 32)],
)
def test_netmask_to_cidr(netmask, expected):
    assert webapp.netmask_to_cidr(netmask) == expected


@pytest.mark.parametrize("netmask", ["255.0.255.0", "255.255.255", "not-a-mask"])
def test_netmask_to_cidr_rejects_invalid(netmask):
    with pytest.raises(ValueError):
        webapp.netmask_to_cidr(netmask)


def test_parse_interfaces_keeps_only_ipv4_interfaces():
    result = webapp.parse_interfaces(SAMPLE_REPLY)
    assert [i["name"] for i in result] == ["GigabitEthernet1", "GigabitEthernet2"]
    assert result[0] == {
        "name": "GigabitEthernet1",
        "description": "WAN link",
        "ip": "192.168.1.129",
        "netmask": "255.255.255.0",
        "cidr": 24,
        "enabled": True,
    }
    assert result[1]["description"] == ""
    assert result[1]["enabled"] is False


def test_parse_interfaces_handles_empty_reply():
    assert webapp.parse_interfaces({}) == []


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("ROUTER_HOST", "198.51.100.1")
    monkeypatch.setenv("ROUTER_USERNAME", "user")
    monkeypatch.setenv("ROUTER_PASSWORD", "pass")
    webapp.app.config["TESTING"] = True
    return webapp.app.test_client()


def test_index_shows_interfaces(client, monkeypatch):
    monkeypatch.setattr(webapp, "fetch_interfaces", lambda settings: webapp.parse_interfaces(SAMPLE_REPLY))
    response = client.get("/")
    assert response.status_code == 200
    page = response.get_data(as_text=True)
    assert "GigabitEthernet1" in page
    assert "/24" in page
    assert 'class="down"' in page


def test_index_reports_unreachable_router(client, monkeypatch):
    def fail(settings):
        raise requests.exceptions.ConnectTimeout("timed out")

    monkeypatch.setattr(webapp, "fetch_interfaces", fail)
    response = client.get("/")
    assert response.status_code == 502
    assert "Could not get interface data" in response.get_data(as_text=True)


def test_index_reports_missing_settings(monkeypatch):
    monkeypatch.delenv("ROUTER_HOST", raising=False)
    monkeypatch.delenv("ROUTER_USERNAME", raising=False)
    response = webapp.app.test_client().get("/")
    assert response.status_code == 500
    assert ".env.example" in response.get_data(as_text=True)


def test_fetch_interfaces_uses_settings(monkeypatch):
    captured = {}

    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return SAMPLE_REPLY

    def fake_get(url, **kwargs):
        captured["url"] = url
        captured.update(kwargs)
        return FakeResponse()

    monkeypatch.setattr(webapp.requests, "get", fake_get)
    settings = {
        "host": "198.51.100.1",
        "url": "https://198.51.100.1/restconf/data/ietf-interfaces:interfaces",
        "username": "user",
        "password": "pass",
        "verify_tls": False,
        "timeout": 5.0,
    }
    result = webapp.fetch_interfaces(settings)
    assert len(result) == 2
    assert captured["auth"] == ("user", "pass")
    assert captured["verify"] is False
    assert captured["timeout"] == 5.0
