import os
import subprocess
import shutil
import json
import sys

# 配置文件名
CONFIG_FILE = "setting_file.json"

def format_path(p):
    """兼容转换 Windows UNC 路径及挂载盘路径为 WSL 绝对路径"""
    if not p: return p
    p = p.replace('\\', '/').strip(' "\'')
    
    if p.startswith('//wsl.localhost/'):
        parts = p.split('/')
        if len(parts) > 4:
            p = '/' + '/'.join(parts[4:])
    elif len(p) > 1 and p[1] == ':':
        drive = p[0].lower()
        p = f"/mnt/{drive}{p[2:]}"
        
    return os.path.abspath(p)

def get_gmx_details(path):
    """获取 GROMACS 版本信息"""
    try:
        result = subprocess.run([path, "-version"], capture_output=True, text=True, timeout=5)
        output = result.stdout
        lines = output.split('\n')
        version_summary = next((l.strip() for l in lines if "GROMACS version" in l), "Unknown")
        return version_summary, output
    except Exception as e:
        return f"Error: {str(e)}", ""

def find_software():
    current_root = os.getcwd()
    print(f"🔍 米奈正在扫描环境，准备在 [{os.path.basename(current_root)}] 生成配置...")
    
    settings = {
        "gmx": {"path": "", "version": "", "full_info": ""},
        "acpype": {"path": "", "version": ""},
        "auto_paths": {
            "root": "",
            "scripts": "",
            "tools": ""
        }
    }

    # --- 1. 读取管道传入的自动化工具箱根目录 (auto_file_win) ---
    raw_auto_root = input().strip()
    root_path = format_path(raw_auto_root) if raw_auto_root else current_root

    # --- 2. 检测 GROMACS ---
    custom_gmx = input().strip()
    gmx_path = format_path(custom_gmx) if custom_gmx else shutil.which("gmx")
    if not gmx_path:
        possible_gpu_path = "/usr/local/gromacs_cuda/bin/gmx"
        if os.path.exists(possible_gpu_path):
            gmx_path = possible_gpu_path

    if gmx_path and os.path.exists(gmx_path):
        ver_sum, full_info = get_gmx_details(gmx_path)
        settings["gmx"]["path"] = gmx_path
        settings["gmx"]["version"] = ver_sum
        settings["gmx"]["full_info"] = full_info
        print(f"✅ GROMACS 配置成功！")

    # --- 3. 检测 acpype ---
    custom_acpype = input().strip()
    acpype_path = format_path(custom_acpype) if custom_acpype else shutil.which("acpype")
    if not acpype_path:
        env_bin_dir = os.path.dirname(sys.executable)
        possible_acpype = os.path.join(env_bin_dir, "acpype")
        if os.path.exists(possible_acpype):
            acpype_path = possible_acpype

    if acpype_path:
        print(f"✅ 自动发现 acpype: {acpype_path}")
        settings["acpype"]["path"] = acpype_path

    # --- 4. 配置自动化路径仓库 ---
    print("\n📂 --- 3. 配置自动化路径仓库 ---")
    settings["auto_paths"]["root"] = root_path
    settings["auto_paths"]["scripts"] = os.path.join(root_path, "automated_scripts")
    settings["auto_paths"]["tools"] = os.path.join(
        os.path.dirname(root_path), "00_tool_file"
    )

    print(f"✅ 根目录锚定为: {settings['auto_paths']['root']}")
    print(f"✅ 脚本库路径: {settings['auto_paths']['scripts']}")
    print(f"✅ 工具库路径: {settings['auto_paths']['tools']}")

    # --- 5. 写入配置文件 ---
    config_path = os.path.join(current_root, CONFIG_FILE)
    with open(config_path, "w", encoding="utf-8") as f:
        json.dump(settings, f, indent=4, ensure_ascii=False)

    print(f"\n💾 全局配置文件已存入: {config_path}")
    print(f"🎉 路径配置完成！")

if __name__ == "__main__":
    find_software()
