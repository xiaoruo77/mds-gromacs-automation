import os
import sys
import subprocess
from datetime import datetime


def format_path(p):
    """Windows 路径转 WSL 绝对路径"""
    if not p or p.strip() == "": return ""
    p = p.replace('\\', '/').strip(' "\'')
    if len(p) > 1 and p[1] == ':':
        drive = p[0].lower()
        p = f"/mnt/{drive}{p[2:]}"
    return os.path.abspath(p)


def get_gro_atom_count(gro_path):
    """读取 gro 文件获取总原子数 (位于第二行)"""
    if not os.path.exists(gro_path): return None
    try:
        with open(gro_path, 'r') as f:
            lines = f.readlines()
            if len(lines) >= 2:
                return int(lines[1].strip())
    except:
        pass
    return None


def parse_ndx_groups(ndx_path):
    """解析 ndx 文件，返回组名、序号及其包含的原子数"""
    groups = []
    if not os.path.exists(ndx_path): return groups
    try:
        with open(ndx_path, 'r') as f:
            current_group = None
            atom_indices = []
            group_id = 0
            for line in f:
                line = line.strip()
                if line.startswith('['):
                    if current_group:
                        groups.append({'name': current_group, 'id': str(group_id), 'atom_count': len(atom_indices)})
                        group_id += 1
                    current_group = line.replace('[', '').replace(']', '').strip()
                    atom_indices = []
                elif line:
                    atom_indices.extend(line.split())
            if current_group:
                groups.append({'name': current_group, 'id': str(group_id), 'atom_count': len(atom_indices)})
    except:
        pass
    return groups


def write_log(log_path, content):
    """记录运行日志"""
    with open(log_path, "a", encoding="utf-8") as f:
        timestamp = datetime.now().strftime("[%Y-%m-%d %H:%M:%S]")
        f.write(f"{timestamp}\n{content}\n" + "=" * 50 + "\n")


def run_gmx(tackle_dir, cmd, args, input_str, step_name):
    """执行 GMX 命令并记录日志"""
    log_file = os.path.join(tackle_dir, "data.log")
    full_cmd_str = f"gmx {cmd} {' '.join(args)} << EOF\n{input_str}EOF"
    try:
        result = subprocess.run(["gmx", cmd] + args, cwd=tackle_dir, input=input_str,
                                text=True, check=True, capture_output=True)
        write_log(log_file, f"STEP: {step_name}\nCMD: {full_cmd_str}\nOUT: {result.stdout}\nERR: {result.stderr}")
        return True
    except subprocess.CalledProcessError as e:
        write_log(log_file, f"❌ ERROR: {step_name}\nCMD: {full_cmd_str}\nERR: {e.stderr}")
        print(f"❌ {step_name} 报错，详情见 data.log")
        return False


