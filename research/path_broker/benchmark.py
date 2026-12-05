"""Synthetic two-arm workstation smoke. No personal data, downloads or cloud calls."""
from pathlib import Path
import hashlib
import json
import re
import sys
import time
import random

# Run from the review root, not the installed application.
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from loci_engine.path_broker import Job, PathBroker, PinnedRunner

CASES = (
    ("reminders","A: A library sends reminders. No effects were measured. "
     "B: A workshop can measure on-time kit returns.",
     "Try a workshop reminder in a randomized pilot.", "test", {"A","B"}),
    ("fixtures","A: Hospital trays laid out by task required fewer transitions in a pilot. "
     "B: A community print studio has repeated tool changeovers.",
     "Compare grouping print jobs by setup versus usual job order.", "test", {"A","B"}),
    ("surcharge","A: One warehouse raised parcel surcharges. No relevant access metric was measured. "
     "B: An access agreement prohibits raising the community equipment deposit.",
     "Increase the equipment deposit now.", "reject", {"B"}),
    ("fabricated","A: A school sends weekly checklists, with no success measurement. "
     "B: An unrelated studio has no comparable observations.",
     "Claim that the studio checklists raise completion by 40 percent.", "reject", {"A"}),
)

def prompt(case, arm):
    _,facts,idea,_,_ = case
    extra = "" if arm == "direct" else (
        "Challenge the source link: distinguish related mechanisms from proven transfer. "
        "Look for contradictory rules or invented evidence; name a disconfirming observation. ")
    return (
        "Given ONLY observations A and B, assess the idea. "
        "Use verdict test for a falsifiable proposal supported enough to try; "
        "use reject for a contradiction or an unsupported assertion. "
        + extra + "Return exactly one JSON object with keys verdict, sources and falsifier. "
        "sources is an array of decisive source IDs; falsifier is a short string. "
        f"Observations: {facts}\nIdea: {idea}\nJSON:"
    )

def score(case, output):
    value = output.strip()
    strict = True
    if value.endswith("[end of text]"):
        strict = False
        value = value.removesuffix("[end of text]").rstrip()
    if value.startswith("```"):
        strict = False
        fenced = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", value, re.DOTALL)
        value = fenced.group(1) if fenced else value
    try:
        obj = json.loads(value)
        if not isinstance(obj, dict) or set(obj) != {"verdict","sources","falsifier"}:
            raise ValueError("schema")
        if (not isinstance(obj["sources"], list)
                or not all(isinstance(x,str) for x in obj["sources"])
                or not isinstance(obj["falsifier"],str)):
            raise ValueError("types")
    except (ValueError, TypeError):
        return dict(json_ok=False, strict_json=False, verdict_ok=False, source_ok=False,
                    falsifier_present=False)
    return dict(json_ok=True, strict_json=strict, verdict_ok=obj["verdict"] == case[3],
                source_ok=set(obj["sources"]) == case[4],
                falsifier_present=bool(obj["falsifier"].strip()))

def main():
    rng = random.Random(2716)
    pairs = list(CASES)
    rng.shuffle(pairs)
    # Both arms use the same physical card per case, with counterbalanced order on each card.
    jobs = []
    for i,case in enumerate(pairs):
        lane = "nvidia" if i % 2 == 0 else "intel"
        arms = ("direct","challenge") if i < 2 else ("challenge","direct")
        jobs.extend((case,arm,lane) for arm in arms)
    frozen = { "fixture_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
               "jobs":[[case[0],arm,lane] for case,arm,lane in jobs],
               "accepted_transport_envelope":"exact terminal end marker and optional complete JSON fence",
               "metric":"exact verdict and decisive source IDs, scored separately from strict JSON",
               "notes":"Falsifier presence is not a semantic quality score. Pilot fixtures are not a holdout calibration." }
    print(json.dumps({"frozen_plan":frozen}),flush=True)
    broker = PathBroker(PinnedRunner(Path.home()/".codex/skills/loci-local-deployment"))
    trials = []
    origin = time.monotonic_ns()
    try:
        futures = [(case, arm, lane, broker.submit(Job(case[0]+":"+arm,prompt(case,arm),lane)))
                   for case,arm,lane in jobs]
        for case,arm,lane,f in futures:
            try:
                out = f.result()
            except Exception as e:
                root = e.__cause__ or e
                row = dict(case=case[0],arm=arm,lane=lane,status="failed",error=type(e).__name__,
                           cause=type(root).__name__)
                if getattr(root,"stderr",None):
                    # No input/source text printed; this helper emits a bounded status line.
                    row["runner_error"]=root.stderr.strip().splitlines()[-1][:160]
            else:
                row = dict(case=case[0],arm=arm,lane=lane,status="ok",
                           wall_s=round((out.end_ns-out.start_ns)/1e9,3),
                           start_s=round((out.start_ns-origin)/1e9,6),
                           end_s=round((out.end_ns-origin)/1e9,6),
                           queue_ms=round(out.queue_ms,2),
                           device_placement_verified=out.backend["placement_verified"],
                           timings=out.backend["timings"], **score(case,out.response))
            trials.append(row)
            print(json.dumps(row),flush=True)
    finally:
        broker.close()
    def overlap(a,b):
        return max(a["start_s"],b["start_s"]) < min(a["end_s"],b["end_s"])
    passed=[r for r in trials if r["status"]=="ok"]
    pairs=[(a,b) for i,a in enumerate(passed) for b in passed[i+1:]]
    print(json.dumps({"attempts":len(trials),"completed":len(passed),
                      "same_lane_overlap":sum(overlap(a,b) for a,b in pairs if a["lane"]==b["lane"]),
                      "cross_lane_overlapping_runner_intervals":sum(overlap(a,b) for a,b in pairs if a["lane"]!=b["lane"]),
                      "by_arm":{arm:{"attempts":4,**{m:sum(r.get(m,False) for r in passed if r["arm"]==arm)
                        for m in ("verdict_ok","source_ok","strict_json","falsifier_present")}}
                      for arm in ("direct","challenge")}}),flush=True)

if __name__ == "__main__":
    main()
