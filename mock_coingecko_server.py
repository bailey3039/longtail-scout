#!/usr/bin/env python3
"""Local mock CoinGecko server for LongTail Scout live-path dry runs.

Serves ONLY the one endpoint the agent uses:
  GET /api/v3/onchain/networks/solana/tokens/{address}

Scenario is chosen per request with ?scenario=<name> (default: ok):
  ok         200 with a realistic token payload (same shape as fixtures/demo_token.json)
  error500   500 with a JSON error body
  rate429    429 with Retry-After: 60 and a JSON error body
  empty      200 with {"data": null} (no token attributes)
  malformed  200 with a non-JSON body
  slow       sleeps 5 s, then 200 ok (use with agent --timeout 2 to test timeouts)

Every request is appended to the --record JSONL file (method, path, headers,
scenario, status) so tests can assert the exact API key header the agent sent.
The server NEVER talks to the real CoinGecko API and accepts no real key:
use a clearly fake placeholder such as MOCK-KEY-PLACEHOLDER.

Usage:
  python3 mock_coingecko_server.py --port 8765 --record /tmp/mock_requests.jsonl
"""
import argparse, json, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

TOKEN = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"  # USDC mint, demo address

OK_PAYLOAD = {
    "data": {
        "id": "solana_DEMO",
        "type": "token",
        "attributes": {
            "address": TOKEN,
            "name": "Demo Long Tail Token",
            "symbol": "DEMO",
            "price_usd": "0.0042",
            "fdv_usd": "4200000",
            "market_cap_usd": "3100000",
            "total_reserve_in_usd": "45000",
            "volume_usd": {"h24": "180000"},
            "price_change_percentage": {"h24": "62.5"},
        },
    }
}

RECORD_FILE = None
SCENARIO_FILE = None


def current_scenario(query_scenario):
    if query_scenario:
        return query_scenario
    if SCENARIO_FILE:
        try:
            return Path(SCENARIO_FILE).read_text().strip() or "ok"
        except OSError:
            return "ok"
    return "ok"


def record(entry):
    if RECORD_FILE:
        with open(RECORD_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass

    def _send(self, status, body: bytes, ctype="application/json", extra=None):
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        from urllib.parse import urlparse, parse_qs
        parsed = urlparse(self.path)
        scenario = current_scenario(parse_qs(parsed.query).get("scenario", [None])[0])
        prefix = f"/api/v3/onchain/networks/solana/tokens/"
        if not parsed.path.startswith(prefix):
            self._send(404, b'{"error": "not found"}')
            record({"path": parsed.path, "scenario": scenario, "status": 404,
                    "headers": dict(self.headers)})
            return
        if scenario == "slow":
            time.sleep(5)
        if scenario == "ok" or scenario == "slow":
            body = json.dumps(OK_PAYLOAD).encode()
            self._send(200, body)
            status = 200
        elif scenario == "error500":
            body = b'{"error": "internal error (mock)"}'
            self._send(500, body)
            status = 500
        elif scenario == "rate429":
            body = b'{"error": "rate limited (mock)"}'
            self._send(429, body, extra={"Retry-After": "60"})
            status = 429
        elif scenario == "empty":
            body = b'{"data": null}'
            self._send(200, body)
            status = 200
        elif scenario == "malformed":
            body = b"this is not json (mock)"
            self._send(200, body, ctype="text/plain")
            status = 200
        else:
            body = b'{"error": "unknown scenario"}'
            self._send(400, body)
            status = 400
        record({"path": parsed.path, "scenario": scenario, "status": status,
                "headers": dict(self.headers)})


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--record", default=None, help="JSONL file for request records")
    ap.add_argument("--scenario-file", default=None,
                    help="file holding the active scenario name; test rewrites it per case")
    args = ap.parse_args()
    RECORD_FILE = args.record
    SCENARIO_FILE = args.scenario_file
    if RECORD_FILE:
        Path(RECORD_FILE).write_text("")
    srv = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(f"mock CoinGecko listening on 127.0.0.1:{args.port} (scenarios via ?scenario=)", flush=True)
    srv.serve_forever()
