import os
import shutil
import sys
import argparse
import time


def format_path(p):
    r"""
    将 Windows 风格路径及 UNC 路径转换为 WSL 兼容路径
    """
    if not p: return p
    # 统一替换斜杠并去除多余字符
    p = p.replace('\\', '/').strip(' "\'')
    
    # 1. 处理 WSL UNC 网络路径 (例如: //wsl.localhost/DISTRO/home/USER/...)
    if p.startswith('//wsl.localhost/'):
        parts = p.split('/')
        # parts 结构: ['', '', 'wsl.localhost', '发行版名称', 'home', ...]
        if len(parts) > 4:
            p = '/' + '/'.join(parts[4:])
            
    # 2. 处理传统 Windows 盘符路径 (例如: D:/...)
    elif len(p) > 1 and p[1] == ':':
        drive = p[0].lower()
        p = f"/mnt/{drive}{p[2:]}"
        
    return p

def robust_makedirs(path, max_retries=5):
    """
    强力创建目录函数：针对 WSL 访问 Windows 盘符时的同步延迟进行重试
    """
    for i in range(max_retries):
        try:
            os.makedirs(path, exist_ok=True)
            # 尝试访问一下，确保它真的在文件系统中挂载成功了
            if os.path.isdir(path):
                return True
        except (FileNotFoundError, FileExistsError):
            time.sleep(0.2)
    return os.path.isdir(path)


def run_init(raw_path, cp, lp, rp, files, target_path, ln, cf):
    # 路径格式化
    raw_path = format_path(raw_path)
    files = format_path(files)
    target_path = format_path(target_path)
    cf = int(cf)

    print(f"\n🚀 开始构建 [{ln}] 体系的 MD 自动化工作区...")

    if not os.path.exists(files):
        print(f"❌ Error: 未找到文件夹路径 {files}")
        return

    main_dir = os.path.join(target_path, ln)

    # --- 强力保护逻辑 v3.0：解决同名文件占用与 WSL  ghost 路径 ---
    if os.path.exists(main_dir) and not os.path.isdir(main_dir):
        print(f"⚠️ 发现同名文件占用路径，正在清理: {main_dir}")
        os.remove(main_dir)
        time.sleep(0.2)

    # 使用重试机制创建主目录
    if not robust_makedirs(main_dir):
        print(f"❌ Error: 无法创建主目录 {main_dir}，可能是权限或 WSL 同步问题。")
        return

    print(f"📁 主工作目录: {main_dir}")

    sub_folders = [
        "0_start_files", "1_processed_done", "2_final_input",
        "3_core_file", "4_output", "5_tackle_output", "6_binging_energy"
    ]

    files_to_copy = [cp, lp, rp]
    pure_ligand = f"{ln}.pdb"
    if os.path.exists(os.path.join(raw_path, pure_ligand)):
        files_to_copy.append(pure_ligand)

    for i in range(1, cf + 1):
        work_dir = os.path.join(main_dir, f"work_{i}")

        # 使用重试机制创建 work_i 目录
        if not robust_makedirs(work_dir):
            print(f"  ❌ Error: 无法创建子目录 {work_dir}")
            continue

        print(f"📂 配置中: work_{i}")

        for folder in sub_folders:
            target_sub = os.path.join(work_dir, folder)
            robust_makedirs(target_sub)

        # 1. 复制 GLYCAM 文件夹
        target_glycam = os.path.join(work_dir, f"structure_{ln}")
        if not os.path.exists(target_glycam):
            try:
                shutil.copytree(files, target_glycam)
            except Exception as e:
                print(f"  ├── ⚠️ 复制结构文件夹失败: {e}")

        # 2. 复制初始文件到 0_start_files
        target_start = os.path.join(work_dir, "0_start_files")
        for f_name in files_to_copy:
            src = os.path.join(raw_path, f_name)
            if os.path.exists(src):
                shutil.copy2(src, os.path.join(target_start, f_name))
                print(f"  ├── 📄 {f_name} OK")
            else:
                print(f"  ├── ⚠️ 缺失: {src}")

        # 3. 标准化命名到 1_processed_done
        target_proc = os.path.join(work_dir, "1_processed_done")
        std_mapping = {
            rp: "raw_protein.pdb",
            cp: "complex.pdb",
            lp: "raw_ligand.pdb"
        }
        for orig_name, std_name in std_mapping.items():
            src = os.path.join(raw_path, orig_name)
            if os.path.exists(src):
                shutil.copy2(src, os.path.join(target_proc, std_name))
                print(f"  ├── 🔄 标准化: {orig_name} -> {std_name} OK")

    print(f"\n🎉 执行完毕，已初始化 {cf} 个副本。")


