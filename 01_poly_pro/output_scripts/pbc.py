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


def get_index_map(ndx_path):
    """解析 index.ndx 获取组序号"""
    index_map = {}
    if not os.path.exists(ndx_path): return index_map
    try:
        with open(ndx_path, 'r') as f:
            count = 0
            for line in f:
                if line.startswith('['):
                    name = line.replace('[', '').replace(']', '').strip().lower()
                    index_map[name] = str(count)
                    count += 1
    except:
        pass
    return index_map


def write_log(log_path, content):
    """将运行信息写入 pbc.log"""
    with open(log_path, "a", encoding="utf-8") as f:
        timestamp = datetime.now().strftime("[%Y-%m-%d %H:%M:%S]")
        f.write(f"{timestamp}\n{content}\n" + "=" * 50 + "\n")


def run_trjconv(tackle_dir, cmd_args, input_groups, step_name):
    """执行 gmx trjconv 并记录日志"""
    if not os.path.exists(tackle_dir):
        os.makedirs(tackle_dir)

    log_file = os.path.join(tackle_dir, "pbc.log")
    input_str = "\n".join(input_groups) + "\n"

    # 构建完整的命令行字符串用于日志记录
    full_cmd = f"gmx trjconv {' '.join(cmd_args)} << EOF\n{input_str}EOF"

    try:
        # 执行命令并捕获输出
        result = subprocess.run(["gmx", "trjconv"] + cmd_args,
                                cwd=tackle_dir, input=input_str,
                                text=True, check=True, capture_output=True)

        # 记录成功日志
        log_content = f"STEP: {step_name}\nCOMMAND: {full_cmd}\nSTDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
        write_log(log_file, log_content)
        return True

    except subprocess.CalledProcessError as e:
        # 记录失败日志并打印到屏幕
        log_content = f"❌ ERROR IN STEP: {step_name}\nCOMMAND: {full_cmd}\nSTDOUT:\n{e.stdout}\nSTDERR:\n{e.stderr}"
        write_log(log_file, log_content)
        print(f"❌ {step_name} 运行失败！具体报错请查看: {log_file}")
        print(f"--- GROMACS 错误输出 ---\n{e.stderr}")
        return False


def main():
    print("=============================================================")
    print("🌟 Minai 自动化 PBC 处理 (V2.1 副本指定增强版) 🌟")
    print("=============================================================")

    # 1. 复杂的参数解析（兼容路径与 -w 参数位置自由）
    args = sys.argv[1:]
    target_work = None
    path_candidates = []

    # 提取 -w 参数及其对应的数字后缀
    if "-w" in args:
        w_idx = args.index("-w")
        try:
            target_work = args[w_idx + 1].strip()
        except IndexError:
            print("❌ 错误：-w 参数后缺少具体的副本编号（例如 -w 4）！")
            return
        # 清除 -w 及其关联数值，剩下的作为路径候选者
        path_candidates = [args[i] for i in range(len(args)) if i != w_idx and i != (w_idx + 1)]
    else:
        path_candidates = args

    # 2. 确定目标根路径
    path_arg = path_candidates[0] if path_candidates else "."
    target_root = format_path(path_arg)

    if not os.path.exists(target_root) or target_root == "/":
        print(f"⚠️ 路径无效。")
        manual_path = input("👉 请重新粘贴路径: ").strip()
        if not manual_path: return
        target_root = format_path(manual_path)

    os.chdir(target_root)
    print(f"📍 目标空间: {os.getcwd()}")

    # 3. 副本筛选决策
    if target_work:
        # 统一格式化为带有 "work_" 的目录命名形式
        wd_folder = f"work_{target_work}" if not target_work.startswith("work_") else target_work
        if os.path.exists(wd_folder) and os.path.isdir(wd_folder):
            work_dirs = [wd_folder]
            print(f"🎯 副本路由成功：已指定仅对单副本 {wd_folder} 执行分析")
        else:
            print(f"❌ 错误：当前目录下未发现指定的副本文件夹 [{wd_folder}]！")
            return
    else:
        # 全量副本检索
        work_dirs = sorted([d for d in os.listdir('.') if d.startswith("work_") and os.path.isdir(d)],
                           key=lambda x: int(x.split('_')[1]) if '_' in x else 0)

    if not work_dirs:
        print("❌ 没发现合法的 work_ 文件夹。")
        return

    # 4. 执行 PBC 分析流水线
    for wd in work_dirs:
        print(f"\n📦 处理副本: {wd}")
        wd_abs = os.path.abspath(wd)
        tpr_abs = os.path.join(wd_abs, "4_output", "md.tpr")
        xtc_abs = os.path.join(wd_abs, "4_output", "md.xtc")
        ndx_abs = os.path.join(wd_abs, "3_core_file", "index.ndx")
        tackle_dir = os.path.join(wd_abs, "5_tackle_output")

        if not (os.path.exists(tpr_abs) and os.path.exists(xtc_abs) and os.path.exists(ndx_abs)):
            print(f"⚠️ {wd} 必要输入文件（md.tpr/md.xtc/index.ndx）缺失，跳过。")
            continue

        idx_map = get_index_map(ndx_abs)
        id_sys, id_pro, id_bb = idx_map.get("system", "0"), idx_map.get("protein", "1"), idx_map.get("backbone", "4")

        common = ["-n", ndx_abs]
        print(f"🚀 轨迹处理中... (日志将写入 {wd}/5_tackle_output/pbc.log)")

        # Step 1: Cluster
        if run_trjconv(tackle_dir, ["-s", tpr_abs, "-f", xtc_abs, "-o", "md_cluster.xtc", "-pbc", "cluster"] + common,
                       [id_pro, id_sys], "Step-1 PBC Cluster"):
            # Step 2: Center
            if run_trjconv(tackle_dir,
                           ["-s", tpr_abs, "-f", "md_cluster.xtc", "-o", "md_whole.xtc", "-pbc", "mol", "-center",
                            "-ur", "compact"] + common, [id_pro, id_sys], "Step-2 Center/Compact"):
                # Step 3: Fit
                if run_trjconv(tackle_dir, ["-s", tpr_abs, "-f", "md_whole.xtc", "-o", "md_final.xtc", "-fit",
                                            "rot+trans"] + common, [id_bb, id_sys], "Step-3 Rot+Trans Fit"):
                    print(f"✅ {wd} 处理圆满成功！")

    print("\n" + "=" * 60)
    print("🎉 任务完成！小主人可以检查对应的 pbc.log 查看详情喔！")


if __name__ == "__main__":
    main()