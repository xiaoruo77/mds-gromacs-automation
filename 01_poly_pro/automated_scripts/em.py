import os
import sys
import json
import subprocess
from datetime import datetime


def load_json(file_path):
    """通用 JSON 读取"""
    if not os.path.exists(file_path):
        return None
    with open(file_path, "r", encoding="utf-8") as f:
        return json.load(f)


def run_em():
    # 1. 环境与硬件配置加载
    settings = load_json("setting_file.json")
    hw_config = load_json("hardsoft.json")

    if not settings or not hw_config:
        print("❌ 错误：请确保已运行 soft_find 和 gmx_hardsoft。")
        return

    gmx_bin = settings["gmx"]["path"]
    mpi = hw_config["config"]["mpi"]
    threads = hw_config["config"]["omp_threads"]

    # 2. 确定目标工作目录
    if len(sys.argv) > 1:
        work_id = sys.argv[1]
    else:
        work_id = input("👉 请输入需要执行的 work 编号 (如 1, 2...): ").strip()

    work_dir = f"work_{work_id}"
    core_dir = os.path.join(work_dir, "3_core_file")
    proc_dir = os.path.join(work_dir, "1_processed_done")

    if not os.path.exists(core_dir):
        print(f"❌ 错误：找不到路径 {core_dir}，请检查编号是否正确。")
        return

    # 3. 文件路径校验
    files = {
        "mdp": os.path.join(core_dir, "em.mdp"),
        "index": os.path.join(core_dir, "index.ndx"),
        "gro": os.path.join(proc_dir, "solv_ions.gro"),
        "top": os.path.join(proc_dir, "topol.top")
    }

    for name, path in files.items():
        if not os.path.exists(path):
            print(f"❌ 错误：缺少关键文件 {path}")
            return

    print(f"\n🚀 开始执行工作区 {work_dir} 的能量最小化 (EM)...")
    print(f"📊 硬件调用: MPI={mpi}, OpenMP={threads} threads")

    try:
        # --- 第一阶段：grompp 预编译 ---
        # 【核心修正】：增加 "-r" 参数。在新版 GMX 中，若拓扑包含 posre，必须显式指定参考坐标。
        grompp_cmd = [
            gmx_bin, "grompp",
            "-f", "em.mdp",
            "-c", os.path.abspath(files["gro"]),
            "-r", os.path.abspath(files["gro"]),  # 显式指定参考位置，解决 Fatal error
            "-p", os.path.abspath(files["top"]),
            "-n", "index.ndx",
            "-o", "em.tpr",
            "-maxwarn", "2"
        ]

        print("\n[1/2] 正在生成 em.tpr...")
        subprocess.run(grompp_cmd, cwd=core_dir, check=True)

        # --- 第二阶段：mdrun 正式运行 ---
        mdrun_cmd = [
            gmx_bin, "mdrun",
            "-v",
            "-deffnm", "em",
            "-ntmpi", str(mpi),
            "-ntomp", str(threads)
        ]
        # GPU 加速判定
        if "GPU" in hw_config["hardware"]["gpu"]:
            mdrun_cmd += ["-nb", "gpu", "-pme", "gpu"]
        print("\n[2/2] 正在启动 mdrun...")
        start_time = datetime.now()
        subprocess.run(mdrun_cmd, cwd=core_dir, check=True)
        end_time = datetime.now()
        print(f"\n✅ EM 完成！耗时: {end_time - start_time}")
        print(f"📂 结果存放在: {core_dir}")
    except subprocess.CalledProcessError:
        print(f"\n❌ GROMACS 执行过程中出错，请检查日志。")
    except Exception as e:
        print(f"\n❌ 发生未知错误: {e}")
if __name__ == "__main__":
    run_em()
