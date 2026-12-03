"""Generate with local llama.cpp or audit the published corpus without a model."""

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
import tempfile
from urllib.request import Request, urlopen

from shipping import prompt, reference_actions, reset, step


MODEL = "Qwen/Qwen2.5-0.5B-Instruct-GGUF"
REVISION = "9217f5db79a29953eb74d5343926648285ec7e67"
MODEL_FILE = "qwen2.5-0.5b-instruct-q4_k_m.gguf"
MODEL_HASH = "74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db"
GRAMMAR = "root ::= [ABCX]"
TEMPERATURE = 0.8
TOP_P = 0.95
TOP_K = 40


def generation_settings():
    return {"model": MODEL, "revision": REVISION, "model_file": MODEL_FILE,
            "model_sha256": MODEL_HASH, "backend": "llama.cpp b12939 CPU",
            "temperature": TEMPERATURE, "top_p": TOP_P, "top_k": TOP_K,
            "max_new_tokens": 1, "grammar": GRAMMAR}


def validate_schedule(first, tasks, trials):
    if any(type(value) is not int for value in (first, tasks, trials)):
        raise ValueError("Task and trial counts and the first seed must be integers")
    if first < 0 or tasks < 1 or not 1 <= trials <= 100:
        raise ValueError("Expected positive task count, nonnegative first seed and 1..100 trials")


def run_seed(task, trial):
    return 100_000 + 100 * task + trial


def complete(url, order, seed):
    chat = ("<|im_start|>system\nYou are a dispatch clerk. Reply with a single action."
            "<|im_end|>\n<|im_start|>user\n" + prompt(order)
            + "<|im_end|>\n<|im_start|>assistant\n")
    payload = {"prompt": chat, "seed": seed, "temperature": TEMPERATURE, "top_p": TOP_P,
               "top_k": TOP_K, "n_predict": 1, "grammar": GRAMMAR, "cache_prompt": True}
    req = Request(url + "/completion", data=json.dumps(payload).encode(),
                  headers={"Content-Type": "application/json"})
    with urlopen(req, timeout=120) as response:
        return json.load(response)["content"]


def derive(records, first, tasks, trials):
    validate_schedule(first, tasks, trials)
    if len(records) != tasks * trials:
        raise ValueError("Record count does not match the declared schedule")
    accepted, rejected = [], []
    seen = set()
    outcomes = defaultdict(set)
    reasons = Counter()
    grid = {(t, k) for t in range(first, first + tasks) for k in range(trials)}
    for row in records:
        task, trial = row["task_seed"], row["trial"]
        key = (task, trial)
        if any(type(value) is not int for value in (task, trial, row["sample_seed"])):
            raise ValueError(f"Invalid run identifiers: {key}")
        if key not in grid or row["sample_seed"] != run_seed(task, trial):
            raise ValueError(f"Unexpected or repeated run: {key}")
        grid.remove(key)
        order = reset(task)
        action = row["action"]
        if not isinstance(action, str):
            raise ValueError(f"Non-text action at {key}")
        passed, reason = step(order, action)
        if row["passed"] is not passed or row["reason"] != reason:
            raise ValueError(f"Verifier disagrees on {key}")
        if passed != (action.strip() in reference_actions(order)):
            raise ValueError(f"Reference disagrees on {key}")
        expanded = {**row, "order": order.public_state()}
        outcomes[task].add(passed)
        if not passed:
            rejected.append(expanded)
            reasons[reason] += 1
        elif (task, action.strip()) not in seen:
            accepted.append(expanded)
            seen.add((task, action.strip()))
    if grid:
        raise ValueError(f"Missing {len(grid)} scheduled runs")
    total = len(records)
    passes = total - len(rejected)
    summary = {"generated": total, "passed": passes, "failed": len(rejected),
               "kept": len(accepted), "duplicate_pass_removed": passes - len(accepted),
               "task_all_pass": sum(v == {True} for v in outcomes.values()),
               "task_mixed": sum(len(v) == 2 for v in outcomes.values()),
               "task_all_fail": sum(v == {False} for v in outcomes.values()),
               "failure_reasons": dict(sorted(reasons.items()))}
    return accepted, rejected, summary


def save_lines(path, rows):
    with path.open("w", encoding="utf-8", newline="\n") as out:
        for row in rows:
            print(json.dumps(row, ensure_ascii=False), file=out)


def read_lines(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def generate(args):
    dest = args.data
    if dest.exists():
        raise ValueError("Choose a new output directory; an existing corpus is never overwritten.")
    validate_schedule(args.first, args.tasks, args.trials)
    with urlopen(args.server + "/props", timeout=10) as response:
        props = json.load(response)
    if Path(props["model_path"]).name != MODEL_FILE or not props["build_info"].startswith("b12939-"):
        raise ValueError("Use the documented model file and llama.cpp release to match the manifest.")
    records = []
    for task in range(args.first, args.first + args.tasks):
        order = reset(task)
        for trial in range(args.trials):
            seed = run_seed(task, trial)
            action = complete(args.server, order, seed)
            passed, reason = step(order, action)
            records.append({"task_seed": task, "trial": trial, "sample_seed": seed,
                            "action": action, "passed": passed, "reason": reason})
        print(f"Task {task}: {len(records)} generations", flush=True)
    accepted, rejected, summary = derive(records, args.first, args.tasks, args.trials)
    manifest = {**generation_settings(),
                "first": args.first, "tasks": args.tasks, "trials": args.trials,
                "counts": summary}
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        stage = Path(tmp) / "dataset"
        stage.mkdir()
        save_lines(stage / "runs.jsonl", records)
        save_lines(stage / "accepted.jsonl", accepted)
        save_lines(stage / "rejected.jsonl", rejected)
        (stage / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        stage.rename(dest)
    print(json.dumps(summary))


def audit(dest):
    manifest = json.loads((dest / "manifest.json").read_text(encoding="utf-8"))
    for field, expected in generation_settings().items():
        if manifest.get(field) != expected:
            raise ValueError(f"Recorded {field} differs from the generator setting")
    runs = read_lines(dest / "runs.jsonl")
    kept, rejected, counts = derive(runs, manifest["first"], manifest["tasks"], manifest["trials"])
    for name, expected in (("accepted", kept), ("rejected", rejected)):
        if json.dumps(read_lines(dest / (name + ".jsonl")), sort_keys=True) != json.dumps(expected, sort_keys=True):
            raise ValueError(f"{name}.jsonl differs from recomputed records")
    if counts != manifest["counts"]:
        raise ValueError("Stored and recomputed totals differ")
    print(json.dumps(counts, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    create = sub.add_parser("generate")
    create.add_argument("--server", default="http://127.0.0.1:18919")
    create.add_argument("--first", type=int, default=100)
    create.add_argument("--tasks", type=int, default=24)
    create.add_argument("--trials", type=int, default=4)
    create.add_argument("--data", type=Path, required=True)
    check = sub.add_parser("audit")
    check.add_argument("--data", type=Path, default=Path("data"))
    args = parser.parse_args()
    if args.command == "generate":
        generate(args)
    else:
        audit(args.data)
