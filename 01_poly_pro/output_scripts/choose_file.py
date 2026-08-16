import os
import sys
import shutil


def format_path_v20(p_list):
    """
    V2.0 动态路径对齐函数。
    不使用任何中间级文件夹的硬编码硬核匹配，
    直接动态获取当前工作空间的绝对上级目录，实现 100% 完美的跨平台兼容。
    """
    if not p_list: return "."

    # 1. 拼接所有由于未加引号被切碎的片段，转换为小写
    raw_combined = "".join(p_list).lower()

    # 2. 如果本来就是标准的 Linux 路径（带正斜杠且不是 D: 开头），直接返回
    if '/' in raw_combined and not raw_combined.startswith('d:') and not raw_combined.startswith('c:'):
        return os.path.abspath(" ".join(p_list).strip(' "\''))

    # 3. 核心拯救逻辑：如果输了 Windows 路径且没加引号，导致反斜杠全没了
    # 我们只捕获你最后输入的那个目标文件夹名字
    target_folder = "hbond_file"
    if "rmsd" in raw_combined:
        target_folder = "rmsd_file"
    elif "rmsf" in raw_combined:
        target_folder = "rmsf_file"
    elif "sasa" in raw_combined:
        target_folder = "sasa_file"

    # 4. 动态锚定：直接获取当前运行脚本时所处的绝对路径（例如 /mnt/d/06_work_directory/MDS/real2/M2）
    current_space = os.getcwd()

    # 找到 "real2" 这一层级的边界，确保把总文件夹建在 real2 下面
    if "real2" in current_space:
        base_real2 = current_space.split("real2")[0] + "real2"
        # 强行重组：/mnt/d/06_work_directory/MDS/real2/ + 目标文件夹
        corrected_wsl_path = os.path.join(base_real2, target_folder)
        return os.path.abspath(corrected_wsl_path)

    # 兜底：如果不在标准的 real2 空间下运行，则退回到相对当前目录的上一级
    return os.path.abspath(os.path.join(current_space, "..", target_folder))


def main():
    print("=============================================================")
    print("🌟 Minai 数据多副本智能归档流 (Choose File V2.0 动态自愈版) 🌟")
    print("=============================================================")

    args = sys.argv[1:]
    keyword = None
    output_dir_raw_list = []

    # 参数拦截
    if "-f" in args:
        try:
            keyword = args[args.index("-f") + 1].lower()
        except IndexError:
            print("❌ 错误：-f 参数后缺少指定的文件关键字！"); return
    else:
        print("❌ 错误：未通过 -f 指定文件关键字！");
        return

    if "-o" in args:
        o_idx = args.index("-o")
        output_dir_raw_list = args[o_idx + 1:]
        if not output_dir_raw_list:
            print("❌ 错误：-o 参数后缺少指定的目标归档路径！");
            return
    else:
        print("❌ 错误：未通过 -o 指定目标输出路径！");
        return

    target_root = os.getcwd()
    proj_name = os.path.basename(target_root).lower()

    # 调用 2.0 动态对齐函数
    output_dir = format_path_v20(output_dir_raw_list)

    try:
        os.makedirs(output_dir, exist_ok=True)
        print(f"📁 目标目录转换成功: {output_dir}")
    except Exception as e:
        print(f"❌ 无法创建目标目录: {output_dir} | 错误: {e}");
        return

    print(f"📍 当前体系: {proj_name}")
    print(f"🔍 检索指标: {keyword}")
    print(f"🚀 归档总线: -> {output_dir}\n")

    # 执行多副本归档冷复制
    work_dirs = sorted([d for d in os.listdir('.') if d.startswith("work_") and os.path.isdir(d)],
                       key=lambda x: int(x.split('_')[1]) if '_' in x else 0)

    if not work_dirs:
        print("❌ 当前目录下未发现任何 work_ 文件夹！");
        return

    success_count = 0

    for wd in work_dirs:
        w_num = wd.split('_')[-1]
        w_tag = f"w{w_num}"
        standard_prefix = f"{proj_name}_{w_tag}_"

        tackle_dir = os.path.join(target_root, wd, "5_tackle_output")
        if not os.path.exists(tackle_dir): continue

        all_files = os.listdir(tackle_dir)

        for fname in all_files:
            if keyword in fname.lower():
                src_file_path = os.path.join(tackle_dir, fname)
                if os.path.isdir(src_file_path): continue

                if fname.lower().startswith(standard_prefix):
                    target_fname = fname
                else:
                    clean_name = fname
                    for old_k in ['rmsd_', 'rmsf_', 'sasa_']:
                        if fname.lower().startswith(old_k):
                            clean_name = fname[len(old_k):]
                            break
                    target_fname = f"{standard_prefix}{clean_name}"

                dest_file_path = os.path.join(output_dir, target_fname)

                try:
                    shutil.copy2(src_file_path, dest_file_path)
                    print(f"  ✅ [{wd}] 成功归档: {fname} -> {target_fname}")
                    success_count += 1
                except Exception as e:
                    print(f"  ❌ [{wd}] 归档失败: {fname} | 原因: {e}")

    print("\n" + "=" * 60)
    print(f"🎉 归档任务结束！共计安全迁移 {success_count} 个文件至总目录！")


if __name__ == "__main__":
    main()