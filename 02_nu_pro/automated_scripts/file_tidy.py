#!/usr/bin/env python3
"""Copy restart essentials and optionally remove reproducible intermediates."""

import argparse
import shutil
from pathlib import Path

from workflow_common import as_bool, load_project, mark_done, work_dirs


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("project", type=Path)
    parser.add_argument("work_id", type=int)
    args = parser.parse_args()
    project, cfg = load_project(args.project)
    dirs = work_dirs(project, args.work_id)
    core, final = dirs["core"], dirs["final"]
    names = [
        "topol.top", "index.ndx", "ions.gro",
        "em.mdp", "nvt.mdp", "npt.mdp", "md.mdp",
        "npt.gro", "npt.cpt",
    ]
    names += [path.name for path in core.glob("*.itp")]
    copied = []
    for name in dict.fromkeys(names):
        source = core / name
        if source.is_file():
            shutil.copy2(source, final / name)
            copied.append(name)
    removed = []
    if as_bool(cfg, "cleanup_reproducible_intermediates", True):
        for name in (
            "boxed.gro", "solvated.gro", "ions.tpr", "index_probe.ndx",
            "mdout.mdp", "ions_expanded.mdp", "em_expanded.mdp",
            "nvt_expanded.mdp", "npt_expanded.mdp", "md_expanded.mdp",
        ):
            path = core / name
            if path.is_file():
                path.unlink()
                removed.append(name)
    mark_done(project, args.work_id, "file_tidy", {"copied": copied, "removed": removed})
    print(f"Final input: {len(copied)} essential files; removed {len(removed)} reproducible intermediates")


if __name__ == "__main__":
    main()
