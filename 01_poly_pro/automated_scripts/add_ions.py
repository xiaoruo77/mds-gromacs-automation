import os
import sys
import json
import subprocess
import re
from datetime import datetime


def load_settings():
    """读取环境配置"""
    config_file = "setting_file.json"
    if not os.path.exists(config_file):
        print(f"❌ 找不到 {config_file}。请先运行 soft_find。")
        sys.exit(1)
    with open(config_file, "r", encoding="utf-8") as f:
        return json.load(f)


def get_ligand_charge(itp_path):
    """解析 ligand.itp 计算配体总电荷"""
    total_q = 0.0
    if not os.path.exists(itp_path): return 0.0
    with open(itp_path, 'r') as f:
        lines = f.readlines()
        in_atoms = False
        for line in lines:
            if "[ atoms ]" in line:
                in_atoms = True
                continue
            if in_atoms and line.strip().startswith("["): break
            if in_atoms and line.strip() and not line.strip().startswith(";"):
                parts = line.split()
                if len(parts) >= 7:
                    total_q += float(parts[6])
    return round(total_q, 3)
def cleanup_topology_molecules(top_path):
    """
    清理 topol.top 中的 molecules 部分。
    """
    with open(top_path, 'r') as f:
        lines = f.readlines()

    new_lines = []
    mol_section = []
    in_mol = False

    for line in lines:
        if "[ molecules ]" in line:
            in_mol = True
            new_lines.append(line)
            continue
        if not in_mol:
            new_lines.append(line)
        else:
            if line.strip() and not line.startswith(";"):
                mol_section.append(line)

    unique_mols = []
    seen = {}
    for line in mol_section:
        parts = line.split()
        if len(parts) >= 2:
            name, count = parts[0], parts[1]
            seen[name] = count
            if name not in unique_mols:
                unique_mols.append(name)

    for name in unique_mols:
        new_lines.append(f"{name:<18} {seen[name]}\n")

    with open(top_path, 'w') as f:
        f.writelines(new_lines)


def run_add_ions():
    settings = load_settings()
    gmx_bin = settings["gmx"]["path"]
    proc_dir = os.path.join("work_1", "1_processed_done")
    top_file = os.path.join(proc_dir, "topol.top")
    ligand_itp = os.path.join(proc_dir, "ligand.itp")
    log_file = os.path.join(proc_dir, "add_ions.log")

    print(f"🚀 开始为体系添加离子 (逻辑修正版)...")
    log_content = [f"=== MDS 自动化记录: 离子添加 ===\n", f"时间: {datetime.now()}\n\n"]

    # 1. 预编译获取电荷
    # 【核心修正】：增加了 "-r", "solv.gro" 参数，解决新版 GROMACS 位置限制报错问题
    cmd_grompp = [gmx_bin, "grompp",
                  "-f", os.path.join("..", "3_core_file", "em.mdp"),
                  "-c", "solv.gro",
                  "-r", "solv.gro",  # 显式指定参考坐标，用于位置限制
                  "-p", "topol.top",
                  "-o", "ions.tpr",
                  "-maxwarn", "5"]

    try:
        res_gp = subprocess.run(cmd_grompp, cwd=proc_dir, capture_output=True, text=True, check=True)
        log_content.append("--- [1] grompp 输出 ---\n" + res_gp.stderr)

        sys_q_match = re.search(r"System has non-zero total charge:\s+([-+]?\d+\.\d+)", res_gp.stderr)
        sys_q = float(sys_q_match.group(1)) if sys_q_match else 0.0
        lig_q = get_ligand_charge(ligand_itp)
        print(f"📊 电荷分析：系统总电荷({sys_q}) | 配体({lig_q}) | 受体({round(sys_q - lig_q, 3)})")

    except subprocess.CalledProcessError as e:
        print("\n❌ grompp 预编译失败！GROMACS 原始报错如下：")
        print("=" * 60)
        print(e.stderr)
        print("=" * 60)
        return

    # 2. 探测 SOL 索引
    cmd_probe = [gmx_bin, "genion", "-s", "ions.tpr", "-p", "topol.top", "-neutral"]
    res_probe = subprocess.run(cmd_probe, cwd=proc_dir, input="\n", capture_output=True, text=True)
    sol_group_match = re.search(r"(\d+)\s+\(.*?SOL\)", res_probe.stderr) or re.search(r"\s+(\d+)\s+SOL",
                                                                                      res_probe.stderr)
    if not sol_group_match:
        print("❌ 无法识别 SOL 组索引。")
        return
    sol_idx = sol_group_match.group(1)
    print(f"🔍 智能识别：SOL 组索引为 [{sol_idx}]")

    # 3. 正式运行 genion
    cmd_genion = [gmx_bin, "genion", "-s", "ions.tpr", "-o", "solv_ions.gro",
                  "-p", "topol.top", "-pname", "NA", "-nname", "CL", "-neutral", "-conc", "0.15"]
    try:
        print(f"🧪 正在加入离子中和体系...")
        res_gn = subprocess.run(cmd_genion, cwd=proc_dir, input=f"{sol_idx}\n", capture_output=True, text=True,
                                check=True)
        log_content.append("\n--- [2] genion 运行回显 ---\n" + res_gn.stderr)

        # 4. 清理拓扑结构
        cleanup_topology_molecules(top_file)
        print(f"✅ 完成！加入离子后拓扑已自动校准。")

    except Exception as e:
        print(f"❌ 运行失败: {e}")

    with open(log_file, "w", encoding="utf-8") as f:
        f.writelines(log_content)


if __name__ == "__main__":
    run_add_ions()