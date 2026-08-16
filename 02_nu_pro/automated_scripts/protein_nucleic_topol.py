#!/usr/bin/env python3
"""Run pdb2gmx for the complete protein-RNA/DNA complex."""

import argparse
import re
import shutil
from pathlib import Path

from workflow_common import (
    gmx_binary,
    is_done,
    load_project,
    mark_done,
    positive_int,
    run_live,
    split_extra,
    work_dirs,
)


def select_forcefield(core, cfg):
    choices = sorted(core.glob("*.ff"))
    name = cfg.get("ff_name", "").strip()
    if name:
        return name[:-3] if name.endswith(".ff") else name
    index = positive_int(cfg, "ff_idx", 1)
    if index > len(choices):
        raise SystemExit("已部署的力场与 ff_idx 不一致。")
    return choices[index - 1].name[:-3]


def select_water(core, forcefield, cfg):
    declared = core / f"{forcefield}.ff" / "watermodels.dat"
    models = []
    if declared.is_file():
        models = [
            line.split()[0]
            for line in declared.read_text(encoding="utf-8", errors="ignore").splitlines()
            if line.strip() and not line.lstrip().startswith(";")
        ]
    name = cfg.get("water_name", "").strip()
    if name:
        if models and name.lower() not in {item.lower() for item in models}:
            raise SystemExit(
                f"{forcefield}.ff 不声明水模型 {name}；可选：{', '.join(models)}"
            )
        return name
    index = positive_int(cfg, "water_idx", 1)
    if not models or index > len(models):
        raise SystemExit("water_idx 超出 watermodels.dat 范围。")
    return models[index - 1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("project", type=Path)
    parser.add_argument("work_id", type=int)
    args = parser.parse_args()
    project, cfg = load_project(args.project)
    dirs = work_dirs(project, args.work_id)
    core, processed = dirs["core"], dirs["processed"]
    required = [core / "processed.gro", core / "topol.top", core / "topol_pre_solvation.top"]
    if is_done(project, args.work_id, "topology", required):
        print("[SKIP] pdb2gmx topology")
        return
    ready = project / "0_start_files" / "structure_ready.pdb"
    structure = processed / "structure_ready.pdb"
    shutil.copy2(ready, structure)
    forcefield = select_forcefield(core, cfg)
    water = select_water(core, forcefield, cfg)
    command = [
        gmx_binary(cfg), "pdb2gmx",
        "-f", structure,
        "-o", "processed.gro",
        "-p", "topol.top",
        "-i", "posre.itp",
        "-ff", forcefield,
        "-water", water,
    ]
    if cfg.get("ignore_input_hydrogens", "T").strip().lower() not in {"f", "false", "否", "关闭"}:
        command.append("-ignh")
    command += split_extra(cfg, "pdb2gmx_extra_args")
    output = run_live(command, core, core / "pdb2gmx.log")
    shutil.copy2(core / "topol.top", core / "topol_pre_solvation.top")
    charge = re.findall(r"Total charge in system\s+([+-]?\d+(?:\.\d+)?)", output)
    details = {
        "force_field": forcefield,
        "water_model": water,
        "charge_before_ions_e": float(charge[-1]) if charge else None,
    }
    mark_done(project, args.work_id, "topology", details)
    print(f"Topology ready: forcefield={forcefield}; water={water}; charge={details['charge_before_ions_e']}")


if __name__ == "__main__":
    main()
