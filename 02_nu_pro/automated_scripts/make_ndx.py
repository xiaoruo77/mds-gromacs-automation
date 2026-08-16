#!/usr/bin/env python3
"""Create Protein_Nucleic and retain the default Water_and_ions group."""

import argparse
import re
from pathlib import Path

from workflow_common import (
    gmx_binary,
    is_done,
    load_project,
    mark_done,
    run_live,
    work_dirs,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("project", type=Path)
    parser.add_argument("work_id", type=int)
    args = parser.parse_args()
    project, cfg = load_project(args.project)
    core = work_dirs(project, args.work_id)["core"]
    output = core / "index.ndx"
    if is_done(project, args.work_id, "make_ndx", [output]):
        print("[SKIP] index groups")
        return
    gmx = gmx_binary(cfg)
    probe = run_live(
        [gmx, "make_ndx", "-f", "ions.gro", "-o", "index_probe.ndx"],
        core, core / "make_ndx_probe.log", input_text="q\n",
    )
    groups = {
        name: int(index)
        for index, name in re.findall(r"^\s*(\d+)\s+(\S+)\s+:\s+\d+\s+atoms", probe, re.M)
    }
    wanted = ["Protein"]
    if "RNA" in groups:
        wanted.append("RNA")
    if "DNA" in groups:
        wanted.append("DNA")
    if len(wanted) == 1:
        raise SystemExit("索引中没有 RNA 或 DNA 组。")
    if "Water_and_ions" not in groups:
        raise SystemExit("索引中没有 Water_and_ions 组。")
    expression = " | ".join(str(groups[name]) for name in wanted)
    new_index = max(groups.values()) + 1
    name = cfg.get("solute_group_name", "Protein_Nucleic").strip() or "Protein_Nucleic"
    run_live(
        [gmx, "make_ndx", "-f", "ions.gro", "-o", "index.ndx"],
        core, core / "make_ndx.log",
        input_text=f"{expression}\nname {new_index} {name}\nq\n",
    )
    text = output.read_text(encoding="utf-8", errors="ignore")
    if f"[ {name} ]" not in text:
        raise SystemExit(f"没有成功创建索引组 {name}。")
    (core / "index_probe.ndx").unlink(missing_ok=True)
    mark_done(project, args.work_id, "make_ndx", {"solute_group": name, "components": wanted})
    print(f"Index ready: {' + '.join(wanted)} -> {name}")


if __name__ == "__main__":
    main()
