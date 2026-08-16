import os
import sys
import subprocess


def format_path(p):
    """将 Windows 路径转换为 WSL 绝对路径"""
    if not p: return p
    p = p.replace('\\', '/').strip(' "\'')
    if len(p) > 1 and p[1] == ':':
        drive = p[0].lower()
        p = f"/mnt/{drive}{p[2:]}"
    return os.path.abspath(p)


def main():
    print("=============================================================")
    print("      Minai Native Interactive Pre-SSH Flow (V1.1)           ")
    print("      [ Task: EM -> NVT -> NPT | Ready for Server ]          ")
    print("=============================================================")

    # 动态获取 automated_scripts 的路径
    current_dir = os.path.dirname(os.path.abspath(__file__))
    auto_file_dir = os.path.dirname(current_dir)
    scripts_dir = os.path.join(auto_file_dir, "automated_scripts")

    def run_py(script_name, *args):
        """完全继承终端的原生执行函数：跳出什么，就让你输入什么"""
        script_path = os.path.join(scripts_dir, script_name)
        if not os.path.exists(script_path):
            print(f"\n[Skip] Script not found: {script_name}")
            return

        cmd = [sys.executable, script_path] + list(args)
        print(f"\n" + "-" * 60)
        print(f"RUNNING: {script_name} {' '.join(args)}")
        print("-" * 60)

        try:
            # check=True 保证如果任何一步报错，脚本会立刻停止
            subprocess.run(cmd, check=True)
        except subprocess.CalledProcessError:
            print(f"\n[FATAL ERROR] {script_name} failed. Flow terminated.")
            sys.exit(1)

    # --- 1. 初始化物理架构 ---
    run_py("auto_inite.py")

    # --- 2. 跨目录跳转 (移除 Emoji 避开编码错误) ---
    print("\n" + "=" * 60)
    print("Init Done! Minai needs to move into your project directory.")
    print("Please re-enter the configuration you just used:")

    tgt = input("Enter target_path (e.g. D:\\06_work_directory\\MDS\\real2): ").strip()
    ln = input("Enter ln (e.g. M1): ").strip()

    system_root = os.path.join(format_path(tgt), ln)

    if os.path.exists(system_root):
        os.chdir(system_root)
        print(f"\nSUCCESS: Changed directory to -> {system_root}")
    else:
        print(f"\nERROR: Path not found: {system_root}")
        print("Please check your input and try again.")
        sys.exit(1)

    # 运行软硬件对齐
    run_py("soft_find.py")
    run_py("gmx_hardsoft.py")

    # --- 3. 建模与参数分发 ---
    run_py("force_choose.py")
    run_py("em_mdp_file.py")
    run_py("protein_topol.py")
    run_py("ligand_topol.py")
    run_py("complex_gro.py")
    run_py("change_topol_a14se.py")
    run_py("box_solv.py")
    run_py("add_ions.py")
    run_py("protein_ligand.py")
    run_py("make_ndx.py")

    # --- 4. 先导工作区 (work_1) 预处理 ---
    run_py("em.py", "1")
    run_py("nvt_mdp_file.py")
    run_py("nvt.py", "1")
    run_py("npt_mdp_file.py")
    run_py("npt.py", "1")

    # 提前为服务器准备好 MD 的 MDP 配置文件
    run_py("md_mdp_file.py")

    # --- 5. 同步数据 (关键：加入 -test 参数) ---
    # 因为本地没跑 MD，不加 -test 的话 remove_file 会因为找不到 md.gro 而报错
    run_py("remove_file.py", "-test")

    # --- 6. 批量启动剩余的副本 (仅平衡阶段) ---
    all_works = sorted([d for d in os.listdir('.') if d.startswith("work_") and os.path.isdir(d)],
                       key=lambda x: int(x.split('_')[1]))

    for w in all_works:
        idx = w.split('_')[1]
        if idx == "1":
            continue  # work_1 已完成

        print(f"\n" + "~" * 60)
        print(f"PROCESSING Parallel Copy: {w} (Target: NPT)")
        print("~" * 60)

        run_py("em.py", idx)
        run_py("nvt.py", idx)
        run_py("npt.py", idx)

    print("\n" + "=" * 60)
    print("🎉 ALL PRE-PROCESSING TASKS COMPLETED!")
    print("System is balanced and ready for SSH upload to server.")
    print("=" * 60)


if __name__ == "__main__":
    main()