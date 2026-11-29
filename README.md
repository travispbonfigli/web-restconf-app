# web-restconf-app

A small Python Flask web app that uses **RESTCONF** and the IETF interfaces YANG model to show the IPv4 interfaces of a Cisco IOS XE router (such as a CSR1000v or Catalyst 8000v) in a web page.

The page lists each interface's name, description, IP address, subnet mask, CIDR prefix and whether it is up. It refreshes every 15 seconds.

## What's in this repo

| Path | What it is |
|---|---|
| `app.py` | The Flask web app |
| `templates/index.html`, `static/style.css` | The web page and its styling |
| `examples/000-get-ints.py` … `004-get-ints.py` | Step-by-step learning scripts that build up to the app: get the raw RESTCONF reply, turn it into a Python dictionary, pull out the interface list, read single values, then collect every interface |
| `tests/` | Automated tests (no router needed) |

## Requirements

- Python 3.10 or newer
- A Cisco IOS XE router with RESTCONF turned on:

  ```
  conf t
   restconf
   ip http secure-server
   username <user> privilege 15 secret <password>
  end
  ```

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Then edit `.env` and set `ROUTER_HOST`, `ROUTER_USERNAME` and `ROUTER_PASSWORD`. The `.env` file is ignored by git, so your password is never committed.

## Run the web app

```bash
python app.py
```

Open **https://127.0.0.1:5000**. The app uses a temporary self-signed certificate, so your browser will show a warning the first time.

To reach the app from another machine (for example from your laptop into a lab VM), set `FLASK_HOST=0.0.0.0` in `.env`.

## Run the learning scripts

The scripts read the same settings. Load them into your shell first:

```bash
set -a; source .env; set +a
python examples/000-get-ints.py
```

## Run the tests

```bash
pip install -r requirements-dev.txt
python -m pytest
```

The tests use sample RESTCONF data, so they don't need a router.

## Settings

| Variable | Default | Meaning |
|---|---|---|
| `ROUTER_HOST` | (required) | Router IP or hostname |
| `ROUTER_USERNAME` / `ROUTER_PASSWORD` | (required) | RESTCONF login |
| `ROUTER_VERIFY_TLS` | `true` | Set to `false` for routers with self-signed certificates |
| `ROUTER_TIMEOUT` | `10` | Seconds to wait for the router |
| `FLASK_HOST` / `FLASK_PORT` | `127.0.0.1` / `5000` | Where the web app listens |
| `FLASK_DEBUG` | `false` | Flask debug mode. Never turn it on where others can reach the app |

## License

[MIT](LICENSE)
