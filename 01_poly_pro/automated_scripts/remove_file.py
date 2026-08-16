import os
import sys
import shutil


def sync_work_data():
    # 1. 识别当前目录下的所有 work_ 文件夹
    all_dirs = [d for d in os.listdir('.') if d.startswith("work_") and os.path.isdir(d)]
    if "work_1" not in all_dirs:
        print("❌ 错误：未发现起始目录 work_1，请检查运行位置。")
        return

    # 确定目标目录（除了 work_1 以外的所有 work_n）
    target_works = sorted([d for d in all_dirs if d != "work_1"])
    if not target_works:
        print("⚠️ 未发现其他需要同步的 work_ 文件夹。")
        return

    # 2. 确定路径  [cite: 104-113, 1475-1476]
    source_1_dir = os.path.join("work_1", "1_processed_done")
    source_3_dir = os.path.join("work_1", "3_core_file")
    source_4_dir = os.path.join("work_1", "4_output")

    # 核心文件定义
    md_gro = os.path.join(source_4_dir, "md.gro")
    index_ndx = os.path.join(source_3_dir, "index.ndx")

    # 3. 参数检测
    is_test = len(sys.argv) > 1 and sys.argv[1] == "-test"

    # 逻辑判断：如果没有 -test 参数，则必须检查 md.gro 是否存在
    if not is_test:
        if not os.path.exists(md_gro):
            print(f"🛑 状态：work_1 尚未产出 md.gro。同步已取消。")
            return
        else:
            print(f"✅ 检测到 md.gro，正在从 work_1 同步最新成果...")
    else:
        print(f"🧪 进入 -test 模式：无视 md.gro，强制执行全量同步...")

    # 4. 执行同步逻辑
    print(f"📦 正在同步至: {', '.join(target_works)}")
    for target in target_works:
        # A. 同步 1_processed_done (全量覆盖)
        target_1_dir = os.path.join(target, "1_processed_done")
        if os.path.exists(target_1_dir):
            shutil.rmtree(target_1_dir)
        shutil.copytree(source_1_dir, target_1_dir)
        # B. 同步 3_core_file 中的 index.ndx
        target_3_dir = os.path.join(target, "3_core_file")
        if not os.path.exists(target_3_dir):
            os.makedirs(target_3_dir)
        if os.path.exists(index_ndx):
            shutil.copy2(index_ndx, os.path.join(target_3_dir, "index.ndx"))
            index_status = "成功"
        else:
            index_status = "未发现 index.ndx，跳过"
        print(f"  ✨ {target} 同步完毕 (1_processed_done 全覆盖, index.ndx {index_status})")
    print(f"\n🎉 报告小主人，全体系文件同步任务已精准完成！")
if __name__ == "__main__":
    sync_work_data()