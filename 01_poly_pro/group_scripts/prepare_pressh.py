import os
import sys
import subprocess
import shutil

COMBIO_ENV_PATH = os.path.expanduser("~/02_download_apps/05_program_apps/01_miniconda/envs/combio")
COMBIO_PYTHON = os.path.join(COMBIO_ENV_PATH, "bin", "python")

def ensure_combio_environment():
    """Re-run this controller under the combio conda environment when available."""
    if not os.path.exists(COMBIO_PYTHON):
        print(f"WARNING: combio Python not found: {COMBIO_PYTHON}; continuing with current environment.")
        return
    current = os.path.realpath(sys.executable)
    target = os.path.realpath(COMBIO_PYTHON)
    os.environ["CONDA_DEFAULT_ENV"] = "combio"
    os.environ["CONDA_PREFIX"] = COMBIO_ENV_PATH
    os.environ["PATH"] = os.path.join(COMBIO_ENV_PATH, "bin") + os.pathsep + os.environ.get("PATH", "")
    if current != target:
        print(f"Switching to combio environment: {COMBIO_PYTHON}")
        os.execv(COMBIO_PYTHON, [COMBIO_PYTHON] + sys.argv)

def get_ligand_topol_script(cfg):
    method = cfg.get("ligand_topol_method", cfg.get("ligand_topology_method", "acpype")).strip().lower()
    aliases = {
        "": "acpype",
        "acpype": "acpype",
        "ambertool": "ambertool",
        "ambertools": "ambertool",
        "parmed": "ambertool",
        "tleap": "tleap",
    }
    method = aliases.get(method)
    if not method:
        print("ERROR: ligand_topol_method must be one of: acpype / ambertool / parmed / tleap.")
        sys.exit(1)
    scripts = {
        "acpype": "ligand_topol.py",
        "ambertool": "ligand_topol_ambertool.py",
        "tleap": "ligand_topol_tleap.py",
    }
    script = scripts[method]
    print(f"Ligand topology method: {method} -> {script}")
    return script

def format_path(p):
    """兼容转换 Windows UNC 路径及挂载盘路径为 WSL 绝对路径"""
    if not p or p.strip() == "": return ""
    p = p.replace('\\', '/').strip(' "\'')
    
    # 针对 \\wsl.localhost\DISTRO 类型的路径进行截断与重组
    if p.startswith('//wsl.localhost/'):
        parts = p.split('/')
        # parts 拆分结构为: ['', '', 'wsl.localhost', '发行版名称', 'home', ...]
        if len(parts) > 4:
            p = '/' + '/'.join(parts[4:])
    # 兼容传统 Windows 盘符并转至挂载点 (例如 D:\ 转换为 /mnt/d/)
    elif len(p) > 1 and p[1] == ':':
        drive = p[0].lower()
        p = f"/mnt/{drive}{p[2:]}"
        
    return os.path.abspath(p)

