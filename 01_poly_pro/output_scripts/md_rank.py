#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
AutoDock / AutoDock-GPU 结果提取与排序脚本
文件名必须为: md_rank.py
功能：修复 XML 路径检索 Bug，完美对接 AutoDock-GPU 的 <rmsd_table> 节点。
      自动处理当前目录下的 .xml 或 .dlg 文件，生成原始版与结合能排序版（越低越靠前）。
"""

import os
import re
import xml.etree.ElementTree as ET


def parse_xml_for_md(file_path):
    """
    精确解析 .xml 文件中的 <rmsd_table> 节点，获取完整的打分和 RMSD 数据
    """
    file_name = os.path.basename(file_path)
    extracted_data = []

    try:
        tree = ET.parse(file_path)
        root = tree.getroot()

        # 精准定位存储打分表的 rmsd_table 节点
        rmsd_table = root.find('.//rmsd_table')
        if rmsd_table is not None:
            for run_node in rmsd_table.findall('run'):
                rank = run_node.get('rank')
                sub_rank = run_node.get('sub_rank')
                run_no = run_node.get('run')
                binding_energy = run_node.get('binding_energy')
                cluster_rmsd = run_node.get('cluster_rmsd')
                reference_rmsd = run_node.get('reference_rmsd')

                if all([rank, sub_rank, run_no, binding_energy]):
                    extracted_data.append([
                        file_name, int(rank), int(sub_rank), int(run_no),
                        float(binding_energy), float(cluster_rmsd or 0.0), float(reference_rmsd or 0.0)
                    ])

        # 容灾兜底：若无 rmsd_table，则读取平铺 runs 节点
        if not extracted_data:
            runs_node = root.find('.//runs')
            if runs_node is not None:
                for run_node in runs_node.findall('run'):
                    run_no = run_node.get('id')
                    be_node = run_node.find('free_NRG_binding')
                    if run_no and be_node is not None and be_node.text is not None:
                        extracted_data.append([
                            file_name, 1, 1, int(run_no), float(be_node.text.strip()), 0.0, 0.0
                        ])
    except Exception as e:
        print(f"[-] XML 解析器读取文件 {file_name} 失败: {e}")

    return extracted_data


def parse_dlg_for_md(file_path):
    """
    传统的 .dlg 正则表达式解析器（备用降级方案）
    """
    file_name = os.path.basename(file_path)
    extracted_data = []
    ranking_pattern = re.compile(r'^\s*(\d+)\s+(\d+)\s+(\d+)\s+([-+]?\d+\.\d+)\s+(\d+\.\d+)\s+(\d+\.\d+)\s+RANKING')

    try:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            for line in f:
                match = ranking_pattern.match(line)
                if match:
                    rank, sub_rank, run, binding_energy, cluster_rmsd, reference_rmsd = match.groups()
                    extracted_data.append([
                        file_name, int(rank), int(sub_rank), int(run), float(binding_energy), float(cluster_rmsd),
                        float(reference_rmsd)
                    ])
    except Exception as e:
        print(f"[-] DLG 解析器读取文件 {file_name} 失败: {e}")

    return extracted_data


def write_csv(file_path, headers, data):
    try:
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(",".join(headers) + "\n")
            for row in data:
                f.write(",".join(map(str, row)) + "\n")
        print(f"[+] 已生成 CSV 格式数据：{file_path}")
    except Exception as e:
        print(f"[-] 写入 {file_path} 失败: {e}")


def write_txt(file_path, headers, data):
    try:
        with open(file_path, 'w', encoding='utf-8') as f:
            fmt_str = "{:<30} {:<6} {:<9} {:<8} {:<25} {:<13} {:<14}\n"
            f.write(fmt_str.format(*headers))
            f.write("-" * 110 + "\n")
            for row in data:
                f.write(fmt_str.format(*row))
        print(f"[+] 已生成文本对齐数据：{file_path}")
    except Exception as e:
        print(f"[-] 写入 {file_path} 失败: {e}")


def main():
    current_dir = os.getcwd()

    xml_files = [f for f in os.listdir(current_dir) if f.lower().endswith('.xml')]
    dlg_files = [f for f in os.listdir(current_dir) if f.lower().endswith('.dlg')]

    headers = ["File_Name", "Rank", "Sub_Rank", "Run_No", "Binding_Energy(kcal/mol)", "Cluster_RMSD", "Reference_RMSD"]
    all_records = []

    if xml_files:
        print(f"[+] 检测到 {len(xml_files)} 个 .xml 结果文件，开启 XML 模式解析...")
        for xml_file in xml_files:
            file_path = os.path.join(current_dir, xml_file)
            data = parse_xml_for_md(file_path)
            all_records.extend(data)
            print(f"    -> {xml_file} : 已成功提取 {len(data)} 条构象打分")
    elif dlg_files:
        print(f"[+] 未检测到 .xml 文件，检测到 {len(dlg_files)} 个 .dlg 结果文件，降级至 DLG 模式解析...")
        for dlg_file in dlg_files:
            file_path = os.path.join(current_dir, dlg_file)
            data = parse_dlg_for_md(file_path)
            all_records.extend(data)
            print(f"    -> {dlg_file} : 已成功提取 {len(data)} 条构象打分")
    else:
        print("[-] 错误：当前目录下既没有 .xml 文件，也没有 .dlg 文件。")
        return

    if not all_records:
        print("[-] 未能在文件中找到任何有效的对接打分数据，请确认文件是否损坏或对接未跑完。")
        return

    # 1. 输出原始堆叠版
    print("\n[+] 正在导出原始版本数据...")
    write_csv("md_rank.csv", headers, all_records)
    write_txt("md_rank.txt", headers, all_records)

    # 2. 输出全局排序版（结合能最低/最负 靠前）
    print("\n[+] 正在按照结合能进行全局升序排序（数值越低越靠前）...")
    sorted_records = sorted(all_records, key=lambda x: x[4])

    write_csv("md_rank_sorted.csv", headers, sorted_records)
    write_txt("md_rank_sorted.txt", headers, sorted_records)

    print("\n[+] 全部任务完成！")


if __name__ == "__main__":
    main()