# 每个脚本详细用法

本文件列出仓库中主要脚本的用途和调用方式。脚本路径以仓库根目录为基准。

## 通用约定

- 总控脚本会在体系项目根目录中生成 `setting_file.json`、`hardsoft.json` 和多个 `work_N`。
- 大多数 `automated_scripts` 脚本假定在项目根目录运行，或由 `group_scripts` 总控调用。
- `output_scripts` 通常需要在项目根目录运行。
- 路径同时兼容 Linux、WSL UNC 和 Windows 盘符写法。

## 一、蛋白–配体/多糖 GROMACS 流程

### `01_poly_pro/group_scripts/prepare_pressh.py`

运行完整预平衡流程：

```bash
python3 01_poly_pro/group_scripts/prepare_pressh.py 配置文件.txt
```

也可以不传参数，交互选择配置文件。

### `01_poly_pro/group_scripts/ful_md.py`

运行预平衡并继续正式 MD：

```bash
python3 01_poly_pro/group_scripts/ful_md.py 配置文件.txt
```

从已有项目续跑：

```bash
python3 01_poly_pro/group_scripts/ful_md.py /path/to/project
```

只检查计划而不真正运行：

```bash
python3 01_poly_pro/group_scripts/ful_md.py 配置文件.txt --dry-run
```

### `01_poly_pro/group_scripts/inter_auto.py`

旧版交互式总控。一般不建议直接使用。

```bash
python3 01_poly_pro/group_scripts/inter_auto.py
```

### `01_poly_pro/group_scripts/inter_pressh.py`

旧版交互式预平衡总控。一般不建议直接使用。

```bash
python3 01_poly_pro/group_scripts/inter_pressh.py
```

## 二、蛋白–配体/多糖 GROMACS 阶段脚本

### `01_poly_pro/automated_scripts/soft_find.py`

生成 `setting_file.json`，记录 GROMACS、acpype 和脚本库路径。

```bash
python3 01_poly_pro/automated_scripts/soft_find.py
```

### `01_poly_pro/automated_scripts/gmx_hardsoft.py`

生成 `hardsoft.json`，记录 CPU、GPU、MPI、线程数。

```bash
python3 01_poly_pro/automated_scripts/gmx_hardsoft.py
```

### `01_poly_pro/automated_scripts/auto_inite.py`

创建项目目录、`work_N` 和标准子目录，复制初始结构。

```bash
python3 01_poly_pro/automated_scripts/auto_inite.py --raw_path ... --cp ... --lp ... --rp ... --files ... --target_path ... --ln ... --cf 3
```

也可用管道模式：

```bash
python3 01_poly_pro/automated_scripts/auto_inite.py "raw_path|complex.pdb|ligand.pdb|receptor.pdb|glycam_files|target_path|project_name|3"
```

### `01_poly_pro/automated_scripts/force_choose.py`

从力场仓库选择并部署 `.ff` 目录。

```bash
python3 01_poly_pro/automated_scripts/force_choose.py
```

### `01_poly_pro/automated_scripts/em_mdp_file.py`

部署 EM 的 `.mdp` 模板到各 `work_N/3_core_file`。

```bash
python3 01_poly_pro/automated_scripts/em_mdp_file.py [em_warehouse 或路径]
```

### `01_poly_pro/automated_scripts/nvt_mdp_file.py`

部署 NVT 的 `.mdp` 模板，并修正 `tc-grps`。

```bash
python3 01_poly_pro/automated_scripts/nvt_mdp_file.py [nvt_warehouse 或路径]
```

### `01_poly_pro/automated_scripts/npt_mdp_file.py`

部署 NPT 的 `.mdp` 模板，并修正 `tc-grps`。

```bash
python3 01_poly_pro/automated_scripts/npt_mdp_file.py [npt_warehouse 或路径]
```

### `01_poly_pro/automated_scripts/md_mdp_file.py`

部署正式 MD 的 `.mdp` 模板，可读取 `md_time_ns` 改写 `nsteps`。

```bash
python3 01_poly_pro/automated_scripts/md_mdp_file.py [md_warehouse 或路径]
```