if __name__ == "__main__":
    # 1. 如果输入 -s，展示示例
    if len(sys.argv) > 1 and sys.argv[1] == "-s":
        print(r"""示例 1 (完整参数名):
python3 00_init_workspace.py \
    --raw_path "/mnt/d/06_work_directory/MDS/U1_work_1/0_start_files" \
    --cp "M2_complex.pdb" \
    --lp "M2_after_duijie.pdb" \
    --rp "receptor.pdb" \
    --files "/mnt/d/06_work_directory/MDS/real2/M2/work_1/structure_M2" \
    --target_path "/mnt/d/06_work_directory/MDS/real2" \
    --ln "M2" \
    --cf 3

示例 2 (一键管道符调用):
auto_inite "D:\path\to\input_files|complex.pdb|ligand.pdb|receptor.pdb|D:\path\to\glycam_build_directory|D:\path\to\output_root|example_system|3"
""")
        sys.exit(0)

    # 2. 如果没有任何参数，进入交互问答模式
    if len(sys.argv) == 1:
        print("\n🌟 开启初始化交互模式，请依次回答以下问题：")
        raw_p = input("1. 初始文件目录在哪里 (raw_path)？\n👉 ").strip()
        cp_f = input("2. 对接组合 pdb 文件名 (cp)？\n👉 ").strip()
        lp_f = input("3. 配体对接后 pdb 文件名 (lp)？\n👉 ").strip()
        rp_f = input("4. 受体对接后 pdb 文件名 (rp)？\n👉 ").strip()
        gly_f = input("5. 从 GLYCAM-WEB 下载的结构文件夹路径 (files)？\n👉 ").strip()
        tgt_p = input("6. 工作根目录路径 (target_path)？\n👉 ").strip()
        lig_n = input("7. 配体名字 (ln)？\n👉 ").strip()
        cf_n = input("8. 重复几次实验 (cf)？[默认 3]\n👉 ").strip() or "3"

        run_init(raw_p, cp_f, lp_f, rp_f, gly_f, tgt_p, lig_n, cf_n)
        sys.exit(0)

    # 3. 原有逻辑 1: 处理 "|" 分隔的简化输入
    if "|" in sys.argv[1]:
        parts = [p.strip() for p in sys.argv[1].split("|")]
        if len(parts) == 8:
            run_init(*parts)
        else:
            print(f"❌ 参数数量不对！")
            sys.exit(1)

    # 4. 原有逻辑 2: 保持命令行参数兼容
    else:
        parser = argparse.ArgumentParser()
        parser.add_argument("--raw_path", required=True)
        parser.add_argument("--cp", required=True)
        parser.add_argument("--lp", required=True)
        parser.add_argument("--rp", required=True)
        parser.add_argument("--files", required=True)
        parser.add_argument("--target_path", required=True)
        parser.add_argument("--ln", required=True)
        parser.add_argument("--cf", type=int, default=3)
        args = parser.parse_args()
        run_init(args.raw_path, args.cp, args.lp, args.rp, args.files, args.target_path, args.ln, args.cf)
