import os
import sys
import shutil


def format_path(p):
    """转换 Windows 路径至 WSL 绝对路径并净化引号"""
    if not p or p.strip() == "": return ""
    p = p.replace('“', '').replace('”', '').replace('"', '').replace("'", "").strip()
    p = p.replace('\\', '/')
    if len(p) > 1 and p[1] == ':':
        drive = p[0].lower()
        p = f"/mnt/{drive}{p[2:]}"
    return os.path.abspath(p)


def main():
    args = sys.argv[1:]
    if not args: return

    # 确保 100% 精准拿到当前工作区根目录名字（如 M1/M2/U1 等）
    curr_path = os.getcwd().rstrip('/')
    root_dir_name = os.path.basename(curr_path)
    if not root_dir_name:
        root_dir_name = os.path.split(curr_path)[1]
    if not root_dir_name:
        root_dir_name = "System"

    # 解析数字标签 (如 -7)
    target_num = None
    for arg in args:
        if arg.startswith('-') and arg[1:].isdigit():
            target_num = arg[1:]
            break

    # 解析联动路径 (-l)
    dest_raw = None
    if '-l' in args:
        try:
            dest_raw = args[args.index('-l') + 1]
        except IndexError:
            return
    else:
        non_flags = [a for a in args if not a.startswith('-')]
        if non_flags: dest_raw = non_flags[-1]

    if not target_num or not dest_raw: return

    dest_root = format_path(dest_raw)
    os.makedirs(dest_root, exist_ok=True)

    # 扫描所有的 work_ 副本
    work_dirs = sorted([d for d in os.listdir('.') if d.startswith("work_") and os.path.isdir(d)],
                       key=lambda x: int(x.split('_')[1]) if '_' in x else 0)

    for wd in work_dirs:
        w_num = wd.split('_')[-1]

        # 智能探测目标文件夹
        target_dir_name = None
        found_in_sub = None

        search_paths = [
            (".", wd),
            (wd, ""),
            (wd, "5_tackle_output"),
            (wd, "7_hbond_file")
        ]

        for base, sub in search_paths:
            check_zone = os.path.join(os.getcwd(), base, sub) if sub else os.path.join(os.getcwd(), base)
            if not os.path.exists(check_zone): continue

            for item in os.listdir(check_zone):
                item_path = os.path.join(check_zone, item)
                if not os.path.isdir(item_path): continue

                item_lower = item.lower()
                if item.startswith(f"{target_num}_") or (
                        target_num in item_lower and ("hbond" in item_lower or "bond" in item_lower)):
                    target_dir_name = item
                    found_in_sub = check_zone
                    break
            if target_dir_name: break

        if not target_dir_name or not found_in_sub: continue

        src_dir_path = os.path.abspath(os.path.join(found_in_sub, target_dir_name))

        # 组装新目录名称
        new_dir_name = f"{root_dir_name}_w{w_num}_{target_dir_name}"
        final_dest_path = os.path.join(dest_root, new_dir_name)

        if os.path.abspath(src_dir_path) == os.path.abspath(final_dest_path): continue

        try:
            # 安全核心修改点：若目标已存在则先清空，随后执行深度复制 (copytree)，确保原副本数据毫发无损
            if os.path.exists(final_dest_path):
                shutil.rmtree(final_dest_path)
            shutil.copytree(src_dir_path, final_dest_path)
            print(f"✅ 成功复制并归档: {target_dir_name} -> {new_dir_name}")
        except Exception as e:
            print(f"❌ 归档失败 {target_dir_name}: {e}")


if __name__ == "__main__":
    main()