#!/usr/bin/env python3
"""LongTail Scout live-path hardening tests (task 84).

Spins up mock_coingecko_server.py on localhost and drives the agent's real
live HTTP path (COINGECKO_API_KEY set + --base-url pointing at the mock) for
every failure branch. Uses ONLY the fake placeholder key MOCK-KEY-PLACEHOLDER
— never a real CoinGecko key. Also re-runs the task-69 unit tests to prove
the agent.py patch did not regress demo/fixture behaviour.

Run:  python3 tests/test_live_hardening.py
Exit 0 = every check passed.
"""
import json, os, subprocess, sys, tempfile, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AGENT = ROOT / "agent.py"
MOCK = ROOT / "mock_coingecko_server.py"
TOKEN = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"
FAKE_KEY = "MOCK-KEY-PLACEHOLDER"  # fake test key, not a real credential
PORT = 18765
TMPDIR = Path(tempfile.mkdtemp(prefix="lts-"))  # self-created temp dir (task 87 fix)
RECORD = TMPDIR / "mock_requests.jsonl"
SCENARIO = TMPDIR / "mock_scenario.txt"

RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append((name, ok, detail))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""))


def run_agent(scenario=None, extra=None, key=FAKE_KEY, timeout_s=60):
    env = dict(os.environ)
    if key is None:
        env.pop("COINGECKO_API_KEY", None)
    else:
        env["COINGECKO_API_KEY"] = key
    if scenario:
        SCENARIO.write_text(scenario)
    cmd = [sys.executable, str(AGENT), TOKEN, "--base-url",
           f"http://127.0.0.1:{PORT}/api/v3"]
    cmd += extra or []
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=timeout_s)
        return r.returncode, r.stdout, r.stderr
    except subprocess.TimeoutExpired:
        return None, "", "subprocess timed out"


def main():
    # --- start mock server -------------------------------------------------
    if RECORD.exists():
        RECORD.unlink()
    SCENARIO.write_text("ok")
    srv = subprocess.Popen([sys.executable, str(MOCK), "--port", str(PORT),
                            "--record", str(RECORD),
                            "--scenario-file", str(SCENARIO)],
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    try:
        for _ in range(50):
            if RECORD.exists() or srv.poll() is not None:
                break
            time.sleep(0.1)
        # wait until the port answers
        import socket
        for _ in range(50):
            try:
                with socket.create_connection(("127.0.0.1", PORT), timeout=1):
                    break
            except OSError:
                time.sleep(0.1)
        else:
            check("mock server starts", False, "port never opened")
            return 1

        # --- 1. happy path: live mode against mock -------------------------
        rc, out, err = run_agent("ok")
        check("live ok: exit 0", rc == 0, f"rc={rc} err={err.strip()[:120]}")
        check("live ok: no DEMO DATA label", "DEMO DATA" not in out)
        check("live ok: three fixture flags fire",
              all(f in out for f in ("FDV_LIQUIDITY_GAP", "HIGH_TURNOVER", "EXTREME_MOVE")))
        check("live ok: CoinGecko attribution present", "CoinGecko" in out)

        # --- 2. header actually sent ---------------------------------------
        recs = [json.loads(l) for l in RECORD.read_text().splitlines() if l.strip()]
        ok_recs = [r for r in recs if r["scenario"] == "ok"]
        hdr = (ok_recs[-1]["headers"] if ok_recs else {})
        check("live ok: x-cg-demo-api-key header sent with fake key",
              hdr.get("x-cg-demo-api-key") == FAKE_KEY or
              hdr.get("X-Cg-Demo-Api-Key") == FAKE_KEY,
              f"headers seen: {sorted(hdr)[:6]}")

        # --- 3. --pro sends the pro header ----------------------------------
        rc, out, err = run_agent("ok", extra=["--pro"])
        recs = [json.loads(l) for l in RECORD.read_text().splitlines() if l.strip()]
        pro_recs = [r for r in recs if r["scenario"] == "ok"]
        hdr = pro_recs[-1]["headers"] if pro_recs else {}
        check("live --pro: x-cg-pro-api-key header sent",
              hdr.get("x-cg-pro-api-key") == FAKE_KEY or
              hdr.get("X-Cg-Pro-Api-Key") == FAKE_KEY)
        check("live --pro: exit 0", rc == 0, f"rc={rc}")

        # --- 4. error branches ----------------------------------------------
        rc, out, err = run_agent("error500")
        check("500 branch: exit 1, clean error, no traceback",
              rc == 1 and "error: CoinGecko request failed" in err and "Traceback" not in err,
              f"rc={rc} err={err.strip()[:100]}")
        rc, out, err = run_agent("rate429")
        check("429 branch: exit 1, clean error, no traceback",
              rc == 1 and "error: CoinGecko request failed" in err and "Traceback" not in err,
              f"rc={rc} err={err.strip()[:100]}")
        rc, out, err = run_agent("empty")
        check("empty-data branch: exit 1 with empty-payload message",
              rc == 1 and "empty payload" in err and "Traceback" not in err,
              f"rc={rc} err={err.strip()[:120]}")
        rc, out, err = run_agent("malformed")
        check("malformed-JSON branch: exit 1, clean error, no traceback",
              rc == 1 and "not usable JSON" in err and "Traceback" not in err,
              f"rc={rc} err={err.strip()[:120]}")
        rc, out, err = run_agent("slow", extra=["--timeout", "2"], timeout_s=30)
        check("timeout branch (--timeout 2 vs 5 s mock delay): exit 1, no traceback",
              rc == 1 and "Traceback" not in err,
              f"rc={rc} err={err.strip()[:120]}")

        # --- 5. no regression: demo/fixture path without key ----------------
        env = dict(os.environ)
        env.pop("COINGECKO_API_KEY", None)
        r = subprocess.run([sys.executable, str(AGENT), TOKEN],
                           capture_output=True, text=True, env=env)
        check("no-key demo mode unchanged: exit 0 + DEMO DATA",
              r.returncode == 0 and "DEMO DATA" in r.stdout, f"rc={r.returncode}")

        # --- 6. task-69 unit tests still pass (stdlib runner; pytest absent) --
        runner = (
            "import sys; sys.path.insert(0, 'tests'); sys.path.insert(0, '.');"
            "import test_agent;"
            "test_agent.test_address_validation(); test_agent.test_fixture_flags();"
            "print('task-69 unit tests: 2 passed')"
        )
        r = subprocess.run([sys.executable, "-c", runner],
                           capture_output=True, text=True, cwd=str(ROOT))
        check("task-69 unit tests (test_agent.py) still pass",
              r.returncode == 0, (r.stdout.strip() or r.stderr.strip()[:100]))
    finally:
        srv.terminate()
        try:
            srv.wait(timeout=5)
        except subprocess.TimeoutExpired:
            srv.kill()

    failed = [n for n, ok, _ in RESULTS if not ok]
    print(f"\n{len(RESULTS) - len(failed)}/{len(RESULTS)} checks passed")
    if failed:
        print("FAILED:", ", ".join(failed))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
