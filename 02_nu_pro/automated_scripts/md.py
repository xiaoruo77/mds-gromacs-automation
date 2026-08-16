#!/usr/bin/env python3
"""Run or resume production MD from the NPT checkpoint."""

import argparse
import shutil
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
    dirs = work_dirs(project, args.work_id)
    core, output = dirs["core"], dirs["output"]
    if is_done(project, args.work_id, "md", [core / "md.gro", core / "md.cpt"]):
        print("[SKIP] production MD")
    else:
        command = grompp_command(cfg, "md", "md.mdp", "npt.gro", "md.tpr")
        command += ["-t", "npt.cpt"]
        run_live(command, core, core / "md_grompp.log")
        run_live(mdrun_command(cfg, "md", True), core, core / "md_console.log")
        mark_done(project, args.work_id, "md")
    for suffix in ("gro", "xtc", "edr", "log", "cpt", "tpr"):
        source = core / f"md.{suffix}"
        if source.is_file():
            shutil.copy2(source, output / f"md.{suffix}")
    print(f"Production outputs synchronized: {output}")


if __name__ == "__main__":
    main()
