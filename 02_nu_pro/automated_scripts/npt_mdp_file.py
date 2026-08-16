#!/usr/bin/env python3
"""Create or distribute the restrained NPT MDP file."""

import argparse
from pathlib import Path

from workflow_common import (
    as_bool,
    coupling_block,
    dynamics_common,
    is_done,
    load_project,
    mark_done,
    materialize_mdp,
    output_block,
    positive_float,
    work_dirs,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("project", type=Path)
    parser.add_argument("work_id", type=int)
    args = parser.parse_args()
    project, cfg = load_project(args.project)
    core = work_dirs(project, args.work_id)["core"]
    output = core / "npt.mdp"
    if is_done(project, args.work_id, "npt_mdp", [output]):
        print("[SKIP] npt.mdp")
        return
    dt = positive_float(cfg, "dt_ps", 0.002)
    time_ps = positive_float(cfg, "npt_time_ps", 100.0)
    temperature = positive_float(cfg, "temperature_k", 300.0)
    define = "-DPOSRES" if as_bool(cfg, "npt_position_restraints", True) else ""
    generated = (
        "title = restrained NPT equilibration\n"
        + dynamics_common(cfg)
        + coupling_block(cfg, True)
        + "refcoord_scaling = com\ngen_vel = no\n"
        + output_block(cfg)
    )
    updates = {
        "dt": dt,
        "nsteps": round(time_ps / dt),
        "continuation": "yes",
        "define": define,
        "tc-grps": f"{cfg.get('solute_group_name', 'Protein_Nucleic') or 'Protein_Nucleic'} Water_and_ions",
        "ref-t": f"{temperature:g} {temperature:g}",
        "pcoupl": cfg.get("barostat", "C-rescale") or "C-rescale",
        "gen-vel": "no",
    }
    parsed = materialize_mdp(cfg, "npt", generated, output, updates)
    mark_done(project, args.work_id, "npt_mdp", parsed)


if __name__ == "__main__":
    main()
