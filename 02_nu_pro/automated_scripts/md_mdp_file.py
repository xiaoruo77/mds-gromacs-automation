#!/usr/bin/env python3
"""Create/distribute production MDP and apply md_time_ns when supplied."""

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
    normalize_number,
    output_block,
    positive_float,
    positive_int,
    template_for_stage,
    work_dirs,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("project", type=Path)
    parser.add_argument("work_id", type=int)
    args = parser.parse_args()
    project, cfg = load_project(args.project)
    core = work_dirs(project, args.work_id)["core"]
    output = core / "md.mdp"
    if is_done(project, args.work_id, "md_mdp", [output]):
        print("[SKIP] md.mdp")
        return
    dt = positive_float(cfg, "dt_ps", 0.002)
    ns_raw = normalize_number(cfg.get("md_time_ns", ""))
    steps_raw = cfg.get("md_steps", "").strip()
    template = template_for_stage(cfg, "md")
    updates = {
        "dt": dt,
        "continuation": "yes",
        "tc-grps": f"{cfg.get('solute_group_name', 'Protein_Nucleic') or 'Protein_Nucleic'} Water_and_ions",
        "pcoupl": cfg.get("production_barostat", cfg.get("barostat", "C-rescale")) or "C-rescale",
        "gen-vel": "no",
        "define": "-DPOSRES" if as_bool(cfg, "md_position_restraints", False) else "",
    }
    if ns_raw:
        ns = positive_float(cfg, "md_time_ns")
        updates["nsteps"] = round(ns * 1000.0 / dt)
    elif steps_raw:
        updates["nsteps"] = positive_int(cfg, "md_steps")
    elif template is None:
        raise SystemExit("生成 MD MDP 时必须填写 md_time_ns 或 md_steps。")
    generated = (
        "title = protein-nucleic production MD\n"
        + dynamics_common(cfg)
        + coupling_block(cfg, True)
        + "gen_vel = no\n"
        + output_block(cfg)
    )
    parsed = materialize_mdp(cfg, "md", generated, output, updates)
    time_ns = int(parsed["nsteps"]) * float(parsed.get("dt", dt)) / 1000.0
    parsed["resolved_time_ns"] = time_ns
    mark_done(project, args.work_id, "md_mdp", parsed)
    print(f"Production length: {parsed['nsteps']} steps = {time_ns:g} ns")


if __name__ == "__main__":
    main()
