#!/usr/bin/env python3
"""Read-only snapshot of the two R4 prize market accounts (e3e534d MktOff layout)."""
import base64
import json
import subprocess
import time

HELPER = "/home/hatch/workspace/solana-rpc/helius_mainnet_rpc.py"
MARKETS = {
    "BTC/USD (id 1)": "4EWHoCLweWAbb1DZ2sUfLRLnL9xvNJEwhnekaV7qthAp",
    "ETH/USD (id 6)": "74R9JRiAPgt1J7Aq9UVS2uhzY8hNds6J5tEjGwqAbB16",
}
U64 = {"markPrice": 112, "lastOracleSlot": 120, "realizedPool": 216, "insurance": 224,
       "insFronted": 232, "totalPosPnl": 240, "totalInsShares": 248, "oiLong": 256,
       "oiShort": 264, "activeLegs": 336}


def rpc(method, params):
    last = None
    for a in range(5):
        out = subprocess.run(["/usr/bin/python3.12", HELPER, "--method", method,
                              "--params", json.dumps(params)],
                             capture_output=True, text=True, timeout=300)
        if out.returncode == 0:
            return json.loads(out.stdout)
        last = out.stderr.strip()[:200]
        time.sleep(3 * (a + 1))
    raise RuntimeError(last)


slot = rpc("getSlot", [{"commitment": "finalized"}])["result"]
print(f"finalized slot: {slot}")
for name, addr in MARKETS.items():
    v = rpc("getAccountInfo", [addr, {"encoding": "base64", "commitment": "finalized"}])["result"]["value"]
    raw = base64.b64decode(v["data"][0])
    print(f"{name} {addr} data_len={len(raw)}")
    print(f"  status={raw[4]} deficitMode={raw[5]}")
    for k, off in U64.items():
        print(f"  {k}={int.from_bytes(raw[off:off+8], 'little')}")