def read_config(file_path):
    """解析配置"""
    config = {}
    if not os.path.exists(file_path):
        print(f"❌ 找不到配置文件: {file_path}")
        sys.exit(1)
    with open(file_path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.split('#')[0].strip()
            if not line or '=' not in line: continue
            key, val = line.split('=', 1)
            config[key.strip()] = val.strip()
    return config

def get_id_by_name(warehouse_path, target_name, suffix=""):
    """在仓库中自动搜索文件并返回序号"""
    if not warehouse_path or not os.path.exists(warehouse_path): return "1"
    items = sorted([d for d in os.listdir(warehouse_path)
                    if d.endswith(suffix) and (os.path.isdir(os.path.join(warehouse_path, d)) or d.endswith(suffix))])
    full_target = target_name if target_name.endswith(suffix) else target_name + suffix
    try:
        return str(items.index(full_target) + 1)
    except ValueError:
        return "1"

def interactive_picker(target_dir, suffix="", title="文件"):
    """交互式选择器：列出目录下的内容供用户选择"""
    target_dir = format_path(target_dir)
    if not os.path.exists(target_dir):
        print(f"❌ 路径不存在: {target_dir}")
        sys.exit(1)

    if suffix == "DIR":
        items = sorted([d for d in os.listdir(target_dir) if os.path.isdir(os.path.join(target_dir, d))])
    else:
        items = sorted([f for f in os.listdir(target_dir) if f.endswith(suffix)])

    if not items:
        print(f"⚠️ 在 {target_dir} 下没发现可供选择的 {title}。")
        sys.exit(1)

    print(f"\n📂 请选择 {title} (当前路径: {target_dir}):")
    for i, item in enumerate(items, 1):
        print(f"  [{i}] {item}")

    try:
        choice = input(f"\n👉 请输入序号 (直接回车退出): ").strip()
        if not choice: sys.exit(0)
        idx = int(choice) - 1
        if 0 <= idx < len(items):
            return os.path.join(target_dir, items[idx])
        else:
            print("❌ 序号超出范围")
            sys.exit(1)
    except ValueError:
        print("❌ 输入无效")
        sys.exit(1)

def main():
    ensure_combio_environment()
    # --- 启动逻辑判定 ---
    config_file = ""
    controller_root = os.path.realpath(os.path.dirname(os.path.dirname(__file__)))
    default_warehouse = os.path.join(
        os.path.dirname(controller_root), "00_tool_file", "auto_setting"
    )

    if len(sys.argv) == 1:
        # 模式 3: 仓库模式
        print("🌟 进入米奈配置仓库...")
        selected_folder = interactive_picker(default_warehouse, "DIR", "配置文件夹")
        config_file = interactive_picker(selected_folder, ".txt", "配置文件")
    else:
        path_arg = sys.argv[1]
        if os.path.isfile(path_arg):
            # 模式 1: 直达模式
            config_file = path_arg
        elif os.path.isdir(path_arg):
            # 模式 2: 文件夹浏览模式
            config_file = interactive_picker(path_arg, ".txt", "配置文件")
        else:
            print(f"❌ 无法识别的路径: {path_arg}")
            sys.exit(1)

    # --- 开始执行 ---
    config_abs_path = os.path.abspath(config_file)
    config_filename = os.path.basename(config_abs_path)
    cfg = read_config(config_abs_path)

    # 路径解析已在 format_path 中自适应 WSL 处理逻辑
    configured_root = os.path.realpath(format_path(cfg['auto_file_win']))
    if configured_root != controller_root:
        raise SystemExit(
            "GROMACS configuration/engine mismatch detected before project creation.\n"
            f"  poprog controller library: {controller_root}\n"
            f"  config auto_file_win:      {configured_root}\n"
            "Use a GROMACS txt whose auto_file_win points to "
            "01_gromacs_code/01_poly_pro; do not pass an Amber txt to poprog."
        )
    scripts_dir = os.path.join(controller_root, "automated_scripts")
    tools_dir = os.path.join(os.path.dirname(controller_root), "00_tool_file")
    py_bin = sys.executable
    use_id = cfg.get('use_id', 'F').upper() == 'T'
    ligand_topol_script = get_ligand_topol_script(cfg)

    # 路径与序号决策
    is_ff_m = cfg.get('ff_warehouse', 'F').upper() == 'T'
    ff_repo_path = format_path(cfg.get('ff_path', '')) if is_ff_m else os.path.join(tools_dir, "force_field")
    ff_arg = ff_repo_path if is_ff_m else "ff_warehouse"
    f_id = cfg.get('ff_idx', '1') if use_id else get_id_by_name(ff_repo_path, cfg['ff_name'], ".ff")
    ff_directories = sorted(
        name
        for name in os.listdir(ff_repo_path)
        if name.endswith(".ff") and os.path.isdir(os.path.join(ff_repo_path, name))
    )
    try:
        selected_ff_dir = ff_directories[int(f_id) - 1]
    except (ValueError, IndexError):
        raise SystemExit(
            f"Force-field selection {f_id!r} is invalid for {ff_repo_path}"
        )
    selected_ff_name = selected_ff_dir[:-3]
    watermodels_path = os.path.join(
        ff_repo_path, selected_ff_dir, "watermodels.dat"
    )
    supported_waters = []
    if os.path.isfile(watermodels_path):
        with open(watermodels_path, "r", encoding="utf-8") as handle:
            supported_waters = [
                line.split()[0].lower()
                for line in handle
                if line.strip() and not line.lstrip().startswith(("#", ";"))
            ]
    if not supported_waters:
        raise SystemExit(
            f"No water models declared by {selected_ff_dir}: {watermodels_path}"
        )
    if use_id:
        try:
            selected_water = supported_waters[int(cfg.get("Water_idx", "1")) - 1]
        except (ValueError, IndexError):
            raise SystemExit(
                f"Water_idx is invalid for {selected_ff_dir}; "
                f"available: {', '.join(supported_waters)}"
            )
    else:
        selected_water = cfg.get("water_name", "").strip().lower()
        if selected_water not in supported_waters:
            raise SystemExit(
                f"Water model {selected_water!r} is not supported by "
                f"{selected_ff_dir}; available: {', '.join(supported_waters)}"
            )

    def get_stage_info(prefix, default_sub, default_arg):
        path_val = cfg.get(f'{prefix}_mdp_path', '').strip()
        is_custom = cfg.get('mdp_warehouse', 'F').upper() == 'T' and path_val != ""
        repo_p = format_path(path_val) if is_custom else os.path.join(tools_dir, default_sub)
        arg_p = repo_p if is_custom else default_arg
        idx = cfg.get(f'{prefix}_mdp_idx', '1') if use_id else get_id_by_name(repo_p, cfg[f'{prefix}_mdp_name'], ".mdp")
        return arg_p, idx

    em_arg, em_id = get_stage_info('em', 'em_mdp', 'em_warehouse')
    nvt_arg, nvt_id = get_stage_info('nvt', 'nvt_mdp', 'nvt_warehouse')
    npt_arg, npt_id = get_stage_info('npt', 'npt_mdp', 'npt_warehouse')
    md_arg, md_id = get_stage_info('md', 'md_mdp', 'md_warehouse')

    def run_step(name, args=[], input_str=None):
        script = os.path.join(scripts_dir, name)
        print(f"\n🚀 [EXEC] {name} {' '.join(args)}")
        try:
            subprocess.run([py_bin, script] + args, input=input_str, text=True, check=True)
        except subprocess.CalledProcessError:
            print(f"❌ {name} 失败，流程中断。")
            sys.exit(1)

    # 1. 初始化
    run_step("auto_inite.py",
             [f"{cfg['raw_path']}|{cfg['cp_pdb']}|{cfg['lp_pdb']}|{cfg['rp_pdb']}|{cfg['glycam_files']}|{cfg['target_path']}|{cfg['project_name']}|{cfg['copy_num']}"])

    # 2. 跳转与归档
    work_root = os.path.join(format_path(cfg['target_path']), cfg['project_name'])
    if not os.path.exists(work_root): sys.exit(1)
    os.chdir(work_root)
    shutil.copy2(config_abs_path, os.path.join(work_root, config_filename))

    # 3. 配置
    run_step("soft_find.py",
             input_str=f"{cfg['auto_file_win']}\n{cfg.get('gmx_path', '')}\n{cfg.get('acpype_path', '')}\n")
    run_step("gmx_hardsoft.py",
             input_str=f"{cfg['hw_mpi']}\n{cfg['hw_cores']}\n{cfg['hw_threads']}\n{cfg.get('cpu_model', '')}\n{cfg.get('gpu_model', '')}\n")
    run_step("em_mdp_file.py", [em_arg], input_str=f"{em_id}\n")
    run_step("nvt_mdp_file.py", [nvt_arg], input_str=f"{nvt_id}\n")
    run_step("npt_mdp_file.py", [npt_arg], input_str=f"{npt_id}\n")
    run_step("md_mdp_file.py", [md_arg], input_str=f"{md_id}\n")
    run_step("force_choose.py", [ff_arg], input_str=f"{f_id}\n")

    # 4. 建模
    run_step(
        "protein_topol.py",
        ["--forcefield", selected_ff_name, "--water", selected_water],
    )
    run_step(ligand_topol_script)
    run_step("complex_gro.py")
    run_step("change_topol_a14se.py")
    run_step("box_solv.py")
    run_step("add_ions.py")

    # 5. 索引
    ndx_n = cfg.get('ndx_name', '').strip()
    ndx_in = f"{ndx_n}\n" if ndx_n else "\n"
    if cfg.get('ndx_choose', 'F').upper() == 'F':
        run_step("protein_ligand.py", ["-ff"], input_str=f"\n{ndx_in}")
        run_step("make_ndx.py", ["-ff"], input_str=ndx_in)
    else:
        run_step("protein_ligand.py", input_str=f"{cfg['ndx_groups']}\n{ndx_in}")
        run_step("make_ndx.py", input_str=f"{cfg['ndx_groups']}\n{ndx_in}")

    # 6. 运行
    run_step("em.py", ["1"])
    run_step("nvt.py", ["1"])
    run_step("npt.py", ["1"])
    run_step("remove_file.py", ["-test"])

    num = int(cfg.get('copy_num', '1'))
    for i in range(2, num + 1):
        idx = str(i)
        run_step("em.py", [idx])
        run_step("nvt.py", [idx])
        run_step("npt.py", [idx])


    # 7. Sync clean final input files into each work_*/2_final_input
    run_step("file_tidy.py")
    print(f"\n🎉 [ALL DONE] 体系 {cfg['project_name']} 预平衡任务圆满收工！")

if __name__ == "__main__":
    main()
