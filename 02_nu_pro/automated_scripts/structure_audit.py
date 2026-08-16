#!/usr/bin/env python3
"""Audit missing residues, missing heavy atoms and nonstandard residues."""

import argparse
from pathlib import Path

from pdbfixer import PDBFixer

from workflow_common import is_done, load_project, mark_done, write_json


def residue_key(residue):
    return f"{residue.chain.id or residue.chain.index}:{residue.name}:{residue.id}"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("project", type=Path)
    args = parser.parse_args()
    project, cfg = load_project(args.project)
    report_path = project / "0_start_files" / "structure_audit.json"
    if is_done(project, None, "structure_audit", [report_path]):
        print("[SKIP] structure audit")
        return
    fixer = PDBFixer(filename=cfg["_source_structure"])
    fixer.findMissingResidues()
    fixer.findNonstandardResidues()
    fixer.findMissingAtoms()
    missing_atoms = {
        residue_key(residue): [atom.name for atom in atoms]
        for residue, atoms in fixer.missingAtoms.items()
    }
    for residue, names in fixer.missingTerminals.items():
        missing_atoms.setdefault(residue_key(residue), []).extend(names)
    report = {
        "chains": len(list(fixer.topology.chains())),
        "residues": len(list(fixer.topology.residues())),
        "atoms": len(list(fixer.topology.atoms())),
        "missing_residues": {
            f"chain_index={key[0]},insert_before={key[1]}": list(value)
            for key, value in fixer.missingResidues.items()
        },
        "nonstandard_residues": [
            {
                "residue": residue_key(residue),
                "suggested_replacement": replacement,
            }
            for residue, replacement in fixer.nonstandardResidues
        ],
        "missing_atoms": missing_atoms,
        "missing_atom_count": sum(len(value) for value in missing_atoms.values()),
    }
    write_json(report_path, report)
    mark_done(project, None, "structure_audit", report)
    print(
        f"Structure audit: {report['chains']} chains, {report['residues']} residues, "
        f"{report['missing_atom_count']} unresolved/terminal heavy atoms"
    )
    if report["missing_residues"]:
        print("WARNING: whole missing residues detected; repair_structure will stop.")
    if report["nonstandard_residues"]:
        print("WARNING: nonstandard residues detected; repair_structure will stop.")


if __name__ == "__main__":
    main()
