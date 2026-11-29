##
## Flask web app that uses RESTCONF to show the IPv4 interfaces
## of a Cisco IOS XE router (for example a CSR1000v / Cat8000v).
##
## Connection settings come from environment variables or a .env
## file (see .env.example), so no passwords live in the code.
##
import os

import requests
import urllib3
from flask import Flask, render_template

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # python-dotenv is optional
    pass

app = Flask(__name__)

HEADERS = {
    "Accept": "application/yang-data+json",
    "Content-type": "application/yang-data+json",
}


def env_flag(name, default=False):
    """Read a true/false setting from an environment variable."""
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in ("1", "true", "yes", "on")


def get_settings():
    """Collect the router connection settings from the environment."""
    host = os.environ.get("ROUTER_HOST", "").strip()
    return {
        "host": host,
        "url": "https://{}/restconf/data/ietf-interfaces:interfaces".format(host),
        "username": os.environ.get("ROUTER_USERNAME", ""),
        "password": os.environ.get("ROUTER_PASSWORD", ""),
        # Lab routers usually have self-signed certificates, so
        # certificate checking can be turned off with ROUTER_VERIFY_TLS=false.
        "verify_tls": env_flag("ROUTER_VERIFY_TLS", default=True),
        "timeout": float(os.environ.get("ROUTER_TIMEOUT", "10")),
    }


def netmask_to_cidr(netmask):
    """Convert a dotted netmask (255.255.255.0) to a prefix length (24)."""
    octets = netmask.split(".")
    if len(octets) != 4:
        raise ValueError("Invalid netmask: {}".format(netmask))
    bits = "".join(format(int(octet), "08b") for octet in octets)
    if "01" in bits:  # ones must be contiguous, e.g. 255.0.255.0 is invalid
        raise ValueError("Invalid netmask: {}".format(netmask))
    return bits.count("1")


def parse_interfaces(data):
    """Pull the interfaces that have an IPv4 address out of the RESTCONF reply."""
    interfaces = data.get("ietf-interfaces:interfaces", {}).get("interface", [])
    results = []
    for interface in interfaces:
        addresses = interface.get("ietf-ip:ipv4", {}).get("address", [])
        if not addresses:
            continue
        ip_address = addresses[0].get("ip", "")
        netmask = addresses[0].get("netmask", "")
        try:
            cidr = netmask_to_cidr(netmask)
        except ValueError:
            cidr = None
        results.append(
            {
                "name": interface.get("name", ""),
                "description": interface.get("description", ""),
                "ip": ip_address,
                "netmask": netmask,
                "cidr": cidr,
                "enabled": bool(interface.get("enabled", False)),
            }
        )
    return results


def fetch_interfaces(settings):
    """Ask the router for its interfaces over RESTCONF."""
    if not settings["verify_tls"]:
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
    response = requests.get(
        settings["url"],
        auth=(settings["username"], settings["password"]),
        headers=HEADERS,
        verify=settings["verify_tls"],
        timeout=settings["timeout"],
    )
    response.raise_for_status()
    return parse_interfaces(response.json())


@app.route("/")
def get_ip_addresses():
    settings = get_settings()
    if not settings["host"] or not settings["username"]:
        error = "Router settings are missing. Copy .env.example to .env and fill it in."
        return render_template("index.html", interfaces=[], error=error, host=None), 500
    try:
        interfaces = fetch_interfaces(settings)
    except requests.exceptions.JSONDecodeError:
        error = "The router at {} did not return valid JSON.".format(settings["host"])
        return render_template("index.html", interfaces=[], error=error, host=settings["host"]), 502
    except requests.exceptions.RequestException as exc:
        app.logger.warning("RESTCONF request to %s failed: %s", settings["host"], exc)
        error = "Could not get interface data from {}: {}".format(
            settings["host"], exc.__class__.__name__
        )
        return render_template("index.html", interfaces=[], error=error, host=settings["host"]), 502
    return render_template("index.html", interfaces=interfaces, error=None, host=settings["host"])


if __name__ == "__main__":
    app.run(
        host=os.environ.get("FLASK_HOST", "127.0.0.1"),
        port=int(os.environ.get("FLASK_PORT", "5000")),
        debug=env_flag("FLASK_DEBUG"),
        ssl_context="adhoc",
    )
