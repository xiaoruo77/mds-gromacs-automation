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
def run_npt():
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
        work_id = input("👉 请输入需要执行 NPT 的 work 编号 (如 1, 2...): ").strip()
    work_dir = f"work_{work_id}"
    core_dir = os.path.abspath(os.path.join(work_dir, "3_core_file"))
    proc_dir = os.path.abspath(os.path.join(work_dir, "1_processed_done"))
    if not os.path.exists(core_dir):
        print(f"❌ 错误：找不到路径 {core_dir}")
        return
    # 3. 文件路径检查 (NPT 需要 NVT 的结果作为输入)
    # 输入文件必须包含 nvt.gro 和 nvt.cpt 以确保速度和压力耦合的连续性
    inputs = {
        "mdp": os.path.join(core_dir, "npt.mdp"),
        "gro": os.path.join(core_dir, "nvt.gro"),
        "cpt": os.path.join(core_dir, "nvt.cpt"), # 续接速度
        "top": os.path.join(proc_dir, "topol.top"),
        "index": os.path.join(core_dir, "index.ndx")
    }
    for name, path in inputs.items():
        if not os.path.exists(path):
            print(f"❌ 错误：缺少关键输入文件 {path}")
            return
    print(f"\n💎 正在启动工作区 {work_dir} 的 NPT 平衡...")
    print(f"📊 硬件配置: MPI={mpi}, OpenMP={threads}")
    # 保存根目录，准备切换
    root_path = os.getcwd()
    try:
        # 切换到 core_dir 执行，确保所有生成的 log/edr 都掉在这里
        os.chdir(core_dir)

        # --- 第一阶段：grompp 预编译 ---
        # -r 依然指向 nvt.gro，作为位置限制的参考坐标
        # -t 用于读取 nvt.cpt，确保速度平滑接续
        grompp_cmd = [
            gmx_bin, "grompp",
            "-f", "npt.mdp",
            "-c", "nvt.gro",
            "-t", "nvt.cpt",
            "-r", "nvt.gro",
            "-p", os.path.abspath(inputs["top"]),
            "-n", "index.ndx",
            "-o", "npt.tpr",
            "-maxwarn", "2"
        ]
        print("\n[1/2] 正在生成 npt.tpr...")
        subprocess.run(grompp_cmd, check=True)
        # --- 第二阶段：mdrun 正式运行 ---
        # 复刻 NVT 中验证成功的 GPU 优化方案 [cite: 14, 69]
        mdrun_cmd = [
            gmx_bin, "mdrun",
            "-v",
            "-deffnm", "npt",
            "-ntmpi", str(mpi),
            "-ntomp", str(threads),
            "-pin", "on",
            "-nb", "gpu",
            "-pme", "gpu",
            "-update", "cpu"  # 核心：将约束放在 CPU，防止 CUDA Error #700
        ]
        print("\n[2/2] 正在启动 mdrun 执行 NPT 平衡...")
        start_time = datetime.now()
        subprocess.run(mdrun_cmd, check=True)

        print(f"\n✅ NPT 完成！耗时: {datetime.now() - start_time}")
        print(f"📂 结果文件已存至: {core_dir}")

    except subprocess.CalledProcessError:
        print(f"\n❌ GROMACS 运行报错，请检查 npt.log")
    except Exception as e:
        print(f"\n❌ 脚本异常: {e}")
    finally:
        # 回到根目录
        os.chdir(root_path)

if __name__ == "__main__":
    run_npt()
