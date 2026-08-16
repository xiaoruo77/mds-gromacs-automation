# 从零开始跑一次 GROMACS MD

这份文档回答一个新用户最常见的问题：**光有这套代码，能不能直接跑 MD？**

答案：不能“零依赖直接跑”。你需要先安装 GROMACS，并准备自己的输入文件和力场文件。代码本身已经能自动完成大部分流程。

## 1. 这个仓库包含什么

包含：

- GROMACS 自动化脚本
- `.mdp` 参数模板
- 配置示例和说明
- 输出分析脚本

不包含：

- GROMACS 软件本身
- GROMACS 力场文件
- 你的输入 PDB 文件
- 生成的轨迹、拓扑等实验数据

## 2. 安装 GROMACS 和 Python

需要：

```bash
gmx --version
python3 --version
```

如果 `gmx` 不在 `PATH` 中，请在配置文件的 `gmx_path` 中填写绝对路径。

## 3. 准备力场

脚本默认可能从 `00_tool_file/force_field` 选择力场。这个目录在公开仓库中是空的。

你需要把本地 GROMACS 的 `.ff` 目录放进去，例如：

```text
00_tool_file/force_field/
├── amber14sb.ff/
├── amber19sb.ff/
└── ...
```

也可以在配置文件中设置：

```text
ff_warehouse = T
ff_path = /path/to/your/force_field_repo
```

## 4. 准备输入文件

准备一个输入目录，里面至少包含：

```text
complex.pdb
ligand.pdb
receptor.pdb
```

如果是 GLYCAM 多糖体系，还要准备 GLYCAM-Web 构建目录。

## 5. 复制并修改示例配置

```bash
cp examples/example_protein_ligand.txt my_config.txt
```

修改：

```text
raw_path = /path/to/input_files
glycam_files = /path/to/glycam_build_directory
target_path = /path/to/output_root
project_name = my_project
auto_file_win = /path/to/MDS_code/2026_8_16_gromacs/01_poly_pro
gmx_path =
```

## 6. 先跑预平衡

```bash
cd /path/to/MDS_code/2026_8_16_gromacs

python3 01_poly_pro/group_scripts/prepare_pressh.py my_config.txt
```

如果成功，会看到类似 `[ALL DONE]`，并生成：

```text
/path/to/output_root/my_project/work_1/
```

## 7. 再跑正式 MD

先把 `my_config.txt` 中：

```text
md_time_ns = 0.002
begin_md = 1
```

然后运行：

```bash
python3 01_poly_pro/group_scripts/ful_md.py my_config.txt
```

## 8. 检查结果

正式 MD 结果通常位于：

```text
my_project/work_1/4_output/
```

常见文件：

```text
md.tpr
md.log
md.xtc
md.gro
md.edr
```

## 9. 常见问题

### 找不到 `gmx`

在配置文件中填写：

```text
gmx_path = /绝对路径/gmx
```

### 找不到力场

确认：

```text
00_tool_file/force_field/amber14sb.ff/
```

存在，或 `ff_path` 指向正确目录。

### 索引组名不匹配

先运行：

```bash
python3 01_poly_pro/automated_scripts/protein_ligand.py
python3 01_poly_pro/automated_scripts/make_ndx.py
```

再检查 `work_1/3_core_file/index.ndx` 中是否包含 `protein_ligand` 和 `Water_and_ions`。
