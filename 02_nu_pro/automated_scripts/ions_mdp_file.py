#!/usr/bin/env python3
"""Create or distribute the short GROMPP input used before genion."""

import argparse
from pathlib import Path

from workflow_common import (
    is_done,
    load_project,
    mark_done,
    materialize_mdp,
    positive_int,
    work_dirs,
)


GENERATED = """integrator = steep
nsteps = 500
emtol = 1000
cutoff-scheme = Verlet
nstlist = 20
rlist = 1.0
coulombtype = cutoff
rcoulomb = 1.0
vdwtype = cutoff
rvdw = 1.0
pbc = xyz
"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("project", type=Path)
    parser.add_argument("work_id", type=int)
    args = parser.parse_args()
    project, cfg = load_project(args.project)
    core = work_dirs(project, args.work_id)["core"]
    output = core / "ions.mdp"
    if is_done(project, args.work_id, "ions_mdp", [output]):
        print("[SKIP] ions.mdp")
        return
    parsed = materialize_mdp(
        cfg,
        "ions",
        GENERATED,
        output,
        {"integrator": "steep", "nsteps": positive_int(cfg, "ions_grompp_steps", 500)},
    )
    mark_done(project, args.work_id, "ions_mdp", parsed)


if __name__ == "__main__":
    main()