### `01_poly_pro/automated_scripts/protein_topol.py`

调用 `gmx pdb2gmx` 生成蛋白拓扑。

```bash
python3 01_poly_pro/automated_scripts/protein_topol.py --forcefield amber14sb --water tip3p
```

### `01_poly_pro/automated_scripts/ligand_topol.py`

使用 acpype 生成配体拓扑。

```bash
python3 01_poly_pro/automated_scripts/ligand_topol.py
```

### `01_poly_pro/automated_scripts/ligand_topol_ambertool.py`

使用 AmberTools/ParmEd 生成配体拓扑。

```bash
python3 01_poly_pro/automated_scripts/ligand_topol_ambertool.py
```

### `01_poly_pro/automated_scripts/ligand_topol_tleap.py`

先运行 tleap，再用 ParmEd 转换配体拓扑。

```bash
python3 01_poly_pro/automated_scripts/ligand_topol_tleap.py
```

### `01_poly_pro/automated_scripts/complex_gro.py`

合并蛋白和配体坐标。

```bash
python3 01_poly_pro/automated_scripts/complex_gro.py
```

### `01_poly_pro/automated_scripts/change_topol_a14se.py`

修正总拓扑，插入配体原子类型和拓扑文件。

```bash
python3 01_poly_pro/automated_scripts/change_topol_a14se.py
```

### `01_poly_pro/automated_scripts/box_solv.py`

建盒并加水。

```bash
python3 01_poly_pro/automated_scripts/box_solv.py
```

### `01_poly_pro/automated_scripts/add_ions.py`

加 0.15 M NaCl 并中和体系。

```bash
python3 01_poly_pro/automated_scripts/add_ions.py
```

### `01_poly_pro/automated_scripts/protein_ligand.py`

建立蛋白＋配体索引组。

```bash
python3 01_poly_pro/automated_scripts/protein_ligand.py
```

### `01_poly_pro/automated_scripts/make_ndx.py`

建立或补充索引组。

```bash
python3 01_poly_pro/automated_scripts/make_ndx.py
```

### `01_poly_pro/automated_scripts/em.py`

运行能量最小化。

```bash
python3 01_poly_pro/automated_scripts/em.py 1
```

### `01_poly_pro/automated_scripts/nvt.py`

运行 NVT 平衡。

```bash
python3 01_poly_pro/automated_scripts/nvt.py 1
```

### `01_poly_pro/automated_scripts/npt.py`

运行 NPT 平衡。

```bash
python3 01_poly_pro/automated_scripts/npt.py 1
```

### `01_poly_pro/automated_scripts/md.py`

运行正式 MD。

```bash
python3 01_poly_pro/automated_scripts/md.py 1
```

### `01_poly_pro/automated_scripts/continue_run.py`

检查未完成 work，并继续或调度 MD。

```bash
python3 01_poly_pro/automated_scripts/continue_run.py
python3 01_poly_pro/automated_scripts/continue_run.py -v
```

### `01_poly_pro/automated_scripts/remove_file.py`

把 `work_1` 的准备结果同步到其他 work。

```bash
python3 01_poly_pro/automated_scripts/remove_file.py
python3 01_poly_pro/automated_scripts/remove_file.py -test
```

### `01_poly_pro/automated_scripts/file_tidy.py`

整理最终输入到 `work_N/2_final_input`。

```bash
python3 01_poly_pro/automated_scripts/file_tidy.py
```

## 三、蛋白–配体/多糖 GROMACS 输出分析脚本

### `01_poly_pro/output_scripts/pbc.py`

处理周期性边界，生成 `md_cluster.xtc`、`md_whole.xtc`、`md_final.xtc`。

```bash
python3 01_poly_pro/output_scripts/pbc.py /path/to/project
python3 01_poly_pro/output_scripts/pbc.py /path/to/project -w 1
```

### `01_poly_pro/output_scripts/usual_data.py`

提取 RMSD、RMSF、SASA。

