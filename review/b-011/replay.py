#!/usr/bin/env python3
"""Review preparation for the one approved research payload. No network or database client."""
import argparse, hashlib, json, pathlib, re, subprocess, sys

APPROVED = "4f6652c9b219fd084e9ed3269caa61438c0bc42f83847ddc4032f34adccf5452"
CANDIDATE = "7a432019b45420336911bae09109c586cd9a53f8"
MATHLIB = "c44e0c8ee63ca166450922a373c7409c5d26b00b"
PREFIX = "lean-directory/sorted-book/"
PINS = {
    PREFIX+"ThresholdOptimality.lean": "51d1e475151308206c9496074a8b6f357b49e73a22471aff5eecf3ae6b6126c2",
    PREFIX+"GreedySweep.lean": "94b58a9d8b0c741226609363fca99e3c28fb0089402b64b3f32bd60d1301a2f0",
    PREFIX+"lake-manifest.json": "1ed620df997be35a5d1f461490bc5d64fcc1e91758b248dad0c49965bb0185d6",
    PREFIX+"lean-toolchain": "55e97be96000b5e9e290c9e74482e5e317861499a5540353ce845471bded8cea",
    PREFIX+"lakefile.toml": "90c774cd92b5932730dd4f464f03ad5b86775bc9383b66200fd820b483202a97",
    ".github/workflows/sorted-book-lean.yml": "2cdef7654918d324f4b13c7e31df252f9ab128fbbfd959d0465b2c4e6b7794c1",
}
EXPECTED = {"Clawd.Bounty.SortedBook."+n for n in (
    "exchange_cost_le","threshold_fill_optimal","rivalQty_nonneg","sweep_optimal_shifted","sweep_optimal")}
ALLOWED = {"propext","Classical.choice","Quot.sound"}

def require(ok, message):
    if not ok:
        raise ValueError(message)

def sha(b):
    return hashlib.sha256(b).hexdigest()

def run(root, *args):
    return subprocess.check_output(args, cwd=root, stderr=subprocess.STDOUT)

def preflight(root, fresh=False):
    require(run(root,"git","rev-parse","HEAD").decode().strip()==CANDIDATE,"wrong candidate HEAD")
    status=run(root,"git","status","--porcelain","--untracked-files=normal").decode().splitlines()
    permitted=set() if fresh else {"?? "+PREFIX+".lake/"}
    require(set(status)<=permitted,"checkout has unexpected tracked or untracked changes")
    for name, digest in PINS.items():
        require(sha((root/name).read_bytes())==digest,"artifact mismatch: "+name)
    if fresh:
        require(not (root/PREFIX/".lake").exists(),"fresh checkout required before dependency setup")
    return {"candidate_commit":CANDIDATE,"approved_payload_sha256":APPROVED,"artifact_hashes":PINS}

def audit(logs):
    seen={}
    for log in logs:
        for line in log.splitlines():
            m=re.search(r"'([^']+)' depends on axioms: \[([^\]]*)\]",line)
            n=re.search(r"'([^']+)' does not depend on any axioms",line)
            if m or n:
                name=(m or n)[1]
                axioms={x.strip() for x in m[2].split(",") if x.strip()} if m else set()
                require(name in EXPECTED and name not in seen,"unexpected or duplicate theorem: "+name)
                require(axioms<=ALLOWED,"unapproved axiom: "+name)
                seen[name]=sorted(axioms)
    require(set(seen)==EXPECTED,"theorem inventory mismatch")
    return seen

def replay(root,out):
    evidence=preflight(root)
    project=root/PREFIX
    require((project/"lean-toolchain").read_text().strip()=="leanprover/lean4:v4.19.0","toolchain pin mismatch")
    version=run(project,"lean","--version").decode()
    require(re.search(r"\bversion 4\.19\.0\b",version),"wrong Lean version")
    require(not (project/".lake/build").exists(),"candidate build already exists")
    manifest=json.loads((project/"lake-manifest.json").read_text())
    require(any(x["name"]=="mathlib" and x["rev"]==MATHLIB for x in manifest["packages"]),"Mathlib manifest mismatch")
    for pkg in manifest["packages"]:
        checkout=project/".lake/packages"/pkg["name"]
        require(run(checkout,"git","rev-parse","HEAD").decode().strip()==pkg["rev"],"dependency revision mismatch: "+pkg["name"])
    out.mkdir(parents=True,exist_ok=False)
    logs={}
    def capture(label,*args):
        data=run(project,*args)
        (out/(label+".log")).write_bytes(data)
        logs[label]=sha(data)
        print("BEGIN "+label+" SHA256="+logs[label],flush=True)
        sys.stdout.buffer.write(data); sys.stdout.buffer.flush()
        print("\nEND "+label,flush=True)
        return data.decode()
    capture("build","lake","build")
    proofs=[capture("threshold","lake","env","lean","ThresholdOptimality.lean"),
            capture("sweep","lake","env","lean","GreedySweep.lean")]
    for log in proofs:
        require(not re.search(r"warning:.*(?:sorry|admit)",log,re.I),"proof warning")
    inventory=audit(proofs)
    model=capture("model","python3","check_model.py")
    require("PASS: 3,477 books, 50,064 feasible competing allocations" in model,"model output mismatch")
    require(sha((project/"lake-manifest.json").read_bytes())==PINS[PREFIX+"lake-manifest.json"],"manifest changed")
    receipt={"schema":"axiom.bounty.replay-report.v1",**evidence,
             "lean_version":version.strip(),"mathlib_commit":MATHLIB,"log_sha256":logs,
             "theorem_axioms":inventory,"runner_reported_pass":True,
             "independent_reviewer_approved":False,"independently_verified":False,
             "official_checker_passed":False,"hades_ingested":False,
             "signed":False,"execution_authorized":False,"verdict":"UNKNOWN","state":"BEACH"}
    data=(json.dumps(receipt,indent=2,sort_keys=True)+"\n").encode()
    (out/"replay-report.json").write_bytes(data)
    print(data.decode(),end="")
    print("replay_report_file_sha256="+sha(data))

def main():
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=["preflight","replay"])
    p.add_argument("candidate",type=pathlib.Path)
    p.add_argument("--output",type=pathlib.Path)
    a=p.parse_args()
    if a.mode=="preflight":
        print(json.dumps(preflight(a.candidate.resolve(),fresh=True),indent=2))
    else:
        require(a.output is not None,"output directory required")
        root=a.candidate.resolve()
        out=a.output.resolve()
        require(not out.is_relative_to(root),"output must be outside the candidate checkout")
        replay(root,out)

if __name__=="__main__":
    main()
