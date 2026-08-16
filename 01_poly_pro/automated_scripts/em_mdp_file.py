import os
import sys
import shutil
import json


def load_settings():
    """读取全局配置，确保跨设备路径一致性"""
    config_path = "setting_file.json"
    if not os.path.exists(config_path):
        print("❌ 错误：未发现 setting_file.json。请先运行 soft_find。")
        sys.exit(1)
    with open(config_path, "r", encoding="utf-8") as f:
        settings = json.load(f)
    tools_root = os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__)))),
        "00_tool_file",
    )
    if os.path.isdir(tools_root):
        settings.setdefault("auto_paths", {})["tools"] = tools_root
    return settings


def format_path(p, settings):
    r"""处理 WSL 路径转换及仓库快捷跳转"""
    if not p: return p
    if p == "em_warehouse":
        # 自动定位到工具箱下的 em_mdp 子目录
        p = os.path.join(settings["auto_paths"]["tools"], "em_mdp")

    p = p.replace('\\', '/').strip(' "\'')
    if len(p) > 1 and p[1] == ':':
        drive = p[0].lower()
        p = f"/mnt/{drive}{p[2:]}"
    return os.path.abspath(p)


def deploy_mdp(input_arg):
    # 1. 确定配置与文件来源
    settings = load_settings()
    source_path = format_path(input_arg, settings)
    target_main_dir = os.getcwd()
    selected_file = None

    # 原功能保留：支持特定路径或仓库交互选择
    if source_path.endswith('.mdp') and os.path.isfile(source_path):
        selected_file = source_path
    elif os.path.isdir(source_path):
        mdp_list = sorted([f for f in os.listdir(source_path) if f.endswith('.mdp')])
        if not mdp_list:
            print(f"❌ 仓库 [{source_path}] 下无 .mdp 文件")
            return

        print(f"\n📄 在仓库 [{os.path.basename(source_path)}] 下发现以下配置:")
        for i, name in enumerate(mdp_list, 1):
            print(f"  [{i}] {name}")
        try:
            choice = input("\n请输入序号选择 MDP (直接回车退出): ")
            if not choice: return
            idx = int(choice) - 1
            if 0 <= idx < len(mdp_list):
                selected_file = os.path.join(source_path, mdp_list[idx])
            else:
                return
        except ValueError:
            return
    else:
        return

    if not selected_file: return

    # 2. 识别工作目录
    work_dirs = [d for d in os.listdir(target_main_dir)
                 if d.startswith("work_") and os.path.isdir(os.path.join(target_main_dir, d))]

    if not work_dirs:
        print(f"⚠️ 未在 [{os.path.basename(target_main_dir)}] 发现 work_ 文件夹。")
        return

    print(f"\n🚀 选定配置: {os.path.basename(selected_file)}")
    print(f"📦 正在精准分发至 3_core_file 并重命名为 em.mdp...")

    for wd in work_dirs:
        # --- 核心修改：仅分发至 3_core_file，移除 1_processed_done ---
        dest_dir = os.path.join(target_main_dir, wd, "3_core_file")
        if not os.path.exists(dest_dir):
            os.makedirs(dest_dir)

        # 复制并统一命名
        shutil.copy2(selected_file, os.path.join(dest_dir, "em.mdp"))
        print(f"  ✅ {wd}/3_core_file/em.mdp 就绪")

    print(f"\n🎉 报告小主人，EM 配置文件部署已收拢至 3_core_file，任务圆满完成！")


if __name__ == "__main__":
    path_arg = sys.argv[1] if len(sys.argv) > 1 else "em_warehouse"
    deploy_mdp(path_arg)
