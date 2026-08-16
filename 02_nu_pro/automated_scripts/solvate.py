#!/usr/bin/env python3
"""Add the force-field water configuration and update topology."""

import argparse
import shutil
from pathlib import Path

from workflow_common import (
    gmx_binary,
    is_done,
    load_project,
    mark_done,
    marker,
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
    output = core / "solvated.gro"
    snapshot = core / "topol_solvated.top"
    if is_done(project, args.work_id, "solvate", [output, snapshot]) or (
        marker(project, args.work_id, "solvate").is_file()
        and marker(project, args.work_id, "add_ions").is_file()
        and snapshot.is_file()
    ):
        print("[SKIP] solvation")
        return
    pristine = core / "topol_pre_solvation.top"
    if not pristine.is_file():
        raise SystemExit("缺少 topol_pre_solvation.top，请先运行 protein_nucleic_topol.py。")
    shutil.copy2(pristine, core / "topol.top")
    solvent = cfg.get("solvent_coordinate", "spc216.gro").strip() or "spc216.gro"
    command = [
        gmx_binary(cfg), "solvate", "-cp", "boxed.gro", "-cs", solvent,
        "-o", "solvated.gro", "-p", "topol.top",
    ] + split_extra(cfg, "solvate_extra_args")
    output_text = run_live(command, core, core / "solvate.log")
    shutil.copy2(core / "topol.top", snapshot)
    mark_done(project, args.work_id, "solvate", {"solvent_coordinate": solvent})
    waters = next(
        (line.strip() for line in output_text.splitlines() if "Number of solvent molecules" in line),
        "water count recorded in solvate.log",
    )
    print(f"Solvation ready: {waters}")


if __name__ == "__main__":
    main()