def main():
    print("=============================================================")
    print("🌟 Minai 自动化数据提取流 (Usual Data V1.1 副本指定版) 🌟")
    print("=============================================================")

    # 1. 复杂的参数解析（提取 -w 参数及其对应的数字后缀）
    args = sys.argv[1:]
    target_work = None
    path_candidates = []

    if "-w" in args:
        w_idx = args.index("-w")
        try:
            target_work = args[w_idx + 1].strip()
        except IndexError:
            print("❌ 错误：-w 参数后缺少具体的副本编号（例如 -w 4）！")
            return
        path_candidates = [args[i] for i in range(len(args)) if i != w_idx and i != (w_idx + 1)]
    else:
        path_candidates = args

    # 2. 确定目标根路径
    path_arg = path_candidates[0] if path_candidates else "."
    target_root = format_path(path_arg)
    if not os.path.exists(target_root): print("❌ 路径无效"); return

    os.chdir(target_root)
    print(f"📍 目标空间: {os.getcwd()}")

    # 3. 筛选 work 目录决策
    if target_work:
        wd_folder = f"work_{target_work}" if not target_work.startswith("work_") else target_work
        if os.path.exists(wd_folder) and os.path.isdir(wd_folder):
            work_dirs = [wd_folder]
            print(f"🎯 副本路由成功：已指定仅对单副本 {wd_folder} 执行数据提取")
        else:
            print(f"❌ 错误：当前目录下未发现指定的副本文件夹 [{wd_folder}]！")
            return
    else:
        work_dirs = sorted([d for d in os.listdir('.') if d.startswith("work_") and os.path.isdir(d)],
                           key=lambda x: int(x.split('_')[1]) if '_' in x else 0)

    if not work_dirs:
        print("❌ 没发现 work_ 文件夹。")
        return

    # 4. 执行基础分析数据提取序列
    for wd in work_dirs:
        print(f"\n📊 处理副本数据: {wd}")
        wd_abs = os.path.abspath(wd)
        tackle_dir = os.path.join(wd_abs, "5_tackle_output")
        ndx_path = os.path.join(wd_abs, "3_core_file", "index.ndx")
        tpr_abs = os.path.join(wd_abs, "4_output", "md.tpr")
        xtc_final = os.path.join(tackle_dir, "md_final.xtc")
        lig_gro = os.path.join(wd_abs, "1_processed_done", "ligand.gro")

        if not os.path.exists(xtc_final):
            print(f"⚠️ {wd} 缺失 md_final.xtc，请先运行 os pbc")
            continue

        # 智能解析索引
        target_atoms = get_gro_atom_count(lig_gro)
        groups = parse_ndx_groups(ndx_path)
        id_sys = next((g['id'] for g in groups if g['name'].lower() == 'system'), "0")
        id_pro = next((g['id'] for g in groups if g['name'].lower() == 'protein'), "1")
        id_bb = next((g['id'] for g in groups if g['name'].lower() == 'backbone'), "4")

        # 寻找配体 ID：匹配原子数
        id_lig = None
        if target_atoms:
            matches = [g for g in groups if g['atom_count'] == target_atoms]
            if matches:
                best_match = next((m for m in matches if m['name'].lower() in ['other', 'ligand']), matches[0])
                id_lig = best_match['id']
                print(f"  🔍 配体识别成功: {best_match['name']} (ID:{id_lig}, Atoms:{target_atoms})")
        if not id_lig:
            print(f"  ⚠️ {wd} 配体识别失败，将默认尝试使用序号 12 (请检查 data.log)")
            id_lig = "12"

        # 执行数据提取序列
        print(f"  🚀 正在提取分析数据项至 {wd}/5_tackle_output...")

        # 参考结构
        run_gmx(tackle_dir, "trjconv", ["-s", tpr_abs, "-f", "md_final.xtc", "-o", "md_ref.gro", "-b", "0", "-e", "0"],
                f"{id_sys}\n", "Extract Ref Structure")
        # RMSD Protein
        run_gmx(tackle_dir, "rms", ["-s", "md_ref.gro", "-f", "md_final.xtc", "-o", "rmsd_protein.xvg", "-tu", "ns"],
                f"{id_bb}\n{id_bb}\n", "RMSD Protein")
        # RMSD Ligand
        run_gmx(tackle_dir, "rms", ["-s", "md_ref.gro", "-f", "md_final.xtc", "-o", "rmsd_ligand.xvg", "-tu", "ns"],
                f"{id_bb}\n{id_lig}\n", "RMSD Ligand")
        # RMSF Protein
        run_gmx(tackle_dir, "rmsf",
                ["-s", tpr_abs, "-f", "md_final.xtc", "-o", "rmsf_protein.xvg", "-res", "-n", ndx_path], f"{id_bb}\n",
                "RMSF Protein")
        # SASA Protein
        run_gmx(tackle_dir, "sasa", ["-s", tpr_abs, "-f", "md_final.xtc", "-o", "sasa_protein.xvg", "-n", ndx_path],
                f"{id_pro}\n", "SASA Protein")
        # SASA Ligand
        run_gmx(tackle_dir, "sasa", ["-s", tpr_abs, "-f", "md_final.xtc", "-o", "sasa_ligand.xvg", "-n", ndx_path],
                f"{id_lig}\n", "SASA Ligand")
        print(f"  ✅ {wd} 数据项提取完毕。")

    print("\n" + "=" * 60)
    print("🎉 任务完成！小主人可以随时查看各个副本下的数据文件啦！")


if __name__ == "__main__":
    main()