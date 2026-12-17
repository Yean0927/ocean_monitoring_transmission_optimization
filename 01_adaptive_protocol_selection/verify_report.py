"""Check the Chapter 3 report against the repository archives."""

import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

MODULE = Path(__file__).resolve().parent
GRID = MODULE / "sample_results/protocol_evaluation"
XGBOOST = MODULE.parent / "04_ablation_experiments/xgboost_features"
DATA = XGBOOST / "data"


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def check(name, actual, expected):
    if actual != expected:
        raise ValueError(f"{name}: got {actual!r}, expected {expected!r}")


def check_data():
    raw = read(GRID / "protocol-evaluation-results.csv")
    check("runs", (len(raw), sum(r["status"] == "ok" for r in raw)), (12000, 11999))
    anchors = read(GRID / "real-anchor-labels-random-interval.csv")
    intervals = Counter((float(r["min_send_interval_ms"]), float(r["max_send_interval_ms"]))
                        for r in anchors)
    check("intervals", intervals, {(1, 5): 999, (5, 20): 1000, (20, 80): 1000, (80, 200): 1000})
    path = DATA / "jittered-training-samples-12000.csv"
    samples = read(path)
    for rows, counts in [(anchors, (428, 551, 2220, 800)), (samples, (1317, 1909, 6374, 2400))]:
        labels = Counter(row["best_protocol"] for row in rows)
        check("labels", labels, dict(zip(("TCP_CUBIC", "TCP_BBR", "QUIC_BBR", "NO_DELIVERY"), counts)))
    model = XGBOOST / "model"
    meta = json.loads((model / "metadata.json").read_text(encoding="utf-8"))
    check("dataset hash", hashlib.sha256(path.read_bytes()).hexdigest(), meta["dataset_sha256"])
    split = read(model / "split.csv")
    check("split", Counter(r["partition"] for r in split), {"train": 7200, "test": 2400})
    check("sample IDs", sorted(r["sample_id"] for r in split),
          sorted(r["sample_id"] for r in samples if r["best_protocol"] != "NO_DELIVERY"))
    print("Tables 3-2 to 3-5 OK: 3999 complete scenarios, 12000 samples, 7200 train / 2400 test")


def check_models():
    results = MODULE / "sample_results/model_results"
    baseline = read(results / "model-metrics.csv")
    tuned = read(XGBOOST / "provenance/historical-metrics.csv")
    rows = {row["model"].removesuffix("-Fine"): row for row in baseline + tuned}
    fields = (
        "accuracy", "macro_f1", "macro_auc", "weighted_auc",
        "avg_selected_mbps", "oracle_gap_mbps",
    )
    table = read(results / "table-3-7.csv")
    check("model count", len(table), 10)
    for expected in table:
        name = expected["model"]
        check(name, tuple(float(rows[name][field]) for field in fields),
              tuple(float(expected[field]) for field in fields))
    print("Table 3-7 OK: 10 methods x 6 metrics")


if __name__ == "__main__":
    check_data()
    check_models()
