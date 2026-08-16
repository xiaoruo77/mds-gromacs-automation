#!/usr/bin/env python3
"""Add unresolved heavy atoms; refuse silent loop/nonstandard-residue modeling."""

import argparse
from pathlib import Path

from openmm.app import PDBFile
from pdbfixer import PDBFixer

from workflow_common import is_done, load_project, mark_done, write_json


def residue_key(residue):
    return f"{residue.chain.id or residue.chain.index}:{residue.name}:{residue.id}"


def inspect(filename):
    fixer = PDBFixer(filename=str(filename))
    fixer.findMissingResidues()
    missing_residues = {
        f"chain_index={key[0]},insert_before={key[1]}": list(value)
        for key, value in fixer.missingResidues.items()
    }
    fixer.findNonstandardResidues()
    nonstandard = [
        {"residue": residue_key(residue), "suggested_replacement": replacement}
        for residue, replacement in fixer.nonstandardResidues
    ]
    fixer.findMissingAtoms()
    missing_atoms = {
        residue_key(residue): [atom.name for atom in atoms]
        for residue, atoms in fixer.missingAtoms.items()
    }
    for residue, names in fixer.missingTerminals.items():
        missing_atoms.setdefault(residue_key(residue), []).extend(names)
    return fixer, missing_residues, nonstandard, missing_atoms


def counts(topology):
    return {
        "chains": len(list(topology.chains())),
        "residues": len(list(topology.residues())),
        "atoms": len(list(topology.atoms())),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("project", type=Path)
    args = parser.parse_args()
    project, cfg = load_project(args.project)
    start = project / "0_start_files"
    output = start / "structure_repaired.pdb"
    report_path = start / "repair_report.json"
    if is_done(project, None, "repair_structure", [output, report_path]):
        print("[SKIP] missing-atom repair")
        return
    fixer, missing_residues, nonstandard, missing_before = inspect(
        cfg["_source_structure"]
    )
    missing_policy = cfg.get("missing_residue_policy", "stop").strip().lower()
    nonstandard_policy = cfg.get("nonstandard_residue_policy", "stop").strip().lower()
    if missing_residues and missing_policy in {"stop", "停止", ""}:
        raise SystemExit(
            "检测到缺失整段残基；脚本拒绝静默补环。请先用 Modeller/CHARMM-GUI "
            f"处理，或明确修改策略。详情：{missing_residues}"
        )
    if missing_residues:
        raise SystemExit("当前版本只支持 missing_residue_policy=stop，避免不可靠的自动补环。")
    if nonstandard and nonstandard_policy in {"stop", "停止", ""}:
        raise SystemExit(
            "检测到非标准残基；脚本拒绝静默替换。请提供参数或先规范化结构。"
            f"详情：{nonstandard}"
        )
    if nonstandard:
        raise SystemExit("当前版本只支持 nonstandard_residue_policy=stop。")
    before = counts(fixer.topology)
    fixer.addMissingAtoms()
    with output.open("w", encoding="utf-8") as handle:
        PDBFile.writeFile(fixer.topology, fixer.positions, handle, keepIds=True)
    checked, after_missing_residues, after_nonstandard, missing_after = inspect(output)
    after = counts(checked.topology)
    report = {
        "input": cfg["_source_structure"],
        "output": str(output),
        "method": "PDBFixer addMissingAtoms; no loop modeling; no hydrogen addition",
        "before": before,
        "after": after,
        "missing_residues_before": missing_residues,
        "nonstandard_residues_before": nonstandard,
        "missing_atoms_before": missing_before,
        "added_atom_count": after["atoms"] - before["atoms"],
        "missing_residues_after": after_missing_residues,
        "nonstandard_residues_after": after_nonstandard,
        "missing_atoms_after": missing_after,
    }
    write_json(report_path, report)
    if after_missing_residues or after_nonstandard or missing_after:
        raise SystemExit("结构修复后二次审计失败，请查看 repair_report.json。")
    mark_done(project, None, "repair_structure", report)
    print(
        f"Repair verified: {before['atoms']} -> {after['atoms']} atoms; "
        "remaining missing heavy atoms = 0"
    )


if __name__ == "__main__":
    main()
