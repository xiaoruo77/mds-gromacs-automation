#!/usr/bin/env python3
"""Build the ion TPR, add concentration-dependent salt, then neutralize."""

import argparse
import re
import shutil
from pathlib import Path

from workflow_common import (
    as_bool,
    gmx_binary,
    is_done,
    load_project,
    mark_done,
    nonnegative_float,
    run_live,
    split_extra,
    work_dirs,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("project", type=Path)
    parser.add_argument("work_id", type=int)
    args = parser.parse_args()
    project, cfg = load_project(args.project)
    core = work_dirs(project, args.work_id)["core"]
    output = core / "ions.gro"
    if is_done(project, args.work_id, "add_ions", [output]):
        print("[SKIP] salt and neutralization")
        return
    snapshot = core / "topol_solvated.top"
    if not snapshot.is_file():
        raise SystemExit("缺少 topol_solvated.top，请先运行 solvate.py。")
    shutil.copy2(snapshot, core / "topol.top")
    gmx = gmx_binary(cfg)
    grompp = [
        gmx, "grompp", "-f", "ions.mdp", "-c", "solvated.gro",
        "-p", "topol.top", "-o", "ions.tpr", "-po", "ions_expanded.mdp",
    ] + split_extra(cfg, "ions_extra_grompp_args")
    run_live(grompp, core, core / "ions_grompp.log")
    concentration = nonnegative_float(cfg, "salt_concentration_m", 0.15)
    neutralize = as_bool(cfg, "neutralize", True)
    command = [
        gmx, "genion", "-s", "ions.tpr", "-o", "ions.gro", "-p", "topol.top",
        "-pname", cfg.get("positive_ion_name", "NA") or "NA",
        "-nname", cfg.get("negative_ion_name", "CL") or "CL",
    ]
    if concentration > 0:
        command += ["-conc", str(concentration)]
    if neutralize:
        command.append("-neutral")
    if concentration == 0 and not neutralize:
        raise SystemExit("salt_concentration_m=0 且 neutralize=F，不需要运行 add_ions。")
    command += split_extra(cfg, "genion_extra_args")
    output_text = run_live(
        command, core, core / "genion.log",
        input_text=(cfg.get("solvent_group", "SOL").strip() or "SOL") + "\n",
    )
    attempts = re.findall(r"Will try to add\s+(\d+)\s+\S+\s+ions and\s+(\d+)\s+\S+\s+ions", output_text)
    details = {
        "salt_concentration_m": concentration,
        "neutralized": neutralize,
        "ion_counts_from_log": attempts[-1] if attempts else None,
    }
    mark_done(project, args.work_id, "add_ions", details)
    print(f"Ions ready: concentration={concentration:g} M; neutralize={neutralize}")


if __name__ == "__main__":
    main()
