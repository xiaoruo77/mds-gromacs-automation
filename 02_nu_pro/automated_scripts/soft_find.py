#!/usr/bin/env python3
"""Record GROMACS, PDBFixer, CPU and GPU runtime information."""

import argparse
import platform
import subprocess
from pathlib import Path

from workflow_common import (
    gmx_binary,
    load_project,
    pdbfixer_python,
    positive_int,
    write_json,
)


def first_line(command):
    try:
        result = subprocess.run(command, text=True, capture_output=True, check=False)
        return next((line.strip() for line in result.stdout.splitlines() if line.strip()), "")
    except OSError:
        return ""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("project", type=Path)
    args = parser.parse_args()
    project, cfg = load_project(args.project)
    gmx = gmx_binary(cfg)
    version = subprocess.run(
        [str(gmx), "--version"], text=True, capture_output=True, check=True
    ).stdout
    gpu = first_line(
        ["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"]
    ) or "not detected"
    data = {
        "gmx": str(gmx),
        "gmx_version": next(
            (line.split(":", 1)[1].strip() for line in version.splitlines() if line.startswith("GROMACS version:")),
            "unknown",
        ),
        "pdbfixer_python": str(pdbfixer_python(cfg)),
        "cpu": platform.processor() or first_line(["lscpu"]),
        "gpu": gpu,
        "mpi_processes": positive_int(cfg, "hw_mpi", 1),
        "openmp_threads": positive_int(cfg, "hw_threads", 8),
        "gpu_mode": cfg.get("gpu_mode", "auto") or "auto",
    }
    write_json(project / "hardsoft.json", data)
    print(f"Hardware/software settings: {project / 'hardsoft.json'}")
    print(f"GROMACS {data['gmx_version']}; GPU: {gpu}")


if __name__ == "__main__":
    main()
