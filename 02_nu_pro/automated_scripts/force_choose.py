#!/usr/bin/env python3
"""Select, validate and deploy a protein+nucleic GROMACS force field."""

import argparse
import shutil
from pathlib import Path

from workflow_common import (
    DEFAULT_FF_REPO,
    is_done,
    linux_path,
    load_project,
    mark_done,
    positive_int,
    work_dirs,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("project", type=Path)
    parser.add_argument("work_id", type=int)
    args = parser.parse_args()
    project, cfg = load_project(args.project)
    dirs = work_dirs(project, args.work_id)
    ready = project / "0_start_files" / "structure_ready.pdb"
    if not ready.is_file():
        raise SystemExit("请先运行 standardize_nucleic_termini.py。")
    repo = (
        linux_path(cfg["ff_path"])
        if cfg.get("ff_path", "").strip()
        else DEFAULT_FF_REPO
    )
    choices = sorted(path for path in repo.glob("*.ff") if path.is_dir())
    name = cfg.get("ff_name", "").strip()
    if name:
        name = name[:-3] if name.endswith(".ff") else name
        source = repo / f"{name}.ff"
    else:
        index = positive_int(cfg, "ff_idx", 1)
        if index > len(choices):
            raise SystemExit(f"ff_idx={index} 超出力场仓库范围 1..{len(choices)}")
        source = choices[index - 1]
        name = source.name[:-3]
    if not source.is_dir():
        raise SystemExit(f"找不到力场：{source}")
    residue_names = {
        line[17:20].strip()
        for line in ready.read_text(encoding="utf-8", errors="ignore").splitlines()
        if line.startswith(("ATOM  ", "HETATM"))
    }
    has_rna = bool(residue_names & {"A", "C", "G", "U", "RA", "RC", "RG", "RU"})
    has_dna = bool(residue_names & {"DA", "DC", "DG", "DT"})
    if has_rna and not (source / "rna.rtp").is_file():
        raise SystemExit(f"{source.name} 没有 rna.rtp，不能用于本 RNA 体系。")
    if has_dna and not (source / "dna.rtp").is_file():
        raise SystemExit(f"{source.name} 没有 dna.rtp，不能用于本 DNA 体系。")
    destination = dirs["core"] / source.name
    if is_done(project, args.work_id, "force_choose", [destination]):
        print(f"[SKIP] force field deployment: {source.name}")
        return
    if destination.exists():
        shutil.rmtree(destination)
    shutil.copytree(source, destination)
    details = {
        "force_field": name,
        "source": str(source),
        "has_rna": has_rna,
        "has_dna": has_dna,
    }
    mark_done(project, args.work_id, "force_choose", details)
    print(f"Force field deployed: {source.name}; RNA={has_rna}; DNA={has_dna}")


if __name__ == "__main__":
    main()
