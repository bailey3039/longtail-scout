#!/usr/bin/env python3
"""LongTail Scout: a grounded Solana token due-diligence agent.

Data source: CoinGecko API (onchain token endpoint, network id ``solana``).
Every figure in the memo is copied or arithmetically derived from the API
payload; the agent never invents numbers. Without an API key it runs on a
bundled fixture that is clearly labelled DEMO DATA in the output.
"""
import argparse, json, os, sys, urllib.request, urllib.error
from pathlib import Path

B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"

def b58decode(s: str) -> bytes:
    n = 0
    for ch in s:
        if ch not in B58:
            raise ValueError(f"invalid base58 character: {ch!r}")
        n = n * 58 + B58.index(ch)
    pad = len(s) - len(s.lstrip("1"))
    body = n.to_bytes((n.bit_length() + 7) // 8, "big") if n else b""
    return b"\x00" * pad + body

def is_solana_address(s: str) -> bool:
    try:
        return len(b58decode(s)) == 32
    except ValueError:
        return False

def fetch_token(address: str, api_key: str, pro: bool, base_url: str | None = None,
                timeout: int = 30) -> dict:
    # base_url override exists ONLY so the live HTTP path can be dry-run
    # against a local mock server; default is always the official API.
    base = base_url or ("https://pro-api.coingecko.com/api/v3" if pro
                        else "https://api.coingecko.com/api/v3")
    url = f"{base.rstrip('/')}/onchain/networks/solana/tokens/{address}"
    header = "x-cg-pro-api-key" if pro else "x-cg-demo-api-key"
    req = urllib.request.Request(url, headers={header: api_key, "accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)

def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None

def analyse(payload: dict) -> dict:
    attrs = (payload.get("data") or {}).get("attributes") or {}
    price = num(attrs.get("price_usd"))
    fdv = num(attrs.get("fdv_usd"))
    mcap = num(attrs.get("market_cap_usd"))
    liq = num(attrs.get("total_reserve_in_usd"))
    vol = num((attrs.get("volume_usd") or {}).get("h24"))
    chg = num((attrs.get("price_change_percentage") or {}).get("h24"))
    flags = []
    if liq is not None and liq < 10_000:
        flags.append("THIN_LIQUIDITY: total reserve < $10k; exit slippage risk is severe.")
    if fdv and liq and fdv / liq > 50:
        flags.append(f"FDV_LIQUIDITY_GAP: FDV is {fdv/liq:.1f}x total reserve; valuation is weakly backed by pool depth.")
    if vol and liq and vol / liq > 3:
        flags.append(f"HIGH_TURNOVER: 24h volume is {vol/liq:.1f}x reserve; possible wash activity or fragile momentum.")
    if chg is not None and abs(chg) > 50:
        flags.append(f"EXTREME_MOVE: 24h price change {chg:+.1f}%; verify cause before acting.")
    if not flags:
        flags.append("No threshold flags triggered. This is not a safety guarantee.")
    return {"name": attrs.get("name"), "symbol": attrs.get("symbol"),
            "address": attrs.get("address"), "price_usd": price, "fdv_usd": fdv,
            "market_cap_usd": mcap, "total_reserve_in_usd": liq,
            "volume_24h_usd": vol, "price_change_24h_pct": chg, "flags": flags}

def memo(a: dict, demo: bool) -> str:
    def fmt(v, suffix=""):
        return "n/a (not in payload)" if v is None else f"{v:,.6g}{suffix}"
    lines = [f"# Token due-diligence memo: {a['name']} ({a['symbol']})", ""]
    if demo:
        lines += ["> **DEMO DATA** — bundled fixture, not live market data. "
                  "Set COINGECKO_API_KEY for live CoinGecko data.", ""]
    lines += [f"- Solana token address: `{a['address']}`",
              f"- Price (USD): {fmt(a['price_usd'])}",
              f"- FDV (USD): {fmt(a['fdv_usd'])}",
              f"- Market cap (USD): {fmt(a['market_cap_usd'])}",
              f"- Total reserve / liquidity (USD): {fmt(a['total_reserve_in_usd'])}",
              f"- 24h volume (USD): {fmt(a['volume_24h_usd'])}",
              f"- 24h price change: {fmt(a['price_change_24h_pct'], '%')}", "",
              "## Risk flags (threshold rules, figures above are the evidence)"]
    lines += [f"- {f}" for f in a["flags"]]
    lines += ["", "Data by CoinGecko API. Not financial advice; verify onchain before any transaction."]
    return "\n".join(lines) + "\n"

def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("address", help="Solana token mint address (base58, 32 bytes)")
    ap.add_argument("--fixture", help="JSON payload file to analyse instead of calling the API")
    ap.add_argument("--pro", action="store_true", help="use pro-api.coingecko.com")
    ap.add_argument("--base-url", default=None,
                    help="override CoinGecko API base URL (testing only; "
                         "default is the official api.coingecko.com / pro-api host)")
    ap.add_argument("--timeout", type=int, default=30,
                    help="HTTP timeout in seconds for the CoinGecko request (default 30)")
    ap.add_argument("--json", action="store_true", help="emit JSON instead of Markdown")
    args = ap.parse_args()
    if not is_solana_address(args.address):
        print(f"error: {args.address!r} is not a valid Solana address", file=sys.stderr)
        return 2
    demo = False
    if args.fixture:
        payload = json.loads(Path(args.fixture).read_text())
        demo = True
    elif os.environ.get("COINGECKO_API_KEY"):
        try:
            payload = fetch_token(args.address, os.environ["COINGECKO_API_KEY"], args.pro,
                                  base_url=args.base_url, timeout=args.timeout)
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            # TimeoutError surfaces bare from http.client on read timeouts;
            # OSError covers connection resets/refusals not wrapped by urlopen.
            print(f"error: CoinGecko request failed: {e}", file=sys.stderr)
            return 1
        except ValueError as e:
            # json.JSONDecodeError (malformed body) and any other bad payload
            print(f"error: CoinGecko response was not usable JSON: {e}", file=sys.stderr)
            return 1
        if not (payload.get("data") or {}).get("attributes"):
            print("error: CoinGecko returned an empty payload (no token attributes); "
                  "not writing a memo from no data.", file=sys.stderr)
            return 1
    else:
        fixture = Path(__file__).parent / "fixtures" / "demo_token.json"
        payload = json.loads(fixture.read_text())
        demo = True
    result = analyse(payload)
    print(json.dumps({**result, "demo_data": demo}, indent=2) if args.json else memo(result, demo))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
