#!/usr/bin/env python3
"""Apply the configured RNA/DNA 5'-terminal chemistry."""

import argparse
from pathlib import Path

from workflow_common import is_done, load_project, mark_done, write_json


NUCLEIC = {
    "A", "C", "G", "U", "I", "DA", "DC", "DG", "DT", "DI",
    "RA", "RC", "RG", "RU", "RI",
}
PHOSPHATE = {"P", "OP1", "OP2", "O1P", "O2P"}


def atom_fields(line):
    return {
        "serial": int(line[6:11]),
        "atom": line[12:16].strip(),
        "resname": line[17:20].strip(),
        "chain": line[21].strip(),
        "resid": line[22:26].strip(),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("project", type=Path)
    args = parser.parse_args()
    project, cfg = load_project(args.project)
    start = project / "0_start_files"
    source = start / "structure_repaired.pdb"
    output = start / "structure_ready.pdb"
    report_path = start / "nucleic_termini_report.json"
    if is_done(project, None, "nucleic_termini", [output, report_path]):
        print("[SKIP] nucleic-acid termini")
        return
    if not source.is_file():
        raise SystemExit("请先运行 repair_structure.py。")
    mode = cfg.get("five_prime_chemistry", "hydroxyl").strip().lower()
    mode = {
        "羟基": "hydroxyl", "5oh": "hydroxyl", "5'-oh": "hydroxyl",
        "保留": "keep", "磷酸": "keep", "phosphate": "keep",
    }.get(mode, mode)
    if mode not in {"hydroxyl", "keep"}:
        raise SystemExit("five_prime_chemistry 只能是 hydroxyl/羟基 或 keep/保留。")
    lines = source.read_text(encoding="utf-8").splitlines(keepends=True)
    first = {}
    for line in lines:
        if line.startswith(("ATOM  ", "HETATM")):
            atom = atom_fields(line)
            if atom["resname"] in NUCLEIC:
                first.setdefault(atom["chain"], (atom["resname"], atom["resid"]))
    if not first:
        raise SystemExit("没有识别到标准 RNA/DNA 残基。")
    removed, written = [], []
    for line in lines:
        if line.startswith(("ATOM  ", "HETATM")):
            atom = atom_fields(line)
            if (
                mode == "hydroxyl"
                and first.get(atom["chain"]) == (atom["resname"], atom["resid"])
                and atom["atom"] in PHOSPHATE
            ):
                removed.append(atom)
                continue
        written.append(line)
    output.write_text("".join(written), encoding="utf-8")
    report = {
        "five_prime_chemistry": mode,
        "first_nucleic_residues": {
            chain: {"resname": value[0], "resid": value[1]}
            for chain, value in first.items()
        },
        "removed_atoms": removed,
    }
    write_json(report_path, report)
    mark_done(project, None, "nucleic_termini", report)
    print(
        f"Nucleic termini: mode={mode}; chains={len(first)}; "
        f"removed terminal phosphate atoms={len(removed)}"
    )


if __name__ == "__main__":
    main()
