import os
import sys
import json
import subprocess
import re
from datetime import datetime

def load_settings():
    config_file = "setting_file.json"
    if not os.path.exists(config_file):
        print(f"❌ 找不到 {config_file}。请先运行 soft_find。")
        sys.exit(1)
    with open(config_file, "r", encoding="utf-8") as f:
        return json.load(f)

def get_ligand_atom_count(gro_path):
    """精准读取参考文件原子数，这是星星亮起的唯一依据"""
    if not os.path.exists(gro_path): return None
    try:
        with open(gro_path, 'r') as f:
            lines = f.readlines()
            if len(lines) >= 2: return int(lines[1].strip())
    except: return None
    return None

def parse_groups(raw_text):
    """解析 GROMACS 输出的组信息"""
    pattern = r"(\d+)\s+([\w\-\+]+)\s*:\s*(\d+)\s+atoms"
    matches = re.findall(pattern, raw_text)
    return [(m[0], m[1].strip(), m[2]) for m in matches]

def run_make_ndx():
    settings = load_settings()
    gmx_bin = settings["gmx"]["path"]

    # --- 1. 路径定义 (保持不变) ---
    proc_dir = os.path.join("work_1", "1_processed_done")
    core_dir = os.path.join("work_1", "3_core_file")
    input_gro_rel = "solv_ions.gro"
    output_ndx_rel = os.path.join("..", "3_core_file", "index.ndx")
    ligand_gro = os.path.join(proc_dir, "ligand.gro")

    if not os.path.exists(os.path.join(proc_dir, input_gro_rel)):
        print(f"❌ 错误：未找到 {input_gro_rel}")
        return

    # --- 2. 探测与数据获取 (加入反馈) ---
    ref_count = get_ligand_atom_count(ligand_gro)
    # 【新增反馈行】让小主人一眼看到脚本读到了多少
    if ref_count:
        print(f"📊 [探测器] 识别到参考配体原子数: {ref_count}")
    else:
        print(f"⚠️ [探测器] 未能从 {ligand_gro} 获取原子数")

    probe_cmd = [gmx_bin, "make_ndx", "-f", input_gro_rel]
    res_probe = subprocess.run(probe_cmd, cwd=proc_dir, input="q\n", capture_output=True, text=True)
    groups = parse_groups(res_probe.stdout + res_probe.stderr)

    # --- 3. 参数模式识别 (完全保留原本的功能) ---
    is_ff = "-ff" in sys.argv  # 强制全自动
    is_f = "-f" in sys.argv and not is_ff  # 安全自动模式

    l_idx, detected_name = None, ""
    force_interactive = False

    # 核心匹配逻辑：寻找原子数匹配项 (排除 Protein 和 System)
    matches = [g for g in groups if ref_count and int(g[2]) == ref_count and g[1] not in ["Protein", "System"]]

    if len(matches) == 1:
        l_idx, detected_name = matches[0][0], matches[0][1]
    elif len(matches) > 1:
        if is_ff:
            # -ff 模式下的优先级筛选 (保持不变)
            priority = ["unminimized-gas", "Other", "LIG", "MOL"]
            for p in priority:
                target = next((m for m in matches if m[1] == p), None)
                if target:
                    l_idx, detected_name = target[0], target[1]
                    break
        elif is_f:
            force_interactive = True

    p_idx = next((g[0] for g in groups if g[1] == "Protein"), None)

    # --- 4. 界面交互 (修复星星显示) ---
    if (not is_f and not is_ff) or force_interactive or not l_idx:
        print("\n" + "=" * 65)
        print(f"{'编号':<10} {'组名':<30} {'原子数量':<12}")
        print("-" * 65)
        for g in groups:
            # 【修复点】只要原子数相等且不是 System，星星就会亮起
            mark = f" ⭐(匹配参考数: {ref_count})" if ref_count and int(g[2]) == ref_count and g[1] != "System" else ""
            print(f"{g[0]:<10} {g[1]:<30} {g[2]:<12}{mark}")
        print("=" * 65)

        if force_interactive:
            print(f"⚠️ 发现多个候选组，已强制进入手动指定模式：")

        choice = input("\n👉 请输入组序号 (用逗号分隔) [回车自动合并 P+L]: ").strip()
        if not choice:
            if l_idx and p_idx:
                final_groups = f"{p_idx} | {l_idx}"
            else:
                print("❌ 无法自动匹配，请输入序号。")
                return
        else:
            final_groups = choice.replace(",", " | ")
    else:
        # 自动抓取模式
        final_groups = f"{p_idx} | {l_idx}"
        print(f"🚀 已自动锁定：Protein({p_idx}) 与 {detected_name}({l_idx})")

    # --- 5. 执行生成 (保持不变) ---
    new_name = input(f"\n📝 请输入新组名 [直接回车默认为 protein_ligand]: ").strip() or "protein_ligand"
    try:
        max_idx = max([int(g[0]) for g in groups]) if groups else 24
        ndx_commands = f"{final_groups}\nname {max_idx + 1} {new_name}\nq\n"
        subprocess.run([gmx_bin, "make_ndx", "-f", input_gro_rel, "-o", output_ndx_rel],
                       input=ndx_commands, cwd=proc_dir, capture_output=True, text=True, check=True)
        print(f"✅ 索引已保存至: work_1/3_core_file/index.ndx")
    except Exception as e:
        print(f"❌ 运行失败: {e}")

if __name__ == "__main__":
    run_make_ndx()