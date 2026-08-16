import os
import sys
import json
import argparse
import subprocess


def load_settings():
    """从体系根目录读取环境配置 setting_file.json"""
    config_file = "setting_file.json"
    if not os.path.exists(config_file):
        print(f"❌ 找不到 {config_file}。请先在体系根目录下运行 soft_find。")
        sys.exit(1)
    with open(config_file, "r", encoding="utf-8") as f:
        return json.load(f)


def get_ff_list(proc_dir):
    """获取 1_processed_done 下的力场列表"""
    return sorted([d for d in os.listdir(proc_dir) if d.endswith(".ff") and os.path.isdir(os.path.join(proc_dir, d))])


def choose_interactive(items, item_type, default_idx=0):
    """通用交互式选择界面"""
    print(f"\n📂 请选择{item_type}:")
    for i, item in enumerate(items, 1):
        suffix = " (默认)" if i - 1 == default_idx else ""
        print(f"  [{i}] {item}{suffix}")

    choice = input(f"\n请输入序号 [直接回车选择 {items[default_idx]}]: ").strip()
    if not choice:
        return items[default_idx]
    try:
        idx = int(choice) - 1
        if 0 <= idx < len(items):
            return items[idx]
    except:
        pass
    return items[default_idx]


def run_pdb2gmx():
    # 1. 基础环境准备
    settings = load_settings()
    gmx_bin = settings["gmx"]["path"]

    main_dir = os.getcwd()
    # 锁定处理 work_1
    proc_dir = os.path.join(main_dir, "work_1", "1_processed_done")
    # 标准化的输入文件名
    standard_receptor = "raw_protein.pdb"
    input_path = os.path.join(proc_dir, standard_receptor)

    if not os.path.exists(input_path):
        print(f"❌ 找不到输入文件: {input_path}")
        print("请确认初始化脚本是否已将受体更名为 raw_protein.pdb 并存入 1_processed_done。")
        return

    # 2. 解析命令行参数
    parser = argparse.ArgumentParser(description="生成蛋白拓扑文件 (严谨版)")
    parser.add_argument("-f", "--forcefield", help="力场名称 (匹配成功则跳过交互)")
    parser.add_argument("-w", "--water", help="水模型 (匹配成功则跳过交互)")
    args = parser.parse_args()

    # 3. 确定力场 (严格交互逻辑)
    ff_list = get_ff_list(proc_dir)
    if not ff_list:
        print(f"❌ 在 {proc_dir} 下未发现力场文件夹。")
        return

    selected_ff = None
    # 只有当命令行提供了参数时，才尝试自动匹配
    if args.forcefield:
        target = args.forcefield.lower()
        for ff in ff_list:
            if target in ff.lower():
                selected_ff = ff.replace(".ff", "")
                break

    # --- 核心修改：如果没有命令行显式指定参数，无论文件夹里有几个力场，都强制弹出交互 ---
    if not selected_ff:
        raw_ff = choose_interactive(ff_list, "力场")
        selected_ff = raw_ff.replace(".ff", "")

    # 4. 确定水模型 (严格交互逻辑)
    watermodels_path = os.path.join(
        proc_dir, f"{selected_ff}.ff", "watermodels.dat"
    )
    if not os.path.isfile(watermodels_path):
        raise SystemExit(
            f"Selected force field has no watermodels.dat: {watermodels_path}"
        )
    with open(watermodels_path, "r", encoding="utf-8") as handle:
        water_models = [
            line.split()[0].lower()
            for line in handle
            if line.strip() and not line.lstrip().startswith(("#", ";"))
        ]
    if not water_models:
        raise SystemExit(
            f"Selected force field declares no water models: {watermodels_path}"
        )
    selected_water = None
    if args.water:
        target_w = args.water.lower().replace("/", "").replace("-", "")
        for w in water_models:
            if target_w == w.replace("-", ""):
                selected_water = w
                break
        if not selected_water:
            raise SystemExit(
                f"Water model {args.water!r} is not supported by "
                f"{selected_ff}.ff; available: {', '.join(water_models)}"
            )

    # 同样，没传参数就必须选
    if not selected_water:
        selected_water = choose_interactive(water_models, "水模型")

    # 5. 执行 GMX 命令
    print(f"\n💎 正在为 work_1 制作蛋白拓扑...")
    print(f"🧬 力场: {selected_ff}")
    print(f"💧 水模型: {selected_water}")

    cmd = [
        gmx_bin, "pdb2gmx",
        "-f", standard_receptor,
        "-o", "protein.gro",
        "-p", "topol.top",
        "-i", "posre.itp",
        "-ff", selected_ff,
        "-water", selected_water,
        "-ignh"
    ]

    try:
        subprocess.run(cmd, cwd=proc_dir, check=True)
        print(f"\n🎉 蛋白质拓扑已生成！存放在: {proc_dir}")
    except subprocess.CalledProcessError:
        print("\n❌ GROMACS 运行出错。")


if __name__ == "__main__":
    run_pdb2gmx()
