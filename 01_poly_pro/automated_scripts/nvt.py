import os
import sys
import json
import subprocess
from datetime import datetime
def load_json(file_path):
    """读取配置文件"""
    if not os.path.exists(file_path):
        return None
    with open(file_path, "r", encoding="utf-8") as f:
        return json.load(f)
def run_nvt():
    # 1. 加载配置信息
    settings = load_json("setting_file.json")
    hw_config = load_json("hardsoft.json")
    if not settings or not hw_config:
        print("❌ 错误：请确保已运行 soft_find 和 gmx_hardsoft。")
        return
    gmx_bin = settings["gmx"]["path"]
    mpi = hw_config["config"]["mpi"]
    threads = hw_config["config"]["omp_threads"]

    # 2. 确定工作目录
    if len(sys.argv) > 1:
        work_id = sys.argv[1]
    else:
        work_id = input("👉 请输入需要执行 NVT 的 work 编号 (如 1, 2...): ").strip()

    work_dir = f"work_{work_id}"
    core_dir = os.path.join(work_dir, "3_core_file")
    proc_dir = os.path.join(work_dir, "1_processed_done")

    if not os.path.exists(core_dir):
        print(f"❌ 错误：找不到路径 {core_dir}")
        return

    # 3. 文件路径检查 (NVT 需要 EM 的结果作为输入)
    files = {
        "mdp": os.path.join(core_dir, "nvt.mdp"),
        "gro": os.path.join(core_dir, "em.gro"),  # 必须使用 EM 后的坐标
        "top": os.path.join(proc_dir, "topol.top"),
        "index": os.path.join(core_dir, "index.ndx")
    }

    for name, path in files.items():
        if not os.path.exists(path):
            print(f"❌ 错误：缺少关键文件 {path}")
            return

    print(f"\n🔥 正在启动工作区 {work_dir} 的 NVT 平衡...")
    print(f"📊 硬件配置: MPI={mpi}, OpenMP={threads}")

    try:
        # 第一步：grompp 预编译
        # -r 参数用于位置限制 (Position Restraints)
        grompp_cmd = [
            gmx_bin, "grompp",
            "-f", "nvt.mdp",
            "-c", "em.gro",
            "-r", "em.gro",  # 核心修正：显式指定参考坐标文件
            "-p", os.path.abspath(files["top"]),
            "-n", "index.ndx",
            "-o", "nvt.tpr",
            "-maxwarn", "2"
        ]

        print("\n[1/2] 正在生成 nvt.tpr...")
        subprocess.run(grompp_cmd, cwd=core_dir, check=True)

        # 第二步：mdrun 正式运行 [针对 CUDA Error #700 进行了针对性优化]
        mdrun_cmd = [
            gmx_bin, "mdrun",
            "-v",
            "-deffnm", "nvt",
            "-ntmpi", str(mpi),
            "-ntomp", str(threads),
            "-pin", "on",  # 开启线程固定，提升性能
            "-nb", "gpu",  # 非键相互作用使用 GPU
            "-pme", "gpu",  # 长程静电使用 GPU
            "-update", "cpu"  # 关键：将更新/约束任务回传至 CPU，修复 CUDA 非法地址报错
        ]

        print("\n[2/2] 正在启动 mdrun 执行 NVT 平衡...")
        start_time = datetime.now()
        subprocess.run(mdrun_cmd, cwd=core_dir, check=True)

        print(f"\n✅ NVT 完成！耗时: {datetime.now() - start_time}")
        print(f"📂 结果文件已存至: {core_dir}")

    except subprocess.CalledProcessError:
        print(f"\n❌ GROMACS 运行报错，请检查 {core_dir}/nvt.log")
    except Exception as e:
        print(f"\n❌ 脚本异常: {e}")


if __name__ == "__main__":
    run_nvt()
