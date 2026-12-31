"""Reviewer 2: aggregate replay and deterministic BoT-IoT position reconstruction.

No detector fitting, target selection, raw-data redistribution or independent
raw-to-results validation is performed. See README.md for commands.
"""
import argparse
import csv
from collections import Counter
import hashlib
import io
import json
import math
from pathlib import Path
import statistics
import zipfile

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
BOT_ROWS = 37_763_497
BOT_SEED = 19
CHUNK = 200_000
N_KEEP = 30_000
EXPECTED_POSITION_HASH = "ef778e2f065cfe31a2514ed50fa15e12c85c72932ada7fdcb883823e3a35a190"
EXPECTED_PILOT_HASH = "85bd734f869bb5577543445f5832e344dc35c9ac9e64ebfba3dc052dd9914a3f"
EXPECTED_BOT_COUNTS = {"0": 102, "1": 29898}


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def read_csv(path):
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def replay_aggregates(root, out):
    iot_path = root / "reviewer_revision/iot_replayed_metrics.csv"
    frozen_path = root / "CyberReliability_IoT23_validation/metrics.csv"
    assert iot_path.read_bytes() == frozen_path.read_bytes(), "Frozen metric bytes differ"
    iot = read_csv(iot_path)
    by = {(r["group"], r["method"], r["weighting"]): r for r in iot}
    assert len(by) == len(iot) == 60
    captures = sorted({r["group"] for r in iot})
    assert len(captures) == 6
    capture_rows = []
    for c in captures:
        a = by[c, "NB_confidence", "vector"]
        b = by[c, "NB_support", "vector"]
        row_a = by[c, "NB_confidence", "row"]
        row_b = by[c, "NB_support", "row"]
        assert a["prevalence"] == b["prevalence"]
        assert a["unique_vectors"] == b["unique_vectors"]
        benign = float(row_a["prevalence"]) == 0
        capture_rows.append({
            "capture": c,
            "group": "benign_only" if benign else "mixed_label",
            "rows": int(a["n"]),
            "unique_pairs": int(a["unique_vectors"]),
            "attack_rows": round(float(row_a["prevalence"]) * int(a["n"])),
            "confidence_vector_aurc": float(a["aurc"]),
            "support_vector_aurc": float(b["aurc"]),
            "support_minus_confidence": float(b["aurc"]) - float(a["aurc"]),
            "nb_row_auroc": row_a["auroc"],
            "nb_vector_auroc": a["auroc"],
            "confidence_vector_false_clear_at_nominal_80": a["false_clear80"],
            "support_vector_false_clear_at_nominal_80": b["false_clear80"],
            "confidence_row_false_clear_at_nominal_80": row_a["false_clear80"],
            "support_row_false_clear_at_nominal_80": row_b["false_clear80"],
        })
    assert sum(r["rows"] for r in capture_rows) == 43009
    groups = []
    for label in ["benign_only", "mixed_label", "all"]:
        rows = [r for r in capture_rows if label == "all" or r["group"] == label]
        groups.append({
            "group": label, "captures": len(rows),
            "mean_confidence_vector_aurc": statistics.mean(r["confidence_vector_aurc"] for r in rows),
            "mean_support_vector_aurc": statistics.mean(r["support_vector_aurc"] for r in rows),
            "mean_support_minus_confidence": statistics.mean(r["support_minus_confidence"] for r in rows),
        })
    assert [r["captures"] for r in groups] == [2, 4, 6]
    assert [round(r["mean_support_minus_confidence"], 4) for r in groups] == [.2642, -.0533, .0526]
    case8 = next(r for r in capture_rows if r["capture"].endswith("8-1"))
    case42 = next(r for r in capture_rows if r["capture"].endswith("42-1"))
    assert case8["unique_pairs"] == 3 and case8["rows"] == 10403
    assert case42["attack_rows"] == 6 and case42["unique_pairs"] == 41
    assert float(case42["nb_row_auroc"]) == float(case42["nb_vector_auroc"]) == 0
    assert float(case42["confidence_vector_false_clear_at_nominal_80"]) == float(case42["support_vector_false_clear_at_nominal_80"]) == 1
    write_csv(out / "iot_capture_details.csv", capture_rows)
    write_csv(out / "iot_subgroup_contrasts.csv", groups)

    cost_path = root / "CyberStableBN_v08/macro.csv"
    costs = []
    for r in read_csv(cost_path):
        key = (r["model"], r["policy"])
        if (float(r["k"]) == 10 and r["protocol"] == "batch"
                and float(r["nominal_coverage"]) == .8
                and key in {("NB", "conflict_penalty"), ("Stable", "conflict_penalty"),
                            ("Stable", "envelope"), ("AllAlert", "random_defer")}):
            fc, fa, d0, d1 = map(float, [r["miss"], r["false_alert"], r["benign_defer"], r["attack_defer"]])
            c = (10 * fc + fa + .25 * (d0 + d1)) / 2
            original = float(r["balanced_total_cost"])
            assert math.isclose(c, original, rel_tol=0, abs_tol=1e-14)
            costs.append({"model": r["model"], "policy": r["policy"], "subset": r["subset"],
                          "k": 10, "nominal_coverage": .8, "coverage": float(r["coverage"]),
                          "FC": fc, "FA": fa, "D0": d0, "D1": d1,
                          "archived_cost": original, "recomputed_cost": c,
                          "absolute_difference": abs(c - original)})
    assert len(costs) == 8
    lookup = {(r["model"], r["policy"], r["subset"]): round(r["recomputed_cost"], 5) for r in costs}
    assert lookup == {("NB", "conflict_penalty", "novel_vectors"): .43046,
                      ("NB", "conflict_penalty", "all"): .45520,
                      ("AllAlert", "random_defer", "novel_vectors"): .44990,
                      ("AllAlert", "random_defer", "all"): .45012,
                      ("Stable", "conflict_penalty", "novel_vectors"): .45862,
                      ("Stable", "conflict_penalty", "all"): .49241,
                      ("Stable", "envelope", "novel_vectors"): .50095,
                      ("Stable", "envelope", "all"): .48128}
    write_csv(out / "cost_formula_replay.csv", costs)

    baselines = []
    for version, methods in [("v05", {"NB", "Stable_uniform", "Logistic"}),
                             ("v06", {"NB_pool", "Stable_pool", "Logistic_domain_class_balanced"})]:
        path = root / f"CyberStableBN_{version}/macro.csv"
        for r in read_csv(path):
            if r["subset"] == "novel_vectors" and r["method"] in methods:
                baselines.append({"stage": version, "method": r["method"],
                                  "auroc": float(r["auroc"]), "brier": float(r["brier"]),
                                  "balanced_accuracy": float(r["balanced_accuracy"])})
    assert len(baselines) == 6
    write_csv(out / "baseline_configurations.csv", baselines)


