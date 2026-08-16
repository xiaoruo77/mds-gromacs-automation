import os
import sys
import json
import subprocess
from datetime import datetime


def load_json(file_path):
    """读取环境或硬件配置文件"""
    if not os.path.exists(file_path):
        return None
    with open(file_path, "r", encoding="utf-8") as f:
        return json.load(f)


def run_production_md():
    # 1. 环境与硬件参数加载
    settings = load_json("setting_file.json")
    hw_config = load_json("hardsoft.json")

    if not settings or not hw_config:
        raise SystemExit("配置文件缺失。请确保已运行 soft_find 和相关硬件检测。")

    gmx_bin = settings["gmx"]["path"]
    mpi = hw_config["config"]["mpi"]
    threads = hw_config["config"]["omp_threads"]

    # 2. 确定工作区 (支持 as md 1 调用)
    if len(sys.argv) > 1:
        work_id = sys.argv[1]
    else:
        work_id = input("👉 请输入执行正式 MD 的 work 编号: ").strip()

    work_dir = f"work_{work_id}"
    core_dir = os.path.abspath(os.path.join(work_dir, "3_core_file"))
    proc_dir = os.path.abspath(os.path.join(work_dir, "1_processed_done"))
    out_dir = os.path.abspath(os.path.join(work_dir, "4_output"))

    if not os.path.exists(out_dir):
        print(f"❌ 错误：找不到输出目录 {out_dir}")
        return

    # 3. 文件路径准备 (正式 MD 承接 NPT 的结果)
    inputs = {
        "mdp": os.path.join(core_dir, "md.mdp"),
        "gro": os.path.join(core_dir, "npt.gro"),
        "cpt": os.path.join(core_dir, "npt.cpt"),
        "top": os.path.join(proc_dir, "topol.top"),
        "index": os.path.join(core_dir, "index.ndx")
    }

    existing_tpr = os.path.join(out_dir, "md.tpr")
    checkpoint = os.path.join(out_dir, "md.cpt")
    completed = os.path.join(out_dir, "md.gro")
    if os.path.isfile(completed) and os.path.getsize(completed) > 0:
        print(f"SKIP {work_dir}: validated md.gro already exists.")
        return

    # A prepared md.tpr is sufficient for a continuation. Fresh runs still
    # require all NPT/topology inputs so grompp can build md.tpr safely.
    if not os.path.isfile(existing_tpr):
        for name, path in inputs.items():
            if not os.path.exists(path):
                raise SystemExit(f"关键输入文件缺失 -> {path}")

    print(f"\n🧬 正在启动工作区 {work_dir} 的正式生产模拟 (Production MD)...")
    print(f"📊 硬件调用: MPI={mpi}, OpenMP={threads}")

    root_path = os.getcwd()

    try:
        # 切换到 4_output 执行，确保生成的轨迹、能量文件和 log 直接落入此文件夹
        os.chdir(out_dir)

        if not os.path.isfile("md.tpr"):
            grompp_cmd = [
                gmx_bin, "grompp",
                "-f", inputs["mdp"],
                "-c", inputs["gro"],
                "-t", inputs["cpt"],
                "-r", inputs["gro"],
                "-p", inputs["top"],
                "-n", inputs["index"],
                "-o", "md.tpr",
                "-maxwarn", "2"
            ]
            print("\n[1/2] 正在生成生产跑预编译文件 (md.tpr)...")
            subprocess.run(grompp_cmd, check=True)
        else:
            print("\n[1/2] 检测到已有 md.tpr，跳过 grompp。")

        # --- 第二阶段：mdrun 正式采样 ---
        # 针对 RTX 5060 Ti 优化的参数，包含 -update cpu 以防止非法地址错误
        mdrun_cmd = [
            gmx_bin, "mdrun",
            "-v",
            "-deffnm", "md",
            "-cpt", "1",
            "-ntmpi", str(mpi),
            "-ntomp", str(threads),
            "-pin", "on",
            "-nb", "gpu",
            "-pme", "gpu",
            "-update", "gpu"
        ]
        if os.path.isfile("md.cpt") and os.path.getsize("md.cpt") > 0:
            print("检测到 md.cpt，将从检查点继续并追加原有输出。")
            mdrun_cmd += ["-cpi", "md.cpt", "-append"]

        print("\n[2/2] 正式启动 mdrun。模拟开始，小主人可以喝杯咖啡休息一下了！")
        start_time = datetime.now()
        subprocess.run(mdrun_cmd, check=True)

        print(f"\n✅ 模拟圆满完成！耗时: {datetime.now() - start_time}")
        print(f"📂 轨迹及数据存放在: {out_dir}")

        if not os.path.isfile("md.gro") or os.path.getsize("md.gro") == 0:
            raise RuntimeError(f"GROMACS ended without a valid {out_dir}/md.gro")
    except (subprocess.CalledProcessError, RuntimeError) as exc:
        print(f"\n❌ GROMACS 运行出错，请检查 {out_dir}/md.log")
        raise SystemExit(1) from exc
    finally:
        os.chdir(root_path)


if __name__ == "__main__":
    run_production_md()
