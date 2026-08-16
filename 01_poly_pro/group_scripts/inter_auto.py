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
    print("🌟 Minai 原生交互式分子动力学流转总线 (inter_auto.py) 🌟")
    print("=============================================================")
    # 动态获取 automated_scripts 的路径
    current_dir = os.path.dirname(os.path.abspath(__file__))
    auto_file_dir = os.path.dirname(current_dir)
    scripts_dir = os.path.join(auto_file_dir, "automated_scripts")
    def run_py(script_name, *args):
        """完全继承终端的原生执行函数：跳出什么，就让你输入什么"""
        script_path = os.path.join(scripts_dir, script_name)
        if not os.path.exists(script_path):
            print(f"⚠️ [跳过] 未找到脚本: {script_name}")
            return
        cmd = [sys.executable, script_path] + list(args)
        print(f"\n" + "▼" * 60)
        print(f"🚀 [正在执行]: {script_name} {' '.join(args)}")
        print("▼" * 60)
        try:
            # check=True 保证如果任何一个脚本炸了（例如 EM 崩了），总线会立刻停下保护现场
            subprocess.run(cmd, check=True)
        except subprocess.CalledProcessError:
            print(f"\n❌ [致命错误] {script_name} 运行中断。流转总线已停止！")
            sys.exit(1)
    # --- 1. 初始化阶段 ---
    run_py("soft_find.py")
    run_py("gmx_hardsoft.py")
    run_py("auto_inite.py")

    # --- 2. 跨目录跳转 ---
    print("\n" + "=" * 60)
    print("🛑 初始化完成！米奈需要跟进到您的新体系目录中。")
    print("请回忆刚才您在 auto_inite 中填写的配置：")
    tgt = input("👉 请输入 target_path (工作根目录，如 D:\\...\\real2): ").strip()
    ln = input("👉 请输入 配体名字 (ln，如 M1): ").strip()

    system_root = os.path.join(format_path(tgt), ln)
    if os.path.exists(system_root):
        os.chdir(system_root)
        print(f"🔄 已成功切换至工作区: {system_root}")
    else:
        print(f"❌ 找不到该目录: {system_root}\n请检查您输入的路径！")
        sys.exit(1)

    # [米奈的微调保护]: 切换到新目录后，必须有 setting_file 才能跑 force_choose
    if not os.path.exists("setting_file.json"):
        print("⚠️ 检测到新目录缺少配置，正在自动为您补充运行软硬件侦测...")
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

    # 按照小主人的清单，依次执行这两个索引脚本
    run_py("protein_ligand.py")
    run_py("make_ndx.py")

    # --- 4. 先导工作区 (work_1) 逐级渗透 ---
    run_py("em.py", "1")
    run_py("nvt_mdp_file.py")
    run_py("nvt.py", "1")
    run_py("npt_mdp_file.py")
    run_py("npt.py", "1")
    run_py("md_mdp_file.py")
    run_py("md.py", "1")
    # --- 5. 同步数据 ---
    run_py("remove_file.py")
    # --- 6. 批量启动剩余的 Work 副本 ---
    # 自动识别当前目录下有几个 work_ 文件夹
    all_works = sorted([d for d in os.listdir('.') if d.startswith("work_") and os.path.isdir(d)],
                       key=lambda x: int(x.split('_')[1]))
    for w in all_works:
        idx = w.split('_')[1]
        if idx == "1":
            continue  # work_1 已经在上面跑过了
        print(f"\n" + "🌊" * 20)
        print(f"🌊 正在启动并行生产线: {w}")
        print("🌊" * 20)
        run_py("em.py", idx)
        run_py("nvt.py", idx)
        run_py("npt.py", idx)
        run_py("md.py", idx)
    print("\n🎉🎉🎉 报告小主人，所有流程均已执行完毕！米奈顺利收工！ 🎉🎉🎉")
if __name__ == "__main__":
    main()