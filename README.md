# LongTail Scout — Solana token due-diligence agent

Built 2026-12-10 for the Superteam Earn **Long Tail: AI Agents with
CoinGecko Data** track (deadline 2026-12-15 23:59 UTC). Give it a Solana
token mint address; it validates the address, pulls the token's market and
liquidity data from the CoinGecko API, applies transparent threshold rules,
and writes a short due-diligence memo in which every figure comes from the
API payload — nothing is invented, and missing fields are shown as `n/a`.

## Run it (no dependencies, Python 3.10+)

```bash
# Demo mode (bundled fixture, clearly labelled DEMO DATA):
python3 agent.py EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v

# Live mode with your own CoinGecko key:
cp .env.example .env   # put your key in COINGECKO_API_KEY, never commit it
COINGECKO_API_KEY=... python3 agent.py <SOLANA_TOKEN_ADDRESS>
COINGECKO_API_KEY=... python3 agent.py --pro <ADDRESS>   # pro-api host
python3 agent.py --json <ADDRESS>                          # machine-readable
python3 tests/test_agent.py                                # unit tests (stdlib only)
python3 tests/test_live_hardening.py                       # live-path hardening checks
```

## How CoinGecko API is used
Core data source: `GET /onchain/networks/solana/tokens/{address}` (price,
FDV, market cap, total reserve, 24h volume, 24h price change). The memo's
risk flags (thin liquidity, FDV/liquidity gap, high turnover, extreme move)
are computed only from those fields. Data attribution: "Data by CoinGecko
API" is printed on every memo.

## How Solana is used
The agent operates on Solana onchain tokens: input is a Solana mint address,
validated locally as base58 decoding to exactly 32 bytes before any API
call, and queried under CoinGecko's `solana` network id. It is read-only —
it never holds keys or moves funds; the human verifies onchain and signs
any transaction themselves.

## Honest limitations
- Without a CoinGecko key it runs on a labelled demo fixture, not live data.
- Threshold flags are heuristics, not a safety rating; holder concentration
  and mint/freeze authority checks are the planned next data fields.
- Not financial advice.

## Screenshots / demo

Demo video (≤3 minutes): https://www.youtube.com/watch?v=XW5SF7dVhB8

![Demo run — due-diligence memo from bundled DEMO DATA](screenshots/01-demo-run.svg)

![Risk flags with evidence figures](screenshots/02-risk-flags.svg)

![How it works — Solana mint to CoinGecko onchain data to memo](screenshots/03-how-it-works.svg)
