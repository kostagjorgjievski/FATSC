#!/usr/bin/env python3
"""Oracle training entry point with idempotent run folder + validation gates.

This is a scaffold. Use --dry-run to validate config and create a run folder.
"""

import argparse
import json
from pathlib import Path
from datetime import datetime


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--horizon", type=int, required=True)
    parser.add_argument("--oracle", default="DLinear")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--runs-root", default="runs")
    args = parser.parse_args()

    timestamp = datetime.utcnow().strftime("%Y-%m-%d_%H%M%S")
    run_id = f"{timestamp}_{args.dataset}_h{args.horizon}_{args.oracle}_seed{args.seed}"
    run_dir = Path(args.runs_root) / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "artifacts").mkdir(exist_ok=True)

    config = {
        "dataset": args.dataset,
        "horizon": args.horizon,
        "oracle": args.oracle,
        "seed": args.seed,
        "created_at": datetime.utcnow().isoformat() + "Z",
    }
    (run_dir / "config.yaml").write_text(json.dumps(config, indent=2))

    if args.dry_run:
        (run_dir / "DONE.txt").write_text("DRY RUN ONLY\n")
        print(f"[dry-run] created {run_dir}")
        return

    raise NotImplementedError(
        "Training not yet wired. Use --dry-run for validation only."
    )


if __name__ == "__main__":
    main()
