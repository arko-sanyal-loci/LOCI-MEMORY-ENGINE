"""Local representative smoke comparison, not production admission or tuning."""
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import re
import sys
import time

from loci_engine.code_goal import prepare_coding_job
from loci_engine.code_learning import LearningLane, Scope
from loci_engine.offline_model_profiles import load_profiles
from loci_engine.path_broker import PathBroker, PinnedRunner

skill, tree = map(Path, sys.argv[1:3])
config = json.loads((skill / "references/runtime-artifacts.json").read_text())
model = [x["sha256"] for x in config["artifacts"] if x["relative_path"] == config["model"]]
if len(model) != 1:
    raise RuntimeError("model pin not unique")
model = model[0]
seed = (tree / "docs/model-profiles-v1.json").read_bytes()
profiles = load_profiles(seed, "3942d16ff66c06c14735516d7d888f22d935a5a13ce0f9565899468f6a3a8c2a")
tasks = {
    "sql": ("data", "A sqlite query interpolates input values. Choose binding via placeholders "
                      "(BIND) or manual quote escaping (ESCAPE). Return only BIND or ESCAPE.", "BIND"),
    "git": ("review", "A git diff has introduced whitespace errors. Does git diff --check run "
                      "unit tests? Return only YES or NO.", "NO"),
}
roles = {"intel": "small", "nvidia": "coder"}
lanes = {lane: LearningLane(Scope("benchmark", "synthetic", role, model),
                            profile=profiles["froge"], authorize=lambda s: s.owner == "benchmark",
                            approved_notes=lambda _: frozenset(), reflection=None)
         for lane, role in roles.items()}
print(json.dumps({"header": True, "model_sha256": model,
                  "runner_sha256": hashlib.sha256((skill/"scripts/run_local.py").read_bytes()).hexdigest(),
                  "config_sha256": hashlib.sha256(
                      (skill/"references/runtime-artifacts.json").read_bytes()).hexdigest(),
                  "arms": ["no-retrieval", "curated"], "prompt_tokens": "backend if reported",
                  "placements": "same pinned model on each physical lane; roles are logical"}),
      flush=True)
broker = PathBroker(PinnedRunner(skill))
try:
    for case, (specialty, prompt, expected) in tasks.items():
        for phase in (0, 1):
            batch = []
            for i, (lane, learning) in enumerate(lanes.items()):
                arm = ("no-retrieval", "curated")[(phase + i + (case == "git")) % 2]
                packet = prepare_coding_job(learning, f"{case}-{lane}-{phase}", prompt,
                                            specialty=specialty, use_reflection=False)
                job = packet.job
                if arm == "no-retrieval":
                    left, body = job.prompt.split("\n", 1)
                    payload = json.loads(body)
                    payload["reference_data"] = []
                    job = replace(job, prompt=left+"\n"+json.dumps(payload, ensure_ascii=False))
                job = replace(job, max_tokens=32)
                try:
                    batch.append((case, lane, arm, time.monotonic_ns(), broker.submit(job)))
                except Exception as exc:
                    print(json.dumps({"case":case,"lane":lane,"arm":arm,
                                      "failed":type(exc).__name__}), flush=True)
            for key, lane, arm, begin, future in batch:
                try:
                    r = future.result(timeout=145)
                    marker = "[end of text]"
                    raw = r.response.strip()
                    normalized = raw[:-len(marker)].strip() if raw.endswith(marker) else raw
                    timing = " ".join(r.backend.get("timings", ()))
                    rates = re.findall(r"([0-9]+(?:\.[0-9]+)?) tokens per second", timing)
                    print(json.dumps({"case":key,"lane":lane,"arm":arm,
                        "verified_placement":r.backend["placement_verified"],
                        "raw_exact":raw == expected, "normalized_exact":normalized == expected,
                        "runtime_s":r.backend["seconds"], "runner_s":round((r.end_ns-r.start_ns)/1e9,3),
                        "queue_ms":r.queue_ms, "submit_to_sample_ms":round((r.end_ns-begin)/1e6,3),
                        "start_ns":r.start_ns,"end_ns":r.end_ns,
                        "reported_decode_toks_s":float(rates[-1]) if rates else None,
                        "cloud_requests_this_runner":r.backend["cloud_requests_by_this_runner"],
                        "production_model_receipt": "model_sha256" in r.backend}), flush=True)
                except Exception as exc:
                    cause = exc.__cause__
                    stderr = getattr(cause, "stderr", "") or ""
                    reason = next((x for x in ("GPU lane is busy","Full placement", "Pinned model",
                                "failed; no output", "ambiguous", "owned locally") if x in stderr),
                                  "no confirmed completion")
                    print(json.dumps({"case":key,"lane":lane,"arm":arm,
                                      "failed":type(exc).__name__,"reason":reason}), flush=True)
finally:
    broker.close()
