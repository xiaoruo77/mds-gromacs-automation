import os
import sys
import shutil
import json
def load_settings():
    """从当前目录读取全局配置文件，获取跨设备对齐的路径"""
    config_path = "setting_file.json"
    if not os.path.exists(config_path):
        print("❌ 错误：未发现 setting_file.json。")
        print("💡 请先在体系根目录（如 U1）运行 soft_find。")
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
def deploy_force_field():
    # 1. 加载配置并动态拼接力场仓库路径
    settings = load_settings()
    # 直接从小主人设定的工具箱路径下锁定 force_field 文件夹
    warehouse_path = os.path.join(settings["auto_paths"]["tools"], "force_field")
    target_main_dir = os.getcwd()
    if not os.path.exists(warehouse_path):
        print(f"❌ 错误：在工具箱中未找到力场文件夹: {warehouse_path}")
        return
    # 2. 扫描仓库下的 .ff 文件夹并进行交互选择
    ff_list = sorted([d for d in os.listdir(warehouse_path)
                      if d.endswith('.ff') and os.path.isdir(os.path.join(warehouse_path, d))])
    if not ff_list:
        print(f"❌ 在 [{warehouse_path}] 下未发现任何 .ff 力场文件夹。")
        return
    print(f"\n📂 已锁定力场仓库: {warehouse_path}")
    print(f"📄 发现以下力场配置:")
    for i, name in enumerate(ff_list, 1):
        print(f"  [{i}] {name}")
    try:
        choice = input("\n请输入序号选择力场 (直接回车退出): ")
        if not choice: return
        idx = int(choice) - 1
        if 0 <= idx < len(ff_list):
            selected_ff_path = os.path.join(warehouse_path, ff_list[idx])
            ff_name = ff_list[idx]
        else:
            print("❌ 序号超出范围")
            return
    except ValueError:
        print("❌ 输入无效")
        return
    # 3. 识别当前目录下的 work_ 文件夹并进行分发
    work_dirs = [d for d in os.listdir(target_main_dir)
                 if d.startswith("work_") and os.path.isdir(os.path.join(target_main_dir, d))]
    if not work_dirs:
        print(f"⚠️ 当前路径 [{os.path.basename(target_main_dir)}] 未发现 work_ 文件夹。")
        return
    print(f"\n🚀 选定力场: {ff_name}")
    print(f"📦 正在同步分发至各工作区...")
    for wd in work_dirs:
        # 同时分发至 1_processed_done (用于建模) 和 3_core_file (用于运行/备份)
        for sub in ["1_processed_done", "3_core_file"]:
            dest_path = os.path.join(target_main_dir, wd, sub, ff_name)
            # 如果目标已存在旧力场，先清理再覆盖，确保文件是最新的
            if os.path.exists(dest_path):
                shutil.rmtree(dest_path)
            shutil.copytree(selected_ff_path, dest_path)
        print(f"  ✅ {wd} 分发就绪")
    print(f"\n🎉 报告小主人，力场 [ {ff_name} ] 已成功部署至所有工作区！")
if __name__ == "__main__":
    deploy_force_field()
