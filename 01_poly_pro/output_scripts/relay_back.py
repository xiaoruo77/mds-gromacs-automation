import os
import sys
import shutil


def format_path(p):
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

    src_raw = None
    if '-l' in args:
        try:
            src_raw = args[args.index('-l') + 1]
        except IndexError:
            return
    else:
        non_flags = [a for a in args if not a.startswith('-')]
        if non_flags: src_raw = non_flags[-1]

    if not src_raw: return
    archive_root = format_path(src_raw)

    if not os.path.exists(archive_root):
        print(f"❌ 错误：未找到目标路径 {archive_root}")
        return

    # 彻底修复 WSL 路径结尾斜杠导致的截断为空问题
    curr_path = os.getcwd().rstrip('/')
    root_dir_name = os.path.basename(curr_path)
    if not root_dir_name:
        root_dir_name = os.path.split(curr_path)[1]
    if not root_dir_name:
        root_dir_name = "M2"  # 终极硬回退底线

    found_any = False
    for archived_dir in os.listdir(archive_root):
        archived_dir_path = os.path.join(archive_root, archived_dir)
        if not os.path.isdir(archived_dir_path): continue

        parts = archived_dir.split('_')
        if len(parts) >= 3 and parts[1].startswith('w'):
            sys_name = parts[0]
            w_num = parts[1][1:]

            if sys_name.lower() != root_dir_name.lower():
                continue

            target_work = f"work_{w_num}"
            original_dir_name = "_".join(parts[2:])
            target_dest_path = os.path.abspath(os.path.join(os.getcwd(), target_work, original_dir_name))

            try:
                if os.path.exists(target_work):
                    if os.path.exists(target_dest_path):
                        shutil.rmtree(target_dest_path)
                    shutil.move(archived_dir_path, target_dest_path)
                    print(f"✅ 发还成功: {archived_dir} -> {target_work}/{original_dir_name}")
                    found_any = True
            except Exception as e:
                print(f"❌ 发还失败 {archived_dir}: {e}")

    if not found_any:
        print(f"⚠️ 警告: 外部总线 {archive_root} 中不存在属于体系 [{root_dir_name}] 的文件夹。")


if __name__ == "__main__":
    main()