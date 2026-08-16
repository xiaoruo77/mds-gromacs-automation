import os
import sys
import json
import subprocess
import platform
from datetime import datetime
def get_cpu_info():
    """探测 CPU 型号 (适配本地及 Linux 服务器)"""
    try:
        if platform.system() == "Linux":
            # 优先尝试 lscpu 抓取型号
            cmd = r"lscpu | grep 'Model name' | sed 's/Model name[: ]*//'"
            cpu = subprocess.check_output(cmd, shell=True).decode().strip()
            if not cpu:
                # 备选方案：解析 cpuinfo
                cmd = r"grep -m 1 'model name' /proc/cpuinfo | cut -d: -f2"
                cpu = subprocess.check_output(cmd, shell=True).decode().strip()
            return cpu
        return platform.processor()
    except:
        return None


def get_gpu_info():
    """探测 GPU 型号 (通过 nvidia-smi)"""
    try:
        cmd = r"nvidia-smi --query-gpu=name --format=csv,noheader"
        return subprocess.check_output(cmd, shell=True).decode().strip()
    except:
        return None


def run_main():
    # 1. 启动即刻返回当前硬件
    cpu_model = get_cpu_info()
    gpu_model = get_gpu_info()

    print("\n" + "=" * 60)
    print(f"🖥️  当前硬件探测结果:")
    if cpu_model: print(f"   CPU: {cpu_model}")
    if gpu_model: print(f"   GPU: {gpu_model}")
    print("=" * 60 + "\n")

    # 2. 极简交互逻辑

    # 询问 mpi：回车默认 1
    mpi_val = input("❓ mpi 是多少？[直接回车默认 1]: ").strip() or "1"

    # 询问核心：支持 P+E 格式 (如 6+4)
    cores = input("❓ 核心数目是多少？(支持如 6+4): ").strip() or "Unknown"

    # 询问线程：即你想要使用的 mp/线程数
    use_threads = input("❓ 你想要使用的线程是多少？: ").strip() or "Unknown"

    # 3. 汇总并写入 hardsoft.json (自动覆盖原文件)
    hardware_data = {
        "metadata": {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "owner": "MDS Automation Authors",
            "system_type": platform.system()
        },
        "hardware": {
            "cpu": cpu_model or "Unknown",
            "gpu": gpu_model or "No GPU",
            "cores": cores
        },
        "config": {
            "mpi": mpi_val,
            "omp_threads": use_threads
        }
    }
    # 执行写入
    with open("hardsoft.json", "w", encoding="utf-8") as f:
        json.dump(hardware_data, f, indent=4, ensure_ascii=False)

    print(f"\n✅ 硬件配置已更新: hardsoft.json")
    print(f"🚀 并行策略已锁定: MPI={mpi_val} | Threads={use_threads}")


if __name__ == "__main__":
    run_main()