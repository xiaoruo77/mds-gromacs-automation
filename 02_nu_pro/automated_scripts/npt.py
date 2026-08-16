#!/usr/bin/env python3
"""Run NPT equilibration."""

import argparse
from pathlib import Path

from workflow_common import (
    grompp_command,
    is_done,
    load_project,
    mark_done,
    mdrun_command,
    run_live,
    work_dirs,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("project", type=Path)
    parser.add_argument("work_id", type=int)
    args = parser.parse_args()
    project, cfg = load_project(args.project)
    core = work_dirs(project, args.work_id)["core"]
    if is_done(project, args.work_id, "npt", [core / "npt.gro", core / "npt.cpt"]):
        print("[SKIP] NPT")
        return
    command = grompp_command(cfg, "npt", "npt.mdp", "nvt.gro", "npt.tpr")
    command += ["-r", "nvt.gro", "-t", "nvt.cpt"]
    run_live(command, core, core / "npt_grompp.log")
    run_live(mdrun_command(cfg, "npt", True), core, core / "npt_console.log")
    mark_done(project, args.work_id, "npt")
    print("NPT complete.")


if __name__ == "__main__":
    main()
