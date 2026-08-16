import json
import math
import os
import subprocess
import sys


def load_settings():
    config_file = "setting_file.json"
    if not os.path.exists(config_file):
        print(f"ERROR: {config_file} not found. Run soft_find in the system root first.")
        sys.exit(1)
    with open(config_file, "r", encoding="utf-8") as f:
        return json.load(f)


def ligand_tackle_exact(template_gro, docked_pdb, output_gro):
    """Use docked heavy-atom coordinates while keeping generated hydrogens attached."""
    coords = {}
    with open(docked_pdb, "r") as f:
        for line in f:
            if line.startswith(("ATOM", "HETATM")):
                res_id = int(line[22:26])
                name = line[12:16].strip()
                coords[(res_id, name)] = [
                    float(line[30:38]) / 10,
                    float(line[38:46]) / 10,
                    float(line[46:54]) / 10,
                ]

    with open(template_gro, "r") as f_in, open(output_gro, "w") as f_out:
        lines = f_in.readlines()
        f_out.write(lines[0])
        f_out.write(lines[1])
        cur_pos = "   0.000   0.000   0.000"
        for line in lines[2:-1]:
            rid = int(line[:5])
            name = line[10:15].strip()
            if (rid, name) in coords:
                x, y, z = coords[(rid, name)]
                cur_pos = f"{x:>8.3f}{y:>8.3f}{z:>8.3f}"
            f_out.write(f"{line[:20]}{cur_pos}{line[44:]}")
        f_out.write(lines[-1])


