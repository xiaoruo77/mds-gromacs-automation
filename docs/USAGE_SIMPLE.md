# 快速使用说明：两个总控脚本

这个仓库里，普通用户只需要掌握两个总控脚本：

- `prepare_pressh.py`：准备体系并完成 EM、NVT、NPT。
- `ful_md.py`：完整流程，额外执行正式 MD。

## 1. 运行前准备

建议在 WSL 或 Linux 终端运行。需要：

- Python 3
- GROMACS，`gmx` 可在 `PATH` 中，或在配置中写 `gmx_path`
- 蛋白质/配体、GLYCAM 或蛋白质/核酸相关输入文件

## 2. 目录说明

### 蛋白–配体/多糖流程

```text
01_poly_pro/
├── group_scripts/
│   ├── prepare_pressh.py
│   └── ful_md.py
├── automated_scripts/
└── output_scripts/
```

### 蛋白–核酸流程

```text
02_nu_pro/
├── group_scripts/
│   ├── prepare_pressh.py
│   └── ful_md.py
└── automated_scripts/
```

## 3. 配置文件

复制模板后修改：

```bash
cp 00_tool_file/auto_setting/template.txt my_config.txt
```

关键字段至少包括：

```text
raw_path = /path/to/input_files
cp_pdb = complex.pdb
lp_pdb = ligand.pdb
rp_pdb = receptor.pdb
glycam_files = /path/to/glycam_build_directory
target_path = /path/to/output_root
project_name = my_project
copy_num = 3
auto_file_win = /path/to/MDS_code/2026_8_16_gromacs/01_poly_pro
```

核酸流程使用 `02_nu_pro/nu_pro_template.txt`。

## 4. 常用命令

### 只跑到预平衡结束

蛋白–配体/多糖：

```bash
cd /path/to/MDS_code/2026_8_16_gromacs

python3 01_poly_pro/group_scripts/prepare_pressh.py /path/to/my_config.txt
```

蛋白–核酸：

```bash
python3 02_nu_pro/group_scripts/prepare_pressh.py /path/to/my_config.txt
```

### 从结构准备一直跑到正式 MD

蛋白–配体/多糖：

```bash
python3 01_poly_pro/group_scripts/ful_md.py /path/to/my_config.txt
```

蛋白–核酸：

```bash
python3 02_nu_pro/group_scripts/ful_md.py /path/to/my_config.txt
```

### 中断后续跑已有项目

```bash
python3 01_poly_pro/group_scripts/ful_md.py /path/to/output_root/my_project
```

或：

```bash
python3 02_nu_pro/group_scripts/ful_md.py /path/to/output_root/my_project
```

## 5. `prepare_pressh` 和 `ful_md` 的区别

```text
prepare_pressh：
初始化 → 拓扑 → 盒子 → 溶剂化 → 加盐中和 → 索引 → EM → NVT → NPT

ful_md：
先执行 prepare_pressh 的全部内容，再执行生产 MD。
```

## 6. 关键参数

```text
copy_num = 3
begin_md = 1
md_time_ns = 10
```

含义：

- `copy_num`：生成并预平衡多少个 `work_N`。
- `begin_md`：其中前多少个 `work_N` 跑正式 MD。
- `md_time_ns`：非空时覆盖正式 MD 时长；留空时使用模板 `.mdp` 中的 `nsteps` 和 `dt`。

## 7. 结果位置

每个 `work_N`：

```text
work_N/
├── 0_start_files/
├── 1_processed_done/
├── 2_final_input/
├── 3_core_file/
├── 4_output/
├── 5_tackle_output/
└── 6_binding_energy/
```

正式 MD 结果通常位于 `work_N/4_output/`。
