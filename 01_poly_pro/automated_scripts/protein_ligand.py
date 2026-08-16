import os
import sys
import json
import subprocess
import re
from datetime import datetime


def load_settings():
    """从根目录读取环境配置"""
    config_file = "setting_file.json"
    if not os.path.exists(config_file):
        print(f"❌ 找不到 {config_file}。请确认你在 U1 这种根目录下运行。")
        sys.exit(1)
    with open(config_file, "r", encoding="utf-8") as f:
        return json.load(f)


def parse_groups(output_text):
    """
    强力正则：捕获包含 +、-、_ 等符号的组名
    """
    pattern = r"\s*(\d+)\s+([^\s:]+)\s*:\s*(\d+)\s+atoms"
    groups = re.findall(pattern, output_text)
    return groups


def run_make_ndx():
    # 1. 环境准备 (此时 cwd 必须是 U1 根目录)
    settings = load_settings()
    gmx_bin = settings["gmx"]["path"]

    # 路径严格按照根目录结构定义
    input_gro = "work_1/1_processed_done/solv_ions.gro"
    output_ndx = "work_1/3_core_file/index.ndx"
    log_file = "work_1/3_core_file/make_ndx.log"

    if not os.path.exists(input_gro):
        print(f"❌ 严重错误：未找到文件 {input_gro}。")
        print("💡 提示：请确保你在 U1 根目录下，且 add_ions 已成功生成 solv_ions.gro。")
        return

    # 2. 探测组别
    # 核心修正：不使用 cwd 切换，直接在根目录调用路径
    probe_cmd = [gmx_bin, "make_ndx", "-f", input_gro]
    res_probe = subprocess.run(probe_cmd, input="q\n", capture_output=True, text=True)

    # 汇总输出
    full_output = res_probe.stdout + res_probe.stderr
    groups = parse_groups(full_output)

    if not groups:
        print("❌ 无法提取组别信息。GROMACS 原始反馈如下：")
        print("-" * 50)
        print(full_output)
        print("-" * 50)
        return

    # 3. 交互界面
    print("\n" + "=" * 50)
    print(f"{'编号':<6} {'组名':<24} {'原子数量':<10}")
    print("-" * 50)
    for g in groups:
        print(f"{g[0]:<8} {g[1]:<26} {g[2]:<10}")
    print("=" * 50)

    choice = input("\n👉 请输入要结合的组序号 (用逗号分隔) [直接回车自动合并 Protein+Other]: ").strip()

    if not choice:
        # 自动定位 Protein 和 Other (配体)
        p_idx = next((g[0] for g in groups if g[1] == "Protein"), None)
        l_idx = next((g[0] for g in groups if g[1] == "Other"), None)
        if p_idx and l_idx:
            final_groups = f"{p_idx} | {l_idx}"
            print(f"✨ 默认选择：Protein({p_idx}) & Other({l_idx})")
        else:
            print("❌ 无法自动匹配组名，请手动输入序号。")
            return
    else:
        final_groups = choice.replace(",", " | ")

    new_name = "protein_ligand"
    new_name_input = input(f"📝 请输入新组名 [直接回车默认为 {new_name}]: ").strip()
    if new_name_input:
        new_name = new_name_input

    # 4. 执行生成
    # 获取新组号
    max_idx = max([int(g[0]) for g in groups])
    new_idx = max_idx + 1
    ndx_commands = f"{final_groups}\nname {new_idx} {new_name}\nq\n"

    try:
        # 同样在根目录执行，-o 指向 3_core_file
        subprocess.run([gmx_bin, "make_ndx", "-f", input_gro, "-o", output_ndx],
                       input=ndx_commands, capture_output=True, text=True, check=True)

        with open(log_file, "w", encoding="utf-8") as f:
            f.write(f"Time: {datetime.now()}\nStatus: Success\nNew Group: {new_name}")

        print(f"✅ 成功！索引文件已生成并存入: {output_ndx}")

    except Exception as e:
        print(f"❌ 索引生成过程发生错误，请检查权限。")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--help":
        print("用法: 在 U1 根目录下运行 protein_ligand")
    else:
        run_make_ndx()