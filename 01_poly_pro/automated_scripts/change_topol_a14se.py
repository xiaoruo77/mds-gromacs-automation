import os
import sys
def run_change_topol():
    # 1. 路径锁定：使用相对位置访问 work_1/1_processed_done/topol.top
    proc_dir = os.path.join("work_1", "1_processed_done")
    top_path = os.path.join(proc_dir, "topol.top")
    # 检查拓扑文件是否存在
    if not os.path.exists(top_path):
        print(f"❌ 错误：在 {top_path} 未找到拓扑文件。")
        return
    print(f"🚀 正在修正拓扑文件: {top_path} (模式: Amber14SB + SPC/E)...")
    try:
        # 读取原始拓扑文件内容
        with open(top_path, 'r') as f:
            lines = f.readlines()
        # 2. 执行逻辑：插入 #include 语句
        new_lines = []
        for line in lines:
            new_lines.append(line)
            # 在包含 forcefield.itp 的行之后插入配体相关参数文件
            if "forcefield.itp" in line and not line.strip().startswith(";"):
                new_lines.append('#include "spce_atomtypes.itp"\n')
                new_lines.append('#include "ligand.itp"\n')
        # 3. 执行逻辑：清理并更新 [ molecules ] 部分 [cite: 22, 23]
        # 删除所有包含 unminimized-gas 的行 [cite: 22]
        filtered_lines = [l for l in new_lines if "unminimized-gas" not in l]
        # 确保文件末尾添加唯一的配体条目 [cite: 23]
        if filtered_lines and not filtered_lines[-1].endswith("\n"):
            filtered_lines[-1] += "\n"
        filtered_lines.append("unminimized-gas     1\n")
        # 4. 写回文件
        with open(top_path, 'w') as f:
            f.writelines(filtered_lines)
        print(f"✅ 修正成功！'change_topol_a14se' 已完成任务。")
    except Exception as e:
        print(f"❌ 修正过程中出现异常: {e}")
if __name__ == "__main__":
    run_change_topol()