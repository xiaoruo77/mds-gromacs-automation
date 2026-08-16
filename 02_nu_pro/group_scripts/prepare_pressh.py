#!/usr/bin/env python3
"""Orchestrate independent nu_pro stages through EM, NVT and NPT."""

import argparse
import os
import subprocess
import sys
from pathlib import Path


sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
FAMILY = HERE.parent
AUTO = FAMILY / "automated_scripts"
sys.path.insert(0, str(AUTO))

from workflow_common import (  # noqa: E402
    load_project,
    parse_txt,
    pdbfixer_python,
    positive_int,
    project_from_config,
    write_json,
)


COMMON_STAGES = (
    ("soft_find.py", "normal"),
    ("structure_audit.py", "pdbfixer"),
    ("repair_structure.py", "pdbfixer"),
    ("standardize_nucleic_termini.py", "normal"),
)
WORK_STAGES = (
    "force_choose.py",
    "protein_nucleic_topol.py",
    "box.py",
    "solvate.py",
    "ions_mdp_file.py",
    "add_ions.py",
    "make_ndx.py",
    "em_mdp_file.py",
    "em.py",
    "nvt_mdp_file.py",
    "nvt.py",
    "npt_mdp_file.py",
    "npt.py",
    "file_tidy.py",
)


def execute_stage(python, script, arguments):
    print(f"\n{'=' * 18} {script} {'=' * 18}", flush=True)
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    subprocess.run(
        [str(python), str(AUTO / script), *map(str, arguments)],
        check=True,
        env=env,
    )


def resolve_target(target):
    target = target.resolve()
    if target.is_file():
        cfg = parse_txt(target)
        configured_engine = cfg.get("auto_file_win", "").replace("\\", "/")
        if (
            "/02_pmemd_code/" in configured_engine
            or (cfg.get("structure_file") and not cfg.get("input_structure"))
        ):
            raise SystemExit(
                "配置/引擎不匹配：当前命令 nuprog 调用的是 GROMACS "
                "核酸-蛋白流程，但这个 txt 是 Amber 配置。\n"
                f"请改用：nuproa gs ful_md {target.name}"
            )
        execute_stage(sys.executable, "auto_inite.py", [target])
        project = project_from_config(target)
    elif target.is_dir():
        project = target
        execute_stage(sys.executable, "auto_inite.py", [project])
    else:
        raise SystemExit(f"参数文件或项目目录不存在：{target}")
    return load_project(project)


def prepare(target):
    project, cfg = resolve_target(target)
    for script, runtime in COMMON_STAGES:
        python = pdbfixer_python(cfg) if runtime == "pdbfixer" else sys.executable
        execute_stage(python, script, [project])
    copy_num = positive_int(cfg, "copy_num", 1)
    for work_id in range(1, copy_num + 1):
        print(f"\n########## PREPARE work_{work_id} / {copy_num} ##########", flush=True)
        for script in WORK_STAGES:
            execute_stage(sys.executable, script, [project, work_id])
        write_json(
            project / ".workflow" / f"work_{work_id}" / "prepared.done",
            {"status": "completed", "last_stage": "npt.py"},
        )
    print(f"\n[ALL DONE] EM/NVT/NPT complete for {copy_num} work(s)")
    print(f"Project: {project}")
    return project, cfg


def main():
    parser = argparse.ArgumentParser(
        description="Protein-nucleic preparation: one independently editable script per stage"
    )
    parser.add_argument("config_or_project", type=Path)
    args = parser.parse_args()
    prepare(args.config_or_project)


if __name__ == "__main__":
    main()
