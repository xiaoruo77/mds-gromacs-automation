import os
import sys
import shutil


def format_path(p):
    """转换 Windows 路径至 WSL 绝对路径并清洗引号"""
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

    # 解析指定的源文件夹数字标签 (如 -5 -> 匹配带有 '5_' 开头的文件夹)
    target_num = None
    for arg in args:
        if arg.startswith('-') and arg[1:].isdigit():
            target_num = arg[1:]
            break

    # 解析核心目标文件靶向关键词
    # 过滤掉 -num 标签、-o 标签以及 -o 后面的路径参数，剩下的带减号或不带减号的文本即为关键词
    keyword = None
    for i, arg in enumerate(args):
        if arg == '-o':
            continue
        if i > 0 and args[i - 1] == '-o':
            continue
        if arg.startswith('-') and arg[1:].isdigit():
            continue
        # 提取靶向关键词（去除用户输入时可能携带的侧边减号）
        keyword = arg.lstrip('-')
        break

    # 解析目标输出路径 (-o)
    dest_raw = None
    if '-o' in args:
        try:
            dest_raw = args[args.index('-o') + 1]
        except IndexError:
            return

    if not target_num or not keyword or not dest_raw: return

    dest_root = format_path(dest_raw)
    os.makedirs(dest_root, exist_ok=True)

    # 排序扫描当前目录下所有的 work_ 副本
    work_dirs = sorted([d for d in os.listdir('.') if d.startswith("work_") and os.path.isdir(d)],
                       key=lambda x: int(x.split('_')[1]) if '_' in x else 0)

    for wd in work_dirs:
        # 检索当前 work 下匹配该数字开头的目标文件夹
        target_dir_name = None
        for sub in os.listdir(wd):
            if sub.startswith(f"{target_num}_") and os.path.isdir(os.path.join(wd, sub)):
                target_dir_name = sub
                break

        if not target_dir_name: continue
        source_zone = os.path.join(wd, target_dir_name)

        # 遍历目标文件夹，精确匹配包含关键词的文件并执行复制
        for file in os.listdir(source_zone):
            if keyword in file and os.path.isfile(os.path.join(source_zone, file)):
                src_file_path = os.path.join(source_zone, file)
                dest_file_path = os.path.join(dest_root, file)
                try:
                    if os.path.exists(dest_file_path):
                        os.remove(dest_file_path)
                    shutil.copy2(src_file_path, dest_file_path)
                except:
                    pass


if __name__ == "__main__":
    main()