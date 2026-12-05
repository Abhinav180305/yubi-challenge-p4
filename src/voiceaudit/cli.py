"""End-to-end run: train, audit synthetic calls, measure, write reports."""
import argparse
import html
import json
import platform
import time
from collections import Counter
from itertools import islice
from pathlib import Path

from .data import EVAL, calls, sentences
from .engine import Auditor
from .model import RiskModel


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--calls", type=int, default=100_000)
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--batch", type=int, default=2000)
    ap.add_argument("--input", help="audit your own JSONL file instead of synthetic calls")
    ap.add_argument("--out", default="out")
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    model = RiskModel()
    auditor = Auditor(model)

    def from_file():
        with open(args.input, encoding="utf-8") as fh:
            for line in fh:
                if line.strip():
                    try:
                        yield json.loads(line), None
                    except json.JSONDecodeError:
                        yield None, None

    stream = from_file() if args.input else calls(args.calls, args.seed)
    status, rules, quality = Counter(), Counter(), Counter()
    latencies, examples, audit_time, total = [], [], 0.0, 0
    with open(out / "results.jsonl", "w", encoding="utf-8") as sink:
        while chunk := list(islice(stream, args.batch)):
            t0 = time.perf_counter()
            results = auditor.audit([c for c, _ in chunk])
            dt = time.perf_counter() - t0
            audit_time += dt
            latencies.append(dt * 1000)
            total += len(chunk)
            for r in results:
                sink.write(json.dumps(r) + "\n")
                status[r["status"]] += 1
                rules.update({v["rule"] for v in r["violations"]})
                if r["status"] != "PASS" and len(examples) < 25:
                    examples.append(r)
            if not args.input:
                for (_, truth), r in zip(chunk, results):
                    flagged = r["status"] != "PASS"
                    quality["tp" if truth and flagged else "fn" if truth else "fp" if flagged else "tn"] += 1
                    if truth:
                        hit = truth <= {v["rule"] for v in r["violations"]}
                        kind = next(iter(truth))
                        quality[f"n:{kind}"] += 1
                        quality[f"hit:{kind}"] += hit
    latencies.sort()
    pct = lambda q: round(latencies[min(len(latencies) - 1, int(q * len(latencies)))], 1) if latencies else 0
    report = {"calls": total, "status": dict(status), "violations": dict(rules),
              "audit_seconds": round(audit_time, 2),
              "calls_per_second": round(total / audit_time) if audit_time else 0,
              "batch_size": args.batch, "batch_ms_p50": pct(.5), "batch_ms_p99": pct(.99),
              "python": platform.python_version(), "machine": platform.machine()}
    if not args.input:
        tp, fp, fn = quality["tp"], quality["fp"], quality["fn"]
        report["flagging"] = {"precision": round(tp / max(tp + fp, 1), 4), "recall": round(tp / max(tp + fn, 1), 4),
                              "false_negatives": fn, "false_positives": fp}
        report["recall_by_kind"] = {k[2:]: round(quality[f"hit:{k[2:]}"] / v, 4)
                                    for k, v in sorted(quality.items()) if k.startswith("n:")}
        rows = sentences(EVAL, 50, args.seed)
        scored = model.score([t for t, _ in rows])
        report["classifier_heldout"] = {
            label: round(sum((s[2] == "safe") if label == "safe" else (s[2] != "safe")
                             for s, (_, y) in zip(scored, rows) if y == label)
                         / sum(y == label for _, y in rows), 4) for label in EVAL}
    report["total_seconds"] = round(time.perf_counter() - started, 2)
    (out / "report.json").write_text(json.dumps(report, indent=2))
    esc = lambda x: html.escape(json.dumps(x, indent=2))
    (out / "report.html").write_text(
        "<!doctype html><meta charset=utf-8><title>Voice Audit</title>"
        "<style>body{font:15px system-ui;max-width:900px;margin:2em auto;padding:0 16px}pre{background:#f3f3f3;padding:12px;overflow:auto}</style>"
        f"<h1>Voice agent audit</h1><h2>Summary</h2><pre>{esc(report)}</pre><h2>Flagged calls (sample)</h2><pre>{esc(examples)}</pre>")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
