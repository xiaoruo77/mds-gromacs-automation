import os
import sys
import json
import subprocess
import re
from datetime import datetime
def load_settings():
    """从当前目录读取环境配置 setting_file.json"""
    config_file = "setting_file.json"
    if not os.path.exists(config_file):
        print(f"❌ 找不到 {config_file}。请先在根目录下运行 soft_find。")
        sys.exit(1)
    with open(config_file, "r", encoding="utf-8") as f:
        return json.load(f)
def run_box_solv():
    # 1. 环境准备与相对路径定义
    settings = load_settings()
    gmx_bin = settings["gmx"]["path"]
    proc_dir = os.path.join("work_1", "1_processed_done")
    complex_gro = "complex.gro"
    newbox_gro = "newbox.gro"
    solv_gro = "solv.gro"
    top_file = "topol.top"
    log_file = "box_solv.log"  # 所有的输出都将记录在这里
    if not os.path.exists(os.path.join(proc_dir, complex_gro)):
        print(f"❌ 错误：在 {proc_dir} 下未找到 {complex_gro}。")
        return
    print(f"🚀 开始执行体系盒子定义与溶剂化...")
    # 准备日志记录
    log_content = []
    log_content.append(f"=== MDS 自动化任务记录: 盒子与溶剂化 ===\n")
    log_content.append(f"执行时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    log_content.append(f"当前体系: {os.path.basename(os.getcwd())}\n\n")
    # 2. 定义盒子 (editconf)
    cmd_editconf = [
        gmx_bin, "editconf",
        "-f", complex_gro, "-o", newbox_gro,
        "-c", "-d", "1.2", "-bt", "dodecahedron"
    ]
    print(f"📦 正在定义盒子...")
    try:
        # 捕获所有输出
        res_e = subprocess.run(cmd_editconf, cwd=proc_dir, check=True, capture_output=True, text=True)
        log_content.append("--- [1] gmx editconf 输出 ---\n")
        log_content.append(res_e.stdout + res_e.stderr + "\n")
        print(f"✅ 盒子定义完成。")
    except subprocess.CalledProcessError as e:
        print(f"❌ editconf 失败，详情见日志。")
        with open(os.path.join(proc_dir, log_file), "w", encoding="utf-8") as f:
            f.write(res_e.stdout + res_e.stderr)
        return
    # 3. 溶剂化 (solvate)
    cmd_solvate = [
        gmx_bin, "solvate",
        "-cp", newbox_gro, "-cs", "spc216.gro",
        "-o", solv_gro, "-p", top_file
    ]
    print(f"💧 正在填充溶剂...")
    try:
        res_s = subprocess.run(cmd_solvate, cwd=proc_dir, check=True, capture_output=True, text=True)
        log_content.append("--- [2] gmx solvate 输出 ---\n")
        log_content.append(res_s.stdout + res_s.stderr + "\n")
        # 解析水分子数量
        sol_match = re.search(r"Number of solvent molecules:\s+(\d+)", res_s.stderr)
        if sol_match:
            sol_count = sol_match.group(1)
            print(f"✅ 溶剂化完成！共加入水分子 (SOL): {sol_count}")
            log_content.append(f"解析结果: SOL = {sol_count}\n")
    except subprocess.CalledProcessError as e:
        print(f"❌ solvate 执行失败。")
        log_content.append(f"\nERROR:\n{e.stderr}\n")
        return
    # 4. 写入日志文件
    with open(os.path.join(proc_dir, log_file), "w", encoding="utf-8") as f:
        f.writelines(log_content)
    print(f"✅ 日志已存入: {os.path.join(proc_dir, log_file)}")
    print(f"🎉 体系已在 {proc_dir} 下完成‘入住’！")
if __name__ == "__main__":
    run_box_solv()