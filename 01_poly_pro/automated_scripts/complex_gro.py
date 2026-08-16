import os
import sys
def run_complex_gro():
    # 1. 确定体系名称（当前文件夹名，如 U1）
    system_name = os.path.basename(os.getcwd())
    # 2. 定义相对路径：锁定 work_1/1_processed_done 目录
    proc_dir = os.path.join("work_1", "1_processed_done")
    p_gro_path = os.path.join(proc_dir, "protein.gro")
    l_gro_path = os.path.join(proc_dir, "ligand.gro")
    c_gro_path = os.path.join(proc_dir, "complex.gro")
    # 3. 检查输入文件是否存在
    if not os.path.exists(p_gro_path) or not os.path.exists(l_gro_path):
        print(f"❌ 错误：在 {proc_dir} 中未找到 protein.gro 或 ligand.gro")
        return
    print(f"🚀 正在合并 [{system_name}] 体系的坐标文件...")
    # 4. 执行合并逻辑 (严格遵循小主人提供的代码参考)
    try:
        # 读取输入文件
        with open(p_gro_path, "r") as f_p:
            p_lines = f_p.readlines()
        with open(l_gro_path, "r") as f_l:
            l_lines = f_l.readlines()
        p_count = int(p_lines[1])
        l_count = int(l_lines[1])
        # 写入合并后的 complex.gro
        with open(c_gro_path, "w") as f:
            # 标题行：动态识别体系名
            f.write(f"{system_name} Complex: Protein + Aligned Ligand\n")
            # 原子总数行
            f.write(f"{p_count + l_count:5d}\n")
            # 蛋白质坐标行 (第3行到倒数第2行)
            for line in p_lines[2:-1]: f.write(line)
            # 配体坐标行 (第3行到倒数第2行)
            for line in l_lines[2:-1]: f.write(line)
            # 盒子参数行 (蛋白质文件的最后一行)
            f.write(p_lines[-1])
        print(f"✅ 成功生成合并文件: {c_gro_path}")
        print(f"📊 原子统计: 蛋白({p_count}) + 配体({l_count}) = 总数({p_count + l_count})")
    except Exception as e:
        print(f"❌ 处理过程中出现异常: {e}")
if __name__ == "__main__":
    run_complex_gro()
