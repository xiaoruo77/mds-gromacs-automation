#!/usr/bin/env python3
"""Run energy minimization."""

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
    if is_done(project, args.work_id, "em", [core / "em.gro"]):
        print("[SKIP] EM")
        return
    run_live(
        grompp_command(cfg, "em", "em.mdp", "ions.gro", "em.tpr"),
        core, core / "em_grompp.log",
    )
    run_live(mdrun_command(cfg, "em", False), core, core / "em_console.log")
    if not (core / "em.gro").is_file():
        raise SystemExit("EM 未生成 em.gro。")
    mark_done(project, args.work_id, "em")
    print("EM complete.")


if __name__ == "__main__":
    main()
