#!/usr/bin/env python3
"""Create one project directory and copy the original PDB/mmCIF into it."""

import argparse
import shutil
from pathlib import Path

from workflow_common import (
    gmx_binary,
    linux_path,
    load_project,
    parse_txt,
    pdbfixer_python,
    positive_int,
    project_from_config,
    write_json,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("config_or_project", type=Path)
    args = parser.parse_args()
    target = args.config_or_project.resolve()
    if target.is_dir():
        project, cfg = load_project(target)
        copy_num = positive_int(cfg, "copy_num", 1)
        for work_id in range(1, copy_num + 1):
            work = project / f"work_{work_id}"
            for name in (
                "1_processed_done",
                "2_final_input",
                "3_core_file",
                "4_output",
                "5_tackle_output",
                "6_binding_energy",
            ):
                (work / name).mkdir(parents=True, exist_ok=True)
        print(f"Project layout verified: {project}")
        print(f"Copies: {copy_num}; work directories: 1 through 6")
        return
    if not target.is_file():
        raise SystemExit(f"参数文件或项目目录不存在：{target}")
    config = target
    cfg = parse_txt(config)
    project = project_from_config(config)
    raw_path = linux_path(cfg.get("raw_path", ""), config.parent)
    input_name = cfg.get("input_structure", "").strip()
    if not input_name:
        raise SystemExit("input_structure 不能为空。")
    source = linux_path(input_name, raw_path)
    if not source.is_file() or source.suffix.lower() not in {".pdb", ".cif", ".mmcif"}:
        raise SystemExit(f"初始结构不存在或格式不支持：{source}")
    copy_num = positive_int(cfg, "copy_num", 1)
    project.mkdir(parents=True, exist_ok=True)
    start = project / "0_start_files"
    start.mkdir(exist_ok=True)
    stored = start / source.name
    if not stored.exists():
        shutil.copy2(source, stored)
    cfg.update(
        {
            "_workflow": "gromacs_protein_nucleic_v2",
            "_config_path": str(config),
            "_source_structure": str(stored.resolve()),
            "_project": str(project.resolve()),
        }
    )
    write_json(project / "setting_file.json", cfg)
    for work_id in range(1, copy_num + 1):
        work = project / f"work_{work_id}"
        for name in (
            "1_processed_done",
            "2_final_input",
            "3_core_file",
            "4_output",
            "5_tackle_output",
            "6_binding_energy",
        ):
            (work / name).mkdir(parents=True, exist_ok=True)
    print(f"Project initialized: {project}")
    print(f"Input structure: {stored}")
    print(f"Copies: {copy_num}; work directories: 1 through 6")


if __name__ == "__main__":
    main()
