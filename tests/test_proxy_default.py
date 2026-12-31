"""#125 P3: forwarded addresses are trusted only from this computer and the container's own networks by default."""
from fastapi.testclient import TestClient
from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware

from app import main
from test_app import _setup_with_set, client  # noqa: F401

ROUTES = """Iface\tDestination\tGateway \tFlags\tRefCnt\tUse\tMetric\tMask\t\tMTU\tWindow\tIRTT
eth0\t00000000\t010012AC\t0003\t0\t0\t0\t00000000\t0\t0\t0
eth0\t000012AC\t00000000\t0001\t0\t0\t0\t0000FFFF\t0\t0\t0
eth1\t00040A0A\t00000000\t0001\t0\t0\t0\t00FFFFFF\t0\t0\t0
eth1\t00040A0A\t00000000\t0001\t0\t0\t0\t00FFFFFF\t0\t0\t0
lo\t0000007F\t00000000\t0001\t0\t0\t0\t000000FF\t0\t0\t0
"""


def trust_proxies(monkeypatch, hosts: list[str]) -> None:
    """Runs the app as if it had started trusting these proxy addresses."""
    entry = next(m for m in main.app.user_middleware if m.cls is ProxyHeadersMiddleware)
    monkeypatch.setitem(entry.kwargs, "trusted_hosts", hosts)
    monkeypatch.setattr(main.app, "middleware_stack", None)  # built again with them on the next request


def test_own_networks_are_read_from_the_route_table(tmp_path):
    routes = tmp_path / "route"
    routes.write_text(ROUTES)
    # The default route and loopback are left out; each network once.
    assert main.own_networks(routes) == ["172.18.0.0/16", "10.10.4.0/24"]
    assert main.own_networks(tmp_path / "missing") == []  # not Linux


def test_the_default_no_longer_trusts_the_whole_home_network(client, monkeypatch):
    from app import web
    _setup_with_set(client)
    client.get("/logout")
    trust_proxies(monkeypatch, ["127.0.0.1", "172.18.0.0/16"])  # the default in a container on 172.18.0.0/16
    head = {"X-Forwarded-For": "203.0.113.9", "Host": "testserver"}
    # A computer elsewhere on the home network can't pass on someone else's address.
    lan = TestClient(main.app, client=("192.168.1.20", 40000))
    lan.post("/login", data={"username": "misty", "password": "nope"}, headers=head)
    assert web.lockout._failures.get(("misty", "192.168.1.20")) and not web.lockout._failures.get(("misty", "203.0.113.9"))
    # The proxy on the container's own network still can.
    caddy = TestClient(main.app, client=("172.18.0.5", 40000))
    caddy.post("/login", data={"username": "misty", "password": "nope"}, headers={**head, "X-Forwarded-For": "198.51.100.7"})
    assert web.lockout._failures.get(("misty", "198.51.100.7")) and not web.lockout._failures.get(("misty", "172.18.0.5"))


def test_the_default_is_this_computer_and_the_containers_networks():
    from app import settings
    if settings.get("PROXY_IPS"):
        return  # set by hand: that list is used as it is
    assert main.PROXY_IPS.split(",") == ["127.0.0.1", *main.own_networks()]
    assert "192.168.0.0/16" not in main.PROXY_IPS and "10.0.0.0/8" not in main.PROXY_IPS
