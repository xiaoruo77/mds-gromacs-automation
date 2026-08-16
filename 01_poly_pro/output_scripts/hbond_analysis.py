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
    """读取 gro 文件获取配体总原子数 (位于第二行)"""
    if not os.path.exists(gro_path): return None
    try:
        with open(gro_path, 'r') as f:
            lines = f.readlines()
            if len(lines) >= 2: return int(lines[1].strip())
    except:
        pass
    return None


def parse_ndx_groups(ndx_path):
    """解析 ndx 文件，返回组信息"""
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
    log_file = os.path.join(tackle_dir, "hbond.log")
    full_cmd_str = f"gmx {cmd} {' '.join(args)} << EOF\n{input_str}EOF"
    try:
        result = subprocess.run(["gmx", cmd] + args, cwd=tackle_dir, input=input_str,
                                text=True, check=True, capture_output=True)
        write_log(log_file, f"STEP: {step_name}\nCMD: {full_cmd_str}\nOUT: {result.stdout}\nERR: {result.stderr}")
        return True
    except subprocess.CalledProcessError as e:
        write_log(log_file, f"❌ ERROR: {step_name}\nCMD: {full_cmd_str}\nERR: {e.stderr}")
        print(f"  ❌ GROMACS 执行报错，详情见 hbond.log")
        return False


def main():
    print("=============================================================")
    print("🌟 Minai 自动化氢键特异性分析流 (HBond V1.3 副本指定版) 🌟")
    print("=============================================================")

    # 1. 复杂的参数解析（提取 -w 参数及其对应的数字后缀，兼容旧路径位置）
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
    proj_name = os.path.basename(os.getcwd()).lower()
    print(f"📍 体系识别: {proj_name} | 空间: {os.getcwd()}")

    # 3. 筛选 work 目录决策
    if target_work:
        wd_folder = f"work_{target_work}" if not target_work.startswith("work_") else target_work
        if os.path.exists(wd_folder) and os.path.isdir(wd_folder):
            work_dirs = [wd_folder]
            print(f"🎯 副本路由成功：已指定仅对单副本 {wd_folder} 执行氢键分析")
        else:
            print(f"❌ 错误：当前目录下未发现指定的副本文件夹 [{wd_folder}]！")
            return
    else:
        work_dirs = sorted([d for d in os.listdir('.') if d.startswith("work_") and os.path.isdir(d)],
                           key=lambda x: int(x.split('_')[1]) if '_' in x else 0)

    if not work_dirs:
        print("❌ 没发现 work_ 文件夹。")
        return

    # 4. 执行多副本/单副本氢键分析序列
    for wd in work_dirs:
        w_num = wd.split('_')[-1]
        prefix = f"{proj_name}_w{w_num}_"

        print(f"\n📊 正在处理副本: {wd}")
        wd_abs = os.path.abspath(wd)
        tackle_dir = os.path.join(wd_abs, "5_tackle_output")
        ndx_path = os.path.join(wd_abs, "3_core_file", "index.ndx")
        tpr_abs = os.path.join(wd_abs, "4_output", "md.tpr")
        xtc_final = os.path.join(tackle_dir, "md_final.xtc")
        lig_gro = os.path.join(wd_abs, "1_processed_done", "ligand.gro")

        if not os.path.exists(xtc_final) or not os.path.exists(ndx_path):
            print(f"  ⚠️  缺失必要输入文件（md_final.xtc/index.ndx），跳过该副本。")
            continue

        # 精确获取多糖配体的原子总数
        target_atoms = get_gro_atom_count(lig_gro)
        if not target_atoms:
            print("❌ [米奈报错]: 配体匹配失败 (找不到 ligand.gro 或文件损坏)")
            continue

        # 扫描并比对 ndx 组别
        groups = parse_ndx_groups(ndx_path)
        id_pro = next((g['id'] for g in groups if g['name'].lower() == 'protein'), "1")

        # 配体原子数严苛匹配
        id_lig = None
        matches = [g for g in groups if g['atom_count'] == target_atoms]
        if matches:
            best_match = next((m for m in matches if m['name'].lower() in ['other', 'ligand']), matches[0])
            id_lig = best_match['id']
            print(f"  🔍 配体识别成功: [{best_match['name']}] (ID: {id_lig} | 原子数: {target_atoms})")

        if not id_lig:
            print("❌ [米奈报错]: 配体匹配失败")
            continue

        hbond_input = f"{id_pro}\n{id_lig}\n"
        print(f"  🚀 正在向 GROMACS 注入经典氢键分析流...")

        # 核心氢键计算序列 (-hx 完美吐出占有率矩阵)
        run_gmx(tackle_dir, "hbond-legacy", [
            "-s", tpr_abs, "-f", xtc_final,
            "-num", f"{prefix}hbond_num.xvg",
            "-ac", f"{prefix}hbond_ac.xvg",
            "-dist", f"{prefix}hbond_dist.xvg",
            "-hx", f"{prefix}hbond_occupy.xvg",
            "-n", ndx_path
        ], hbond_input, f"{wd} HBond Analysis")

        print(f"  ✅ {wd} 处理成功！占有率数据排行榜已追加记录在 hbond.log 底部！")

    print("\n" + "=" * 60)
    print("🎉 报告小主人，氢键单副本流控制改造完成！")


if __name__ == "__main__":
    main()