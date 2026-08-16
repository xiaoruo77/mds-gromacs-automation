import os
import sys
import matplotlib.pyplot as plt


def format_path(p):
    """Windows 路径转 WSL 绝对路径"""
    if not p or p.strip() == "": return "."
    p = p.replace('\\', '/').strip(' "\'')
    if len(p) > 1 and p[1] == ':':
        drive = p[0].lower()
        p = f"/mnt/{drive}{p[2:]}"
    return os.path.abspath(p)


def parse_xvg(file_path, convert_ns=False):
    """解析 xvg 文件"""
    x, y = [], []
    try:
        with open(file_path, 'r') as f:
            for line in f:
                if line.startswith(('@', '#', '&')) or not line.strip(): continue
                parts = line.split()
                if len(parts) >= 2:
                    try:
                        val_x = float(parts[0])
                        val_y = float(parts[1])
                        if convert_ns: val_x = val_x / 1000.0
                        x.append(val_x)
                        y.append(val_y)
                    except ValueError:
                        continue
    except:
        pass
    return x, y


def save_plot(x, y, title, xlabel, ylabel, output_path):
    """通用的绘图保存函数"""
    # 绘图前先对数据按 X 轴排序，防止出现回马枪连线
    try:
        sorted_data = sorted(zip(x, y))
        sx, sy = zip(*sorted_data)
    except:
        return False

    plt.close('all')
    plt.figure(figsize=(8, 5), dpi=200)
    plt.plot(sx, sy, linewidth=1.0, color='#2c7bb6')
    plt.grid(False)
    plt.title(title, fontsize=12, fontweight='bold')
    plt.xlabel(xlabel, fontsize=10)
    plt.ylabel(ylabel, fontsize=10)
    plt.tight_layout()

    if os.path.exists(output_path):
        os.remove(output_path)
    plt.savefig(output_path, bbox_inches='tight')
    plt.close()
    return True


def plot_xvg_logic(file_path, tackle_dir):
    fname = os.path.basename(file_path).lower()
    need_conversion = 'sasa' in fname

    x, y = parse_xvg(file_path, convert_ns=need_conversion)
    if not x or not y: return False

    base_name = os.path.basename(file_path).replace('.xvg', '')

    # --- RMSF 特殊处理：多链切割 ---
    if 'rmsf' in fname:
        # 1. 绘制总图 (Combined)
        save_plot(x, y, base_name, 'Residue Number', 'RMSF (nm)', os.path.join(tackle_dir, f"{base_name}.png"))

        # 2. 尝试识别链断裂 (判据：残基序号变小，即重置)
        chains = []
        if len(x) > 0:
            curr_x, curr_y = [x[0]], [y[0]]
            for i in range(1, len(x)):
                if x[i] < x[i - 1]:  # 发现序号重置，切分链
                    chains.append((curr_x, curr_y))
                    curr_x, curr_y = [], []
                curr_x.append(x[i])
                curr_y.append(y[i])
            chains.append((curr_x, curr_y))

        # 3. 如果识别到多条链，按长度排序并单独画图
        if len(chains) >= 2:
            # 按残基数量降序排列，最长的是 Chain 1
            chains.sort(key=lambda c: len(c[0]), reverse=True)
            for idx, (cx, cy) in enumerate(chains, 1):
                chain_img_name = f"{base_name}_chain_{idx}.png"
                save_plot(cx, cy, f"{base_name} - Chain {idx}", 'Residue Number', 'RMSF (nm)',
                          os.path.join(tackle_dir, chain_img_name))
                print(f"  ✅ 生成链图: {chain_img_name} (长度: {len(cx)} 残基)")
        return True
    # --- RMSD / SASA 处理 ---
    else:
        ylabel = 'RMSD (nm)' if 'rmsd' in fname else ('SASA (nm²)' if 'sasa' in fname else 'Y-axis')
        return save_plot(x, y, base_name, 'Time (ns)', ylabel, os.path.join(tackle_dir, f"{base_name}.png"))
def main():
    print("=============================================================")
    print("🌟 Minai XVG 可视化引擎 V2.6 (多链识别增强版) 🌟")
    print("=============================================================")
    args = sys.argv[1:]
    target_root, test_work = ".", None
    if "-l" in args:
        try:
            target_root = args[args.index("-l") + 1]
        except:
            pass
    if "-test" in args:
        try:
            test_work = args[args.index("-test") + 1]
        except:
            pass

    target_root = format_path(target_root)
    if not os.path.exists(target_root): print("❌ 路径无效"); return

    os.chdir(target_root)

    if test_work:
        work_dirs = [f"work_{test_work}"]
    else:
        work_dirs = sorted([d for d in os.listdir('.') if d.startswith("work_") and os.path.isdir(d)],
                           key=lambda x: int(x.split('_')[1]) if '_' in x else 0)

    for wd in work_dirs:
        tackle_dir = os.path.join(os.getcwd(), wd, "5_tackle_output")
        if not os.path.exists(tackle_dir): continue

        print(f"🎨 正在绘图: {wd}")
        xvg_files = [f for f in os.listdir(tackle_dir) if f.endswith('.xvg')]

        for xvg in xvg_files:
            if any(k in xvg.lower() for k in ['rmsd', 'rmsf', 'sasa']):
                if plot_xvg_logic(os.path.join(tackle_dir, xvg), tackle_dir):
                    if 'rmsf' not in xvg.lower():  # RMSF 内部已经打过勾了
                        print(f"  ✅ {xvg} -> PNG")

    print("\n" + "=" * 60)
    print("🎉 绘图完成！RMSF 已自动切割长短链并分别出图。")


if __name__ == "__main__":
    main()