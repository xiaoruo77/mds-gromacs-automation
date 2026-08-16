import os
import subprocess
import sys
from pathlib import Path


def find_tleap():
    candidates = []
    env_value = os.environ.get("TLEAP_BIN")
    if env_value:
        candidates.append(env_value)
    candidates.extend([
        os.path.expanduser("~/02_download_apps/05_program_apps/01_miniconda/envs/combio/bin/tleap"),
        os.path.expanduser("~/02_download_apps/03_Biocomputer_apps/02_amber/ambertools26/bin/tleap"),
    ])
    path_tleap = shutil_which("tleap")
    if path_tleap:
        candidates.append(path_tleap)
    for item in candidates:
        if item and os.path.exists(item):
            return item
    return None


def shutil_which(name):
    for folder in os.environ.get("PATH", "").split(os.pathsep):
        candidate = os.path.join(folder, name)
        if os.path.exists(candidate) and os.access(candidate, os.X_OK):
            return candidate
    return None


def run_tleap_then_parmed():
    system_name = os.path.basename(os.getcwd())
    structure_dir = Path("work_1") / f"structure_{system_name}"
    leapin = structure_dir / "unminimized-gas.leapin"
    parm7 = structure_dir / "unminimized-gas.parm7"
    rst7 = structure_dir / "unminimized-gas.rst7"

    if not structure_dir.exists():
        print(f"ERROR: structure directory not found: {structure_dir}")
        sys.exit(1)
    if not leapin.exists():
        print(f"ERROR: tleap input not found: {leapin}")
        print("Hint: GLYCAM-Web packages usually provide unminimized-gas.leapin.")
        sys.exit(1)

    tleap = find_tleap()
    if not tleap:
        print("ERROR: tleap executable not found. Set TLEAP_BIN or activate combio/AmberTools.")
        sys.exit(1)

    print(f"[tleap] Regenerating AMBER parm7/rst7 in {structure_dir}")
    print(f"tleap: {tleap}")
    subprocess.run([tleap, "-f", leapin.name], cwd=structure_dir, check=True)

    if not parm7.exists() or not rst7.exists():
        print("ERROR: tleap finished but unminimized-gas.parm7/rst7 were not produced.")
        sys.exit(1)

    print("[tleap] AMBER files are ready; converting to GROMACS with ligand_topol_ambertool.py")
    from ligand_topol_ambertool import run_ligand_topol_ambertool
    run_ligand_topol_ambertool()


if __name__ == "__main__":
    run_tleap_then_parmed()
