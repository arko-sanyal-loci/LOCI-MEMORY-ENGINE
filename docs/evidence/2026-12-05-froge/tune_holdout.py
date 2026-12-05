"""Paired held-out synthetic arm: identical prompt; only the grammar changes."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

lab, pin = map(Path, sys.argv[1:3])
runner = lab / "tune_runner.py"
print(json.dumps({"header":True, "cases":4,"runner_sha256":hashlib.sha256(runner.read_bytes()).hexdigest(),
                  "design":"same prompt and model; grammar only; independent per-GPU lanes"}),
      flush=True)
TASKS=(
 ("path", "Before comparing whether an input path is inside a project, what is the relevant check?\n"
          "A: Match string prefix only.\nB: Resolve path and check actual ancestry.\nC: Check file extension.", "B"),
 ("cleanup", "A Python unittest setup may fail after a resource was allocated. Which makes cleanup run?\n"
             "A: Register addCleanup after acquisition.\nB: Rely only on tearDown.\nC: Increase timeout.", "A"),
 ("db", "A two-row update must leave neither change committed if the second statement fails. Choose the plan.\n"
        "A: Commit each statement.\nB: Retry the second without checking.\nC: Wrap both in a transaction and roll back if either fails.", "C"),
 ("review", "A patch passes git diff --check. What remains necessary to verify the behavior?\n"
            "A: No checks remain.\nB: Run independent tests for behavior.\nC: Rerun diff --check twice.", "B"),
)

def work(case, question, target, lane, grammar):
    arm = "grammar" if grammar else "control"
    prompt = lab / f"{case}-{lane}-{arm}.txt"
    prompt.write_text("Choose exactly one answer label: A, B, or C.\n"+question+"\nAnswer:")
    prompt.chmod(0o600)
    cmd=[sys.executable,str(runner),"--config",str(pin),"--scope","work","--lane",lane,
         "--prompt-file",str(prompt),"--max-tokens","12"]
    if grammar: cmd.append("--choice-grammar")
    begin=time.monotonic()
    result=subprocess.run(cmd, capture_output=True, text=True, timeout=140)
    row={"case":case,"lane":lane,"arm":arm,"seconds":round(time.monotonic()-begin,3)}
    try:
        info=json.loads(result.stderr.splitlines()[-1])
    except (IndexError,ValueError):
        info={}
    if result.returncode or info.get("placement_verified") is not True:
        row["failure"]="no confirmed completion"
        (lab / f"{prompt.stem}.error").write_text(result.stderr[:1000])
    else:
        out=result.stdout.strip()
        # Removing only a known transport marker; no extracting a label from arbitrary prose.
        marker="[end of text]"
        normalized=out[:-len(marker)].strip() if out.endswith(marker) else out
        row.update({"verified":True,"raw_valid":out in {"A","B","C"},
                    "canonical_valid":normalized in {"A","B","C"},
                    "canonical_correct":normalized==target,"transport_marker":out.endswith(marker),
                    "cloud_requests_this_runner":info["cloud_requests_by_this_runner"]})
    return row

with ThreadPoolExecutor(max_workers=2) as pool:
    for i,(case,q,target) in enumerate(TASKS):
        for phase in (0,1):
            fs=[pool.submit(work,case,q,target,lane,(i+offset+phase)%2==0)
                for offset,lane in enumerate(("intel","nvidia"))]
            replies=[f.result() for f in fs]
            for r in replies:
                print(json.dumps(r),flush=True)
            if any("failure" in r for r in replies):
                sys.exit(6)
