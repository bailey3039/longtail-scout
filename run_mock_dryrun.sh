#!/usr/bin/env bash
# LongTail Scout — one-command mock dry run of the live CoinGecko path.
# Starts the local mock server, runs agent.py live (fake placeholder key only),
# prints the memo, then stops the server. No real key, no network, no submit.
set -euo pipefail
cd "$(dirname "$0")"
PORT="${MOCK_PORT:-18765}"
LTS_TMP="$(mktemp -d)"  # self-created temp dir (task 87 fix)
echo ok > "$LTS_TMP/mock_scenario.txt"
python3 mock_coingecko_server.py --port "$PORT" \
  --record "$LTS_TMP/mock_requests.jsonl" \
  --scenario-file "$LTS_TMP/mock_scenario.txt" > "$LTS_TMP/mock_server.log" 2>&1 &
SRV=$!
trap 'kill $SRV 2>/dev/null || true; rm -rf "$LTS_TMP"' EXIT
sleep 1
COINGECKO_API_KEY=MOCK-KEY-PLACEHOLDER python3 agent.py \
  EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v \
  --base-url "http://127.0.0.1:${PORT}/api/v3"
echo "--- mock saw header: ---"
LTS_TMP="$LTS_TMP" python3 -c "import json,os; print(json.loads(open(os.path.join(os.environ['LTS_TMP'],'mock_requests.jsonl')).readlines()[-1])['headers'])"