def parmed_import_works(python_bin):
    try:
        result = subprocess.run(
            [python_bin, "-c", "import parmed"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=10,
        )
        return result.returncode == 0
    except Exception:
        return False


def find_parmed_python(settings):
    candidates = []
    env_candidate = os.environ.get("PARMED_PYTHON") or os.environ.get("AMBERTOOLS_PYTHON")
    if env_candidate:
        candidates.append(env_candidate)

    for key in ("parmed_python", "ambertools_python"):
        value = settings.get(key) or settings.get("ambertools", {}).get(key)
        if value:
            candidates.append(value)

    candidates.extend([
        os.path.expanduser("~/02_download_apps/05_program_apps/01_miniconda/envs/combio/bin/python"),
        sys.executable,
    ])

    seen = set()
    for candidate in candidates:
        if not candidate or candidate in seen:
            continue
        seen.add(candidate)
        if os.path.exists(candidate) and parmed_import_works(candidate):
            return candidate

    print("ERROR: Could not find a Python executable that can import parmed.")
    print("Hint: set PARMED_PYTHON to the Python executable in your AmberTools/ParmEd environment.")
    sys.exit(1)


def run_parmed_convert(python_bin, parm7, rst7, out_top, out_gro):
    code = """
import parmed as pmd
import sys
parm7, rst7, out_top, out_gro = sys.argv[1:5]
struct = pmd.load_file(parm7, rst7)
struct.save(out_top, format='gromacs', overwrite=True)
struct.save(out_gro, format='gro', overwrite=True)
print(f'ParmEd converted {len(struct.atoms)} atoms and {len(struct.residues)} residues')
"""
    subprocess.run([python_bin, "-c", code, parm7, rst7, out_top, out_gro], check=True)


def section_name(line):
    stripped = line.strip()
    if stripped.startswith("[") and stripped.endswith("]"):
        return stripped.strip("[]").strip().lower()
    return None


def parse_atomtypes(lines):
    atomtypes = {}
    current = None
    for line in lines:
        current = section_name(line) or current
        if current != "atomtypes":
            continue
        stripped = line.strip()
        if not stripped or stripped.startswith(";") or stripped.startswith("["):
            continue
        parts = stripped.split()
        if len(parts) >= 7:
            atomtypes[parts[0]] = (float(parts[-2]), float(parts[-1]))
    return atomtypes


def parse_atoms(lines):
    atoms = {}
    current = None
    for line in lines:
        current = section_name(line) or current
        if current != "atoms":
            continue
        stripped = line.strip()
        if not stripped or stripped.startswith(";") or stripped.startswith("["):
            continue
        parts = stripped.split()
        if len(parts) >= 7:
            atoms[int(parts[0])] = {"type": parts[1], "charge": float(parts[6])}
    return atoms


def make_pairs_nb_line(ai, aj, atoms, atomtypes):
    atom_i = atoms[ai]
    atom_j = atoms[aj]
    sigma_i, eps_i = atomtypes[atom_i["type"]]
    sigma_j, eps_j = atomtypes[atom_j["type"]]
    sigma = 0.5 * (sigma_i + sigma_j)
    epsilon = math.sqrt(eps_i * eps_j)
    return (
        f"{ai:10d} {aj:10d}      1 "
        f"{atom_i['charge']:10.6f} {atom_j['charge']:10.6f} "
        f"{sigma:14.6e} {epsilon:14.6e}\n"
    )


def convert_pairs_to_pairs_nb(lines):
    atomtypes = parse_atomtypes(lines)
    atoms = parse_atoms(lines)
    converted = []
    in_pairs = False
    for line in lines:
        sec = section_name(line)
        if sec == "pairs":
            in_pairs = True
            converted.append("[ pairs_nb ]\n")
            converted.append(";       ai         aj  funct         qi         qj           sigma         epsilon\n")
            continue
        if in_pairs:
            if sec:
                in_pairs = False
                converted.append(line)
                continue
            stripped = line.strip()
            if not stripped or stripped.startswith(";"):
                continue
            parts = stripped.split()
            if len(parts) >= 2:
                converted.append(make_pairs_nb_line(int(parts[0]), int(parts[1]), atoms, atomtypes))
            continue
        converted.append(line)
    return converted


def rename_moleculetype(lines, new_name="unminimized-gas"):
    renamed = []
    current = None
    waiting_for_name = False
    for line in lines:
        sec = section_name(line)
        if sec:
            current = sec
            waiting_for_name = sec == "moleculetype"
            renamed.append(line)
            continue
        if current == "moleculetype" and waiting_for_name:
            stripped = line.strip()
            if stripped and not stripped.startswith(";"):
                parts = stripped.split()
                nrexcl = parts[1] if len(parts) > 1 else "3"
                renamed.append(f" {new_name:<16} {nrexcl}\n")
                waiting_for_name = False
                continue
        renamed.append(line)
    return renamed


def write_atomtypes_itp(top_lines, output_path):
    # Legacy filename kept so change_topol_a14se.py can include it without changes.
    comment_tags = {"H1", "H2", "S", "O2"}
    capture = False
    with open(output_path, "w") as out:
        for line in top_lines:
            sec = section_name(line)
            if sec == "atomtypes":
                capture = True
            elif sec == "moleculetype":
                break
            if capture:
                parts = line.strip().split()
                if parts and parts[0] in comment_tags:
                    out.write(f";{line}")
                else:
                    out.write(line)


def write_ligand_itp(top_lines, output_path):
    capture = False
    with open(output_path, "w") as out:
        for line in top_lines:
            sec = section_name(line)
            if sec == "moleculetype":
                capture = True
            elif sec == "system":
                break
            if capture:
                out.write(line)


def run_ligand_topol_ambertool():
    settings = load_settings()
    gmx_bin = settings["gmx"]["path"]
    parmed_python = find_parmed_python(settings)

    ln = os.path.basename(os.getcwd())
    proc_dir = os.path.join("work_1", "1_processed_done")
    p_file = os.path.join("..", f"structure_{ln}", "unminimized-gas.parm7")
    x_file = os.path.join("..", f"structure_{ln}", "unminimized-gas.rst7")
    docked_pdb = os.path.join(proc_dir, "raw_ligand.pdb")

    out_dir = os.path.join(proc_dir, "unminimized-gas.parmed2gmx")
    os.makedirs(out_dir, exist_ok=True)
    raw_top = os.path.join(out_dir, "unminimized-gas_GMX.raw.top")
    fixed_top = os.path.join(out_dir, "unminimized-gas_GMX.top")
    template_gro = os.path.join(out_dir, "unminimized-gas_GMX.gro")

    print(f"\n[AmberTools/ParmEd] Starting ligand topology generation for system: {ln}")
    print(f"ParmEd Python: {parmed_python}")
    print("NOTE: ACPYPE remains recommended for production GLYCAM conversion; this is a ParmEd fallback branch.")

    parm7_abs = os.path.abspath(os.path.join(proc_dir, p_file))
    rst7_abs = os.path.abspath(os.path.join(proc_dir, x_file))
    run_parmed_convert(parmed_python, parm7_abs, rst7_abs, raw_top, template_gro)

    with open(raw_top, "r") as f:
        top_lines = f.readlines()
    top_lines = rename_moleculetype(top_lines, "unminimized-gas")
    top_lines = convert_pairs_to_pairs_nb(top_lines)
    with open(fixed_top, "w") as f:
        f.writelines(top_lines)

    atomtypes_itp = os.path.join(proc_dir, "spce_atomtypes.itp")
    ligand_itp = os.path.join(proc_dir, "ligand.itp")
    write_atomtypes_itp(top_lines, atomtypes_itp)
    write_ligand_itp(top_lines, ligand_itp)

    ligand_gro = os.path.join(proc_dir, "ligand.gro")
    ligand_tackle_exact(template_gro, docked_pdb, ligand_gro)

    print("Adding position restraints into ligand.itp...")
    temp_posre = os.path.join(proc_dir, "temp_posre.itp")
    subprocess.run(
        [gmx_bin, "genrestr", "-f", "ligand.gro", "-o", "temp_posre.itp", "-fc", "1000", "1000", "1000"],
        cwd=proc_dir,
        check=True,
        input="0\n",
        text=True,
    )

    with open(temp_posre, "r") as f_posre, open(ligand_itp, "a") as f_lig:
        posre_content = f_posre.read()
        f_lig.write("\n; Ligand position restraints: enabled only when POSRES_LIG is defined\n")
        f_lig.write("#ifdef POSRES_LIG\n")
        f_lig.write(posre_content)
        if not posre_content.endswith("\n"):
            f_lig.write("\n")
        f_lig.write("#endif\n")
    os.remove(temp_posre)

    print("\nAmberTools/ParmEd ligand topology generation finished: ligand.gro / ligand.itp / spce_atomtypes.itp")
    print("Converted ParmEd [ pairs ] to explicit [ pairs_nb ] to avoid using protein force-field default 1-4 scaling.")


if __name__ == "__main__":
    run_ligand_topol_ambertool()
