import os
import sys
import json
import subprocess

def load_settings():
    """从根目录读取环境配置"""
    config_file = "setting_file.json"
    if not os.path.exists(config_file):
        print(f"❌ 找不到 {config_file}。请先在根目录下运行 soft_find。")
        sys.exit(1)
    with open(config_file, "r", encoding="utf-8") as f:
        return json.load(f)

def ligand_tackle_exact(template_gro, docked_pdb, output_gro):
    """
    坐标修正逻辑：确保氢原子跟随重原子移动
    解决对接坐标与拓扑原子顺序匹配及重叠问题
    """
    coords = {}
    # 1. 提取对接重原子坐标 (Angstrom -> nm)
    with open(docked_pdb, 'r') as f:
        for l in f:
            if l.startswith(("ATOM", "HETATM")):
                res_id, name = int(l[22:26]), l[12:16].strip()
                coords[(res_id, name)] = [float(l[30:38]) / 10, float(l[38:46]) / 10, float(l[46:54]) / 10]

    # 2. 注入坐标并处理氢原子跟随
    with open(template_gro, 'r') as f_in, open(output_gro, 'w') as f_out:
        ls = f_in.readlines()
        f_out.write(ls[0])  # 标题
        f_out.write(ls[1])  # 原子数
        cur_pos = "   0.000   0.000   0.000"
        for l in ls[2:-1]:
            rid, name = int(l[:5]), l[10:15].strip()
            if (rid, name) in coords:
                x, y, z = coords[(rid, name)]
                cur_pos = f"{x:>8.3f}{y:>8.3f}{z:>8.3f}"
            f_out.write(f"{l[:20]}{cur_pos}{l[44:]}")
        f_out.write(ls[-1])  # 盒子参数

def run_ligand_topol():
    # 1. 环境准备
    settings = load_settings()
    acpype_bin = settings["acpype"]["path"]
    gmx_bin = settings["gmx"]["path"]
    ln = os.path.basename(os.getcwd())
    proc_dir = os.path.join("work_1", "1_processed_done")

    # 路径定义
    p_file = os.path.join("..", f"structure_{ln}", "unminimized-gas.parm7")
    x_file = os.path.join("..", f"structure_{ln}", "unminimized-gas.rst7")
    docked_pdb = os.path.join(proc_dir, "raw_ligand.pdb")

    print(f"\n🚀 开始执行配体自动化处理 (体系: {ln})...")

    # 2. 执行 acpype 生成基础拓扑
    subprocess.run([acpype_bin, "-p", p_file, "-x", x_file], cwd=proc_dir, check=True)

    # 3. 提取 atomtypes (spce_atomtypes.itp)
    acpype_out_dir = os.path.join(proc_dir, "unminimized-gas.amb2gmx")
    top_file = os.path.join(acpype_out_dir, "unminimized-gas_GMX.top")
    atomtypes_itp = os.path.join(proc_dir, "spce_atomtypes.itp")
    comment_tags = ["H1", "H2", "S", "O2"]

    with open(top_file, 'r') as f, open(atomtypes_itp, 'w') as out:
        capture = False
        for line in f:
            if "[ atomtypes ]" in line: capture = True
            if "[ moleculetype ]" in line: break
            if capture:
                parts = line.strip().split()
                if parts and parts[0] in comment_tags:
                    out.write(f";{line}")
                else:
                    out.write(line)

    # 4. 提取 ligand.itp 基础参数
    ligand_itp = os.path.join(proc_dir, "ligand.itp")
    with open(top_file, 'r') as f, open(ligand_itp, 'w') as out:
        capture = False
        for line in f:
            if "[ moleculetype ]" in line: capture = True
            if "[ system ]" in line: break
            if capture: out.write(line)

    # 5. 修正坐标生成最终的 ligand.gro
    template_gro = os.path.join(acpype_out_dir, "unminimized-gas_GMX.gro")
    output_gro = os.path.join(proc_dir, "ligand.gro")
    ligand_tackle_exact(template_gro, docked_pdb, output_gro)

    # 6. Generate ligand position restraints controlled by POSRES_LIG.
    #    NVT/NPT can enable them; production MD keeps them off by default.
    print("Adding ligand position restraints guarded by POSRES_LIG...")
    temp_posre = os.path.join(proc_dir, "temp_posre.itp")

    cmd_posre = [gmx_bin, "genrestr", "-f", "ligand.gro", "-o", "temp_posre.itp", "-fc", "1000", "1000", "1000"]
    subprocess.run(cmd_posre, cwd=proc_dir, check=True, input="0\n", text=True)

    with open(os.path.join(proc_dir, "temp_posre.itp"), "r") as f_posre:
        posre_content = f_posre.read()

    with open(ligand_itp, "a") as f_lig:
        f_lig.write("\n; Ligand position restraints: enabled only when POSRES_LIG is defined\n")
        f_lig.write("#ifdef POSRES_LIG\n")
        f_lig.write(posre_content)
        if not posre_content.endswith("\n"):
            f_lig.write("\n")
        f_lig.write("#endif\n")

    if os.path.exists(os.path.join(proc_dir, "temp_posre.itp")):
        os.remove(os.path.join(proc_dir, "temp_posre.itp"))

    print("\nLigand processing finished. Position restraints are off unless POSRES_LIG is defined.")

if __name__ == "__main__":
    run_ligand_topol()
