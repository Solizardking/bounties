#!/usr/bin/env python3
"""Read-only verification of deployed Percolator program ELFs on mainnet.

Derives each program's ProgramData PDA, reads it via the Helius helper,
parses the BPFLoaderUpgradeable ProgramData header (45 bytes):
  [0:4]  enum tag (2 = ProgramData)
  [4:12] last deploy slot (u64 LE)
  [12]   upgrade-authority option tag (1 = Some)
  [13:45] upgrade authority pubkey (if Some)
  [45:]  ELF payload
and SHA-256s the ELF payload. Read-only; no transactions.
"""
import base64
import hashlib
import json
import subprocess
import sys

sys.path.insert(0, "/home/hatch/.local/lib/python3.12/site-packages")
from solders.pubkey import Pubkey  # noqa: E402

HELPER = "/home/hatch/workspace/solana-rpc/helius_mainnet_rpc.py"
BPF_LOADER = Pubkey.from_string("BPFLoaderUpgradeab1e11111111111111111111111")

PROGRAMS = {
    "core (percolator)": (
        "EUj4Jj8SY3MpkboazJWLeUMmZjCAwwaUhkAGXZQNfLnB",
        "0cd5124bcb5a9e1a1aa8b31ef53e3a6097eddef0bde96ebe3cb0e94a15d945e3",
    ),
    "adapter (oracle_adapter)": (
        "BTJX41YamU8Y74FCcUGMGbjxwamrc2artBUvViF9Tyoz",
        "819948679688d31ffafc77bd9f8e5bd56da04ec8bf1784948b20875ce7728522",
    ),
    "matcher (oracle_amm_matcher)": (
        "D9P5AejHuUh2ztuiGsey4qdBiUnMYwYN3SrGDr1ZAgo7",
        "a1e48a5bdc92563d36bd7312f4adabe5620b3341a70a3f753299fb6924a4c2f3",
    ),
    "reward (reward_module)": (
        "CH9WNijiS9p6bKfSEgpHXujAJuxUJ29rgynZuZst9Utv",
        "2f184aec8fad54187d8e9535057706204a20803c74e56155c4966d28929d321e",
    ),
}


def rpc(method, params):
    import time
    last = None
    for attempt in range(5):
        out = subprocess.run(
            ["/usr/bin/python3.12", HELPER, "--method", method, "--params", json.dumps(params)],
            capture_output=True, text=True, timeout=300,
        )
        if out.returncode == 0:
            return json.loads(out.stdout)
        last = out.stderr.strip()[:300]
        time.sleep(3 * (attempt + 1))
    raise RuntimeError(f"rpc {method} failed after retries: {last}")


def main():
    slot = rpc("getSlot", [{"commitment": "finalized"}])["result"]
    print(f"finalized slot at read time: {slot}")
    results = {}
    for name, (prog_id, expected) in PROGRAMS.items():
        prog = Pubkey.from_string(prog_id)
        pd, _bump = Pubkey.find_program_address([bytes(prog)], BPF_LOADER)
        res = rpc("getAccountInfo", [str(pd), {"encoding": "base64", "commitment": "finalized"}])["result"]
        val = res["value"]
        if val is None:
            print(f"{name}: PROGRAMDATA {pd} NOT FOUND")
            continue
        raw = base64.b64decode(val["data"][0])
        tag = int.from_bytes(raw[0:4], "little")
        deploy_slot = int.from_bytes(raw[4:12], "little")
        has_auth = raw[12] == 1
        authority = str(Pubkey.from_bytes(raw[13:45])) if has_auth else None
        payload = raw[45:]
        assert payload[:4] == b"\x7fELF", "ELF magic missing at offset 45"
        # True ELF length from its own header (account buffer is zero-padded):
        # end of section-header table vs end of last section, whichever is larger.
        e_shoff = int.from_bytes(payload[0x28:0x30], "little")
        e_shentsize = int.from_bytes(payload[0x3A:0x3C], "little")
        e_shnum = int.from_bytes(payload[0x3C:0x3E], "little")
        elf_len = e_shoff + e_shentsize * e_shnum
        for i in range(e_shnum):
            off = e_shoff + i * e_shentsize
            sh_offset = int.from_bytes(payload[off + 0x18:off + 0x20], "little")
            sh_size = int.from_bytes(payload[off + 0x20:off + 0x28], "little")
            sh_type = int.from_bytes(payload[off + 0x04:off + 0x08], "little")
            if sh_type != 8:  # not SHT_NOBITS
                elf_len = max(elf_len, sh_offset + sh_size)
        elf = payload[:elf_len]
        digest = hashlib.sha256(elf).hexdigest()
        match = digest == expected
        out_path = f"/home/hatch/workspace/percolator-lean-audit/deployed-vs-fixed/elfs/{name.split()[0]}.elf"
        with open(out_path, "wb") as f:
            f.write(elf)
        print(f"{name}:")
        print(f"  programdata: {pd}")
        print(f"  enum tag: {tag}  last_deploy_slot: {deploy_slot}")
        print(f"  upgrade_authority: {authority}")
        print(f"  account_data_len: {len(raw)}  elf_len: {len(elf)}")
        print(f"  elf_sha256: {digest}")
        print(f"  expected:   {expected}")
        print(f"  MATCH: {match}")
        results[name] = {
            "program": prog_id, "programdata": str(pd), "deploy_slot": deploy_slot,
            "authority": authority, "elf_len": len(elf), "sha256": digest,
            "expected": expected, "match": match,
        }
    with open("/home/hatch/workspace/percolator-lean-audit/deployed-vs-fixed/onchain-verify.json", "w") as f:
        json.dump({"finalized_slot": slot, "programs": results}, f, indent=2)


if __name__ == "__main__":
    main()
