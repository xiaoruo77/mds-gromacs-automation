#!/usr/bin/env python3
"""Run NVT equilibration."""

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
    if is_done(project, args.work_id, "nvt", [core / "nvt.gro", core / "nvt.cpt"]):
        print("[SKIP] NVT")
        return
    command = grompp_command(cfg, "nvt", "nvt.mdp", "em.gro", "nvt.tpr")
    command += ["-r", "em.gro"]
    run_live(command, core, core / "nvt_grompp.log")
    run_live(mdrun_command(cfg, "nvt", True), core, core / "nvt_console.log")
    mark_done(project, args.work_id, "nvt")
    print("NVT complete.")


if __name__ == "__main__":
    main()
