import os
import sys
import json
import subprocess
import time
def load_json(file_path):
    if not os.path.exists(file_path): return None
    with open(file_path, "r", encoding="utf-8") as f:
        return json.load(f)
def get_gpu_usage():
    """获取第一个 GPU 的使用率 (仅限 NVIDIA)"""
    try:
        cmd = "nvidia-smi --query-gpu=utilization.gpu --format=csv,noheader,nounits"
        output = subprocess.check_output(cmd, shell=True).decode().strip()
        return int(output.split('\n')[0])
    except:
        return 0  # 如果没有显卡或读取失败，返回 0
def get_cpu_usage():
    """获取系统平均负载 (1分钟) 或 CPU 使用率"""
    try:
        # 获取最近 1 分钟的负载
        load_avg = os.getloadavg()[0]
        # 简单转换：如果负载小于 2.0 (对于 12 线程来说很空闲)
        return load_avg
    except:
        return 0
def check_work_status(work_dir):
    """检测工作区状态：返回 (是否待跑, 是否断点)"""
    out_dir = os.path.join(work_dir, "4_output")
    core_dir = os.path.join(work_dir, "3_core_file")
    tpr = os.path.join(out_dir, "md.tpr")
    # 如果 4_output 没 tpr，去 3_core_file 找 (兼容还没开始跑的情况)
    if not os.path.exists(tpr):
        tpr = os.path.join(core_dir, "md.tpr")
    gro = os.path.join(out_dir, "md.gro")
    cpt = os.path.join(out_dir, "md.cpt")  # 断点文件
    # 逻辑：只要没有 md.gro 且有 md.tpr，就是待跑任务
    if os.path.exists(tpr) and not os.path.exists(gro):
        return True, os.path.exists(cpt)
    return False, False
def run_md_task(work_id, is_continue):
    """执行 MD 或续跑 MD"""
    settings = load_json("setting_file.json")
    hw_config = load_json("hardsoft.json")
    gmx = settings["gmx"]["path"]
    mpi = hw_config["config"]["mpi"]
    omp = hw_config["config"]["omp_threads"]
    out_dir = os.path.abspath(f"work_{work_id}/4_output")
    root_path = os.getcwd()
    print(f"\n🚀 正在启动工作区 work_{work_id} ...")
    os.chdir(out_dir)
    # 构造 mdrun 命令
    # -deffnm md 会自动寻找 md.tpr 和 md.cpt
    cmd = [
        gmx, "mdrun", "-v",
        "-deffnm", "md",
        "-ntmpi", str(mpi),
        "-ntomp", str(omp),
        "-pin", "on", "-nb", "gpu", "-pme", "gpu", "-update", "cpu"
    ]
    # 如果是断点续跑，加入 -cpi 参数
    if is_continue:
        print("📝 检测到断点文件 md.cpt，执行续跑模式...")
        cmd.extend(["-cpi", "md.cpt"])
    else:
        print("🆕 执行全新 MD 运行...")
        # 如果 4_output 没 tpr，从 3_core_file 拷过来
        if not os.path.exists("md.tpr"):
            import shutil
            shutil.copy2(f"../3_core_file/md.tpr", "md.tpr")
    try:
        subprocess.run(cmd, check=True)
        print(f"✅ work_{work_id} 任务完成！")
    except Exception as e:
        print(f"❌ 运行中断: {e}")
    finally:
        os.chdir(root_path)
def main():
    # 1. 扫描所有 work 文件夹
    all_works = sorted([d for d in os.listdir('.') if d.startswith("work_") and os.path.isdir(d)],
                       key=lambda x: int(x.split('_')[1]))
    pending_tasks = []
    print("\n🔍 正在扫描模拟进度...")
    for wd in all_works:
        w_id = wd.split('_')[1]
        is_pending, is_cont = check_work_status(wd)
        if is_pending:
            pending_tasks.append((w_id, is_cont))
            status_str = "断点待续" if is_cont else "全新待跑"
            print(f"  [!] {wd}: {status_str}")
    if not pending_tasks:
        print("🎉 报告小主人，所有任务都已跑完（或未准备好 tpr）！")
        return
    # 2. 检查硬件资源
    gpu_util = get_gpu_usage()
    cpu_load = get_cpu_usage()
    print(f"\n📊 当前硬件状态: GPU使用率 {gpu_util}% | CPU负载 {cpu_load:.2f}")
    # 3. 决定运行模式
    auto_mode = "-v" in sys.argv
    if auto_mode:
        print("🌊 进入全自动批量续跑模式...")
        if gpu_util > 50:
            print("⚠️ 警告：检测到 GPU 正在高负荷运转，可能已有其他 MD 任务在跑。")
            confirm = input("是否强制并进？(y/n): ")
            if confirm.lower() != 'y': return
        for w_id, is_cont in pending_tasks:
            run_md_task(w_id, is_cont)
    else:
        print("\n📝 待处理列表:")
        for i, (w_id, _) in enumerate(pending_tasks, 1):
            print(f"  [{i}] work_{w_id}")
        choice = input("\n👉 请输入序号执行单个任务，或输入 'all' 全部顺序执行 (回车退出): ")
        if choice == 'all':
            for w_id, is_cont in pending_tasks:
                run_md_task(w_id, is_cont)
        elif choice.isdigit():
            idx = int(choice) - 1
            if 0 <= idx < len(pending_tasks):
                w_id, is_cont = pending_tasks[idx]
                run_md_task(w_id, is_cont)
if __name__ == "__main__":
    main()
