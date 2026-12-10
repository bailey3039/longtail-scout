import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
import agent

USDC = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"  # well-known Solana mint

def test_address_validation():
    assert agent.is_solana_address(USDC)
    assert not agent.is_solana_address("not-an-address!")
    assert not agent.is_solana_address("1111")

def test_fixture_flags():
    payload = json.loads((Path(__file__).parent.parent / "fixtures/demo_token.json").read_text())
    a = agent.analyse(payload)
    text = " ".join(a["flags"])
    assert "FDV_LIQUIDITY_GAP" in text and "HIGH_TURNOVER" in text and "EXTREME_MOVE" in text
    assert "DEMO DATA" in agent.memo(a, demo=True)
    assert "CoinGecko" in agent.memo(a, demo=False)