def reconstruct_bot(out, pilot=None):
    import numpy as np
    import pandas as pd
    rng = np.random.default_rng(BOT_SEED)
    keep = None
    for start in range(0, BOT_ROWS, CHUNK):
        stop = min(start + CHUNK, BOT_ROWS)
        chunk = pd.DataFrame({"position": np.arange(start, stop, dtype=np.int64),
                              "_key": rng.random(stop - start)}).nsmallest(N_KEEP, "_key")
        keep = chunk if keep is None else pd.concat([keep, chunk], ignore_index=True).nsmallest(N_KEEP, "_key")
    assert len(keep) == N_KEEP and keep.position.is_unique and keep._key.is_unique
    serialized = "".join(f"{i}\n" for i in keep.position).encode("ascii")
    digest = sha256(serialized)
    assert digest == EXPECTED_POSITION_HASH, "Sampling-position replay mismatch"
    report = {
        "source_member": "befb58edf3428167_MOHANAD_A4706/data/NF-BoT-IoT-v2.csv",
        "source_row_count_recorded": BOT_ROWS,
        "source_class_counts_recorded": {"0": 135037, "1": 37628460},
        "seed": BOT_SEED, "chunk_size": CHUNK, "sample_size": N_KEEP,
        "sampling_algorithm": "NumPy default_rng (PCG64) uniform random priorities; retain globally smallest priorities using pandas nsmallest in source CSV row order",
        "original_numpy_version": "2.3.5", "original_pandas_version": "2.2.3",
        "position_indexing": "zero-based data-row positions, excluding CSV header",
        "position_serialization": "ascending random-priority order; one ASCII decimal position followed by LF per line",
        "position_sha256": digest,
        "unique_positions": N_KEEP,
        "retained_pilot_BoT_class_counts_verified": EXPECTED_BOT_COUNTS,
        "retained_pilot_csv_gz_sha256": EXPECTED_PILOT_HASH,
        "raw_source_match_verified": False,
        "limitation": "Original full BoT-IoT ZIP unreadable at expansion; position replay does not verify original raw rows or regenerate their feature values.",
    }
    if pilot:
        with zipfile.ZipFile(pilot) as z:
            original = json.loads(z.read("manifest.json"))
            source = next(x for x in original["source_scans"] if x["member"].endswith("NF-BoT-IoT-v2.csv"))
            assert source["member"] == report["source_member"]
            assert source["total"] == BOT_ROWS and source["seed"] == BOT_SEED
            assert source["labels"] == report["source_class_counts_recorded"]
            assert original["numpy"] == report["original_numpy_version"]
            assert original["pandas"] == report["original_pandas_version"]
            assert original["sample_per_domain"] == N_KEEP
            raw = z.read("pilot_sample.csv.gz")
            assert sha256(raw) == EXPECTED_PILOT_HASH
            data = pd.read_csv(io.BytesIO(raw), compression="gzip")
            counts = dict(Counter(str(int(v)) for v in data.loc[data.domain == "BoT", "Label"]))
            assert counts == EXPECTED_BOT_COUNTS
    (out / "bot_sampling_manifest.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print("BoT deterministic position digest verified; raw source matching not verified.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=BASE)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--pilot-archive", type=Path, help="Optional original private pilot ZIP; verifies the reported retained sample and metadata, not full raw source")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    replay_aggregates(args.root, args.output)
    reconstruct_bot(args.output, args.pilot_archive)
    print("Reviewer 2 aggregate checks complete.")


if __name__ == "__main__":
    main()