```bash
python3 01_poly_pro/output_scripts/usual_data.py /path/to/project
python3 01_poly_pro/output_scripts/usual_data.py /path/to/project -w 1
```

### `01_poly_pro/output_scripts/hbond_analysis.py`

运行 `gmx hbond-legacy`。

```bash
python3 01_poly_pro/output_scripts/hbond_analysis.py /path/to/project
python3 01_poly_pro/output_scripts/hbond_analysis.py /path/to/project -w 1
```

### `01_poly_pro/output_scripts/hbond_da.py`

解析氢键占有率、盐桥和关键距离。

```bash
python3 01_poly_pro/output_scripts/hbond_da.py /path/to/project
python3 01_poly_pro/output_scripts/hbond_da.py /path/to/project -w 1
```

### `01_poly_pro/output_scripts/real_distance.py`

提取前几名关键残基与配体的距离。

```bash
python3 01_poly_pro/output_scripts/real_distance.py /path/to/project
python3 01_poly_pro/output_scripts/real_distance.py /path/to/project -w 1
```

### `01_poly_pro/output_scripts/xvg_photo.py`

把 RMSD/RMSF/SASA 的 `.xvg` 画成 PNG。

```bash
python3 01_poly_pro/output_scripts/xvg_photo.py -l /path/to/project
```

### `01_poly_pro/output_scripts/md_rank.py`

解析 AutoDock XML/DLG 对接打分并排序。

```bash
cd /path/to/docking_result
python3 /path/to/2026_8_16_gromacs/01_poly_pro/output_scripts/md_rank.py
```

### 文件归档脚本

```bash
python3 01_poly_pro/output_scripts/choose_file.py -f keyword -o /path/to/output
python3 01_poly_pro/output_scripts/send_file.py -7 -l /path/to/output
python3 01_poly_pro/output_scripts/tiqu.py keyword -7 -o /path/to/output
python3 01_poly_pro/output_scripts/relay_back.py -l /path/to/archive
```

## 四、蛋白–核酸 GROMACS 流程

### `02_nu_pro/group_scripts/prepare_pressh.py`

```bash
python3 02_nu_pro/group_scripts/prepare_pressh.py 配置文件.txt
```

### `02_nu_pro/group_scripts/ful_md.py`

```bash
python3 02_nu_pro/group_scripts/ful_md.py 配置文件.txt
python3 02_nu_pro/group_scripts/ful_md.py /path/to/project
```

## 五、蛋白–核酸 GROMACS 阶段脚本

核酸流程的阶段脚本需要显式传入项目目录和 `work_id`：

```text
python3 02_nu_pro/automated_scripts/<脚本名>.py /path/to/project <work_id>
```

主要脚本：

- `auto_inite.py`：初始化项目目录。
- `soft_find.py`：记录 GROMACS 和 PDBFixer 环境。
- `structure_audit.py`：结构审计。
- `repair_structure.py`：补齐缺失重原子。
- `standardize_nucleic_termini.py`：处理核酸 5' 端。
- `force_choose.py`：选择和部署力场。
- `protein_nucleic_topol.py`：调用 `pdb2gmx` 生成复合物拓扑。
- `box.py`：建盒。
- `solvate.py`：加水。
- `ions_mdp_file.py`：生成 genion 前的短 `.mdp`。
- `add_ions.py`：加盐和中和。
- `make_ndx.py`：建立 `Protein_Nucleic` 和 `Water_and_ions` 索引组。
- `em_mdp_file.py` / `nvt_mdp_file.py` / `npt_mdp_file.py` / `md_mdp_file.py`：生成或分发 `.mdp`。
- `em.py` / `nvt.py` / `npt.py` / `md.py`：执行对应阶段。
- `file_tidy.py`：整理最终输入。

示例：

```bash
python3 02_nu_pro/automated_scripts/em.py /path/to/project 1
```

## 六、其他工具

### `00_tool_file/global_fuc/as_fuc.py`

向 `~/.zshrc` 注入 `as` 命令和脚本别名。

```bash
python3 00_tool_file/global_fuc/as_fuc.py
source ~/.zshrc
```
