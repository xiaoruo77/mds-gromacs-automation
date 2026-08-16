#!/usr/bin/env python3
"""Create or distribute the EM MDP file."""

import argparse
from pathlib import Path

from workflow_common import (
    is_done,
    load_project,
    mark_done,
    materialize_mdp,
    positive_float,
    positive_int,
    work_dirs,
)


GENERATED = """integrator = steep
nsteps = 10000
emtol = 500
emstep = 0.01
cutoff-scheme = Verlet
nstlist = 20
rlist = 1.0
coulombtype = PME
rcoulomb = 1.0
vdwtype = cutoff
rvdw = 1.0
DispCorr = EnerPres
pbc = xyz
"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("project", type=Path)
    parser.add_argument("work_id", type=int)
    args = parser.parse_args()
    project, cfg = load_project(args.project)
    output = work_dirs(project, args.work_id)["core"] / "em.mdp"
    if is_done(project, args.work_id, "em_mdp", [output]):
        print("[SKIP] em.mdp")
        return
    parsed = materialize_mdp(
        cfg, "em", GENERATED, output,
        {
            "integrator": cfg.get("em_integrator", "steep") or "steep",
            "nsteps": positive_int(cfg, "em_steps", 10000),
            "emtol": positive_float(cfg, "em_tolerance", 500.0),
            "emstep": positive_float(cfg, "em_step_nm", 0.01),
        },
    )
    mark_done(project, args.work_id, "em_mdp", parsed)


if __name__ == "__main__":
    main()
