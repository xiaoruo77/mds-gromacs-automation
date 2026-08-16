import os
import sys
import shutil
import re
import json


def load_settings():
    """从根目录读取全局配置，实现跨设备路径对齐"""
    config_path = "setting_file.json"
    if not os.path.exists(config_path):
        print("❌ 错误：未发现 setting_file.json。请先运行 soft_find 配置仓库。")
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
    r"""处理 WSL 路径转换并动态定位 MD 工具仓库"""
    if not p: return p

    # 动态匹配 MD 仓库路径
    if p == "md_warehouse":
        p = os.path.join(settings["auto_paths"]["tools"], "md_mdp")

    p = p.replace('\\', '/').strip(' "\'')
    if len(p) > 1 and p[1] == ':':
        drive = p[0].lower()
        p = f"/mnt/{drive}{p[2:]}"
    return os.path.abspath(p)


def get_ndx_groups(ndx_path):
    """从 index.ndx 中提取组名以进行控温对齐"""
    if not os.path.exists(ndx_path):
        return []
    with open(ndx_path, 'r') as f:
        content = f.read()
    return re.findall(r'\[\s*(\S+)\s*\]', content)


def read_workflow_config(target_main_dir):
    candidates = []
    for root in [
        target_main_dir,
        os.path.join(target_main_dir, ".workflow"),
    ]:
        if os.path.isdir(root):
            candidates.extend(
                os.path.join(root, name)
                for name in os.listdir(root)
                if name.endswith(".txt")
            )
    for path in sorted(candidates):
        config = {}
        try:
            with open(path, "r", encoding="utf-8-sig") as handle:
                for raw in handle:
                    line = raw.split("#", 1)[0].strip()
                    if not line or "=" not in line:
                        continue
                    key, value = line.split("=", 1)
                    config[key.strip()] = value.strip()
        except OSError:
            continue
        if config.get("project_name"):
            return config
    return {}


def mdp_number(text, key):
    match = re.search(
        rf"(?mi)^\s*{re.escape(key)}\s*=\s*"
        r"([-+]?\d+(?:\.\d*)?(?:[Ee][-+]?\d+)?)",
        text,
    )
    if not match:
        raise RuntimeError(f"MDP is missing {key}")
    return float(match.group(1))


def apply_md_duration(path, requested_ns):
    with open(path, "r", encoding="utf-8") as handle:
        text = handle.read()
    dt_ps = mdp_number(text, "dt")
    current_steps = int(mdp_number(text, "nsteps"))
    if dt_ps <= 0:
        raise RuntimeError(f"MDP dt must be > 0 in {path}")
    if not requested_ns.strip():
        duration_ns = current_steps * dt_ps / 1000.0
        return (
            f"保留 MDP 时长: {current_steps} 步 × {dt_ps:g} ps "
            f"= {duration_ns:g} ns"
        )
    try:
        duration_ns = float(requested_ns)
    except ValueError as exc:
        raise RuntimeError(
            f"md_time_ns 必须留空或填写正数，当前值: {requested_ns!r}"
        ) from exc
    if duration_ns <= 0:
        raise RuntimeError(f"md_time_ns 必须大于 0，当前值: {duration_ns}")
    exact_steps = duration_ns * 1000.0 / dt_ps
    steps = int(round(exact_steps))
    if steps < 1 or abs(exact_steps - steps) > 1e-6:
        raise RuntimeError(
            f"md_time_ns={duration_ns:g} 无法用 dt={dt_ps:g} ps 精确表示"
        )
    updated, count = re.subn(
        r"(?mi)^(\s*nsteps\s*=\s*)\d+",
        rf"\g<1>{steps}",
        text,
        count=1,
    )
    if count != 1:
        raise RuntimeError(f"无法更新 {path} 中的 nsteps")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(updated)
    return (
        f"TXT 覆盖: md_time_ns={duration_ns:g} -> "
        f"{steps} 步 × {dt_ps:g} ps"
    )


def deploy_md_mdp(input_arg, target_main_dir):
    # 1. 加载配置并确定文件来源
    settings = load_settings()
    source_path = format_path(input_arg, settings)
    target_main_dir = os.path.abspath(target_main_dir)
    selected_file = None

    # --- 阶段 A: 选择 MD MDP 模板 ---
    if source_path.endswith('.mdp') and os.path.isfile(source_path):
        selected_file = source_path
    elif os.path.isdir(source_path):
        mdp_list = sorted([f for f in os.listdir(source_path) if f.endswith('.mdp')])
        if not mdp_list:
            print(f"❌ 在仓库 [{source_path}] 中未发现 .mdp 文件")
            return

        print(f"\n📄 在仓库 [{os.path.basename(source_path)}] 下发现以下配置:")
        for i, name in enumerate(mdp_list, 1):
            print(f"  [{i}] {name}")

        try:
            choice = input("\n请输入序号选择 MD MDP (回车退出): ")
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

    # --- 阶段 B: 固定从 work_1 读取索引组名 ---
    template_ndx = os.path.join(target_main_dir, "work_1", "3_core_file", "index.ndx")
    solute, solvent = "protein_ligand", "Water_and_ions"

    if os.path.exists(template_ndx):
        groups = get_ndx_groups(template_ndx)
        # 寻找溶质组 (优先匹配 protein_ligand)
        found_solute = next((g for g in groups if g.lower() == "protein_ligand"), None)
        if found_solute: solute = found_solute

        # 寻找溶剂组
        found_solvent = next((g for g in groups if g == "Water_and_ions"), None)
        if found_solvent: solvent = found_solvent
    else:
        print(f"⚠️ 警告：未发现 work_1 的 index.ndx，将使用默认组名。")

    # 构造最终写入的 tc-grps 行 [cite: 102-103]
    final_tc_line = f"tc-grps                 = {solute:<15} {solvent} ; 确保与 index.ndx 匹配"

    # --- 阶段 C: 识别并分发到所有 work_ 目录 ---
    work_dirs = [d for d in os.listdir(target_main_dir)
                 if d.startswith("work_") and os.path.isdir(os.path.join(target_main_dir, d))]

    if not work_dirs:
        print(f"⚠️ 未发现 work_ 文件夹。")
        return

    print(f"\n🚀 选定配置: {os.path.basename(selected_file)}")
    print(f"📦 正在统一修正并分发至各工作区 3_core_file...")

    workflow_config = read_workflow_config(target_main_dir)
    requested_ns = workflow_config.get("md_time_ns", "")
    for wd in work_dirs:
        # --- 核心准则：只分发至 3_core_file ---
        dest_dir = os.path.join(target_main_dir, wd, "3_core_file")
        if not os.path.exists(dest_dir):
            os.makedirs(dest_dir)

        dest_mdp = os.path.join(dest_dir, "md.mdp")

        with open(selected_file, 'r') as f:
            lines = f.readlines()

        with open(dest_mdp, 'w') as f:
            for line in lines:
                if line.strip().startswith("tc-grps"):
                    f.write(f"{final_tc_line}\n")
                else:
                    f.write(line)

        duration_detail = apply_md_duration(dest_mdp, requested_ns)
        print(f"  ✅ {wd}/3_core_file/md.mdp 就绪 ({duration_detail})")

    # --- 阶段 D: 返回确认内容 ---
    print(f"\n✨ 最终写入内容确认:")
    print(f"👉 {final_tc_line}")
    print(f"\n🎉 报告小主人，MD 配置文件分发已圆满完成！")


if __name__ == "__main__":
    path_arg = sys.argv[1] if len(sys.argv) > 1 else "md_warehouse"
    deploy_md_mdp(path_arg, os.getcwd())
