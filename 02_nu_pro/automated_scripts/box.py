#!/usr/bin/env python3
"""Create and center the configured periodic box."""

import argparse
from pathlib import Path

from workflow_common import (
    gmx_binary,
    is_done,
    load_project,
    marker,
    mark_done,
    positive_float,
    run_live,
    split_extra,
    work_dirs,
)


ALIASES = {
    "最小": "dodecahedron", "自动": "dodecahedron", "auto": "dodecahedron",
    "十二面体": "dodecahedron", "立方体": "cubic",
    "八面体": "octahedron", "长方体": "triclinic",
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("project", type=Path)
    parser.add_argument("work_id", type=int)
    args = parser.parse_args()
    project, cfg = load_project(args.project)
    core = work_dirs(project, args.work_id)["core"]
    output = core / "boxed.gro"
    if is_done(project, args.work_id, "box", [output]) or (
        marker(project, args.work_id, "box").is_file()
        and marker(project, args.work_id, "solvate").is_file()
    ):
        print("[SKIP] periodic box")
        return
    shape = ALIASES.get(cfg.get("box_shape", "最小").strip().lower(), cfg.get("box_shape", "最小").strip().lower())
    if shape not in {"dodecahedron", "cubic", "octahedron", "triclinic"}:
        raise SystemExit(f"不支持的 box_shape：{shape}")
    distance = positive_float(cfg, "box_distance_nm", 1.2)
    command = [
        gmx_binary(cfg), "editconf", "-f", "processed.gro", "-o", "boxed.gro",
        "-d", str(distance), "-bt", shape,
    ]
    if cfg.get("center_system", "T").strip().lower() not in {"f", "false", "否", "关闭"}:
        command.append("-c")
    command += split_extra(cfg, "editconf_extra_args")
    run_live(command, core, core / "editconf.log")
    mark_done(project, args.work_id, "box", {"shape": shape, "distance_nm": distance})
    print(f"Box ready: {shape}, distance={distance:g} nm")


if __name__ == "__main__":
    main()
