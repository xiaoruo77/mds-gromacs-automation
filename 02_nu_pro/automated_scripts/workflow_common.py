#!/usr/bin/env python3
"""Shared I/O, validation, logging and resume helpers for nu_pro stages."""

from __future__ import annotations

import json
import os
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path


AUTO_DIR = Path(__file__).resolve().parent
FAMILY_DIR = AUTO_DIR.parent
CODE_DIR = FAMILY_DIR.parent
TOOL_DIR = CODE_DIR / "00_tool_file"
DEFAULT_FF_REPO = TOOL_DIR / "force_field"
DEFAULT_GMX = Path("/usr/local/gromacs/bin/gmx")
DEFAULT_PDBFIXER_PYTHON = (
    Path.home()
    / "02_download_apps/05_program_apps/01_miniconda/envs/pdbfixer/bin/python"
)


def normalize_number(value):
    return value.strip().replace("。", ".").replace("，", ".")


def parse_txt(path):
    cfg = {}
    for raw in path.read_text(encoding="utf-8-sig").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        cfg[key.strip()] = value.strip()
    return cfg


def linux_path(raw, base=None):
    value = str(raw).strip().strip("\"'")
    if not value:
        return base.resolve() if base else Path.cwd().resolve()
    value = value.replace("\\", "/")
    match = re.match(r"^//wsl\.localhost/[^/]+(/.*)$", value, re.I)
    if match:
        return Path(match.group(1)).resolve()
    match = re.match(r"^([A-Za-z]):/(.*)$", value)
    if match:
        return Path(f"/mnt/{match.group(1).lower()}/{match.group(2)}").resolve()
    path = Path(value).expanduser()
    return (base / path).resolve() if base and not path.is_absolute() else path.resolve()


def project_from_config(config_path):
    config_path = config_path.resolve()
    cfg = parse_txt(config_path)
    target = linux_path(cfg.get("target_path", ""), config_path.parent)
    name = cfg.get("project_name", "").strip()
    if not name or name in {".", ".."} or "/" in name or "\\" in name:
        raise SystemExit("project_name 必须是一个不含路径分隔符的非空文件夹名。")
    return target / name


def load_project(project):
    project = Path(project).resolve()
    settings = project / "setting_file.json"
    if not settings.is_file():
        raise SystemExit(f"没有找到 02_nu_pro 项目配置：{settings}")
    cfg = json.loads(settings.read_text(encoding="utf-8"))
    if cfg.get("_workflow") != "gromacs_protein_nucleic_v2":
        raise SystemExit(f"项目不是 02_nu_pro V2 创建的：{project}")
    return project, cfg


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def as_bool(cfg, key, default=True):
    raw = cfg.get(key, "").strip().lower()
    if not raw:
        return default
    if raw in {"1", "true", "t", "yes", "y", "是", "开", "开启", "自动", "auto"}:
        return True
    if raw in {"0", "false", "f", "no", "n", "否", "关", "关闭", "cpu"}:
        return False
    raise SystemExit(f"{key} 只能填写 T/F、是/否、开/关或 auto/cpu，当前为 {raw!r}")


def positive_int(cfg, key, default=None, allow_blank=False):
    raw = cfg.get(key, "").strip()
    if not raw:
        if allow_blank:
            return None
        if default is not None:
            return int(default)
    try:
        value = int(raw)
    except ValueError as exc:
        raise SystemExit(f"{key} 必须是正整数，当前为 {raw!r}") from exc
    if value < 1:
        raise SystemExit(f"{key} 必须 >= 1，当前为 {value}")
    return value


def positive_float(cfg, key, default=None, allow_blank=False):
    raw = normalize_number(cfg.get(key, ""))
    if not raw:
        if allow_blank:
            return None
        if default is not None:
            return float(default)
    try:
        value = float(raw)
    except ValueError as exc:
        raise SystemExit(f"{key} 必须是正数，当前为 {raw!r}") from exc
    if value <= 0:
        raise SystemExit(f"{key} 必须 > 0，当前为 {value}")
    return value


def nonnegative_float(cfg, key, default=0.0):
    raw = normalize_number(cfg.get(key, ""))
    try:
        value = float(raw) if raw else float(default)
    except ValueError as exc:
        raise SystemExit(f"{key} 必须是非负数，当前为 {raw!r}") from exc
    if value < 0:
        raise SystemExit(f"{key} 必须 >= 0，当前为 {value}")
    return value


def gmx_binary(cfg):
    configured = cfg.get("gmx_path", "").strip()
    candidates = [linux_path(configured)] if configured else []
    candidates.append(DEFAULT_GMX)
    found = shutil.which("gmx")
    if found:
        candidates.append(Path(found))
    for candidate in candidates:
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return candidate
    raise SystemExit("找不到 GROMACS；请填写 gmx_path。")


def pdbfixer_python(cfg):
    raw = cfg.get("pdbfixer_python", "").strip()
    path = linux_path(raw) if raw else DEFAULT_PDBFIXER_PYTHON
    if not path.is_file():
        raise SystemExit(f"找不到 PDBFixer Python：{path}")
    return path


def work_dirs(project, work_id):
    work = project / f"work_{work_id}"
    return {
        "work": work,
        "processed": work / "1_processed_done",
        "final": work / "2_final_input",
        "core": work / "3_core_file",
        "output": work / "4_output",
        "tackle": work / "5_tackle_output",
        "binding": work / "6_binding_energy",
    }


def marker(project, work_id, stage):
    scope = "common" if work_id is None else f"work_{work_id}"
    return project / ".workflow" / scope / f"{stage}.done"


def is_done(project, work_id, stage, required=()):
    return marker(project, work_id, stage).is_file() and all(Path(item).exists() for item in required)


def mark_done(project, work_id, stage, details=None):
    write_json(marker(project, work_id, stage), details or {"status": "completed"})


def split_extra(cfg, key):
    raw = cfg.get(key, "").strip()
    return shlex.split(raw) if raw else []


def run_live(command, cwd, log_path, input_text=None):
    command = [str(item) for item in command]
    print(f"\n[EXEC] {Path(command[0]).name} {' '.join(command[1:])}", flush=True)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env.pop("GMXLIB", None)
    env["GMX_MAXBACKUP"] = "-1"
    process = subprocess.Popen(
        command,
        cwd=str(cwd),
        env=env,
        stdin=subprocess.PIPE if input_text is not None else None,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=False,
        bufsize=0,
    )
    if input_text is not None:
        process.stdin.write(input_text.encode("utf-8"))
        process.stdin.close()
    captured = bytearray()
    terminal = getattr(sys.stdout, "buffer", None)
    with log_path.open("wb") as log:
        while True:
            chunk = os.read(process.stdout.fileno(), 4096)
            if not chunk:
                break
            captured.extend(chunk)
            log.write(chunk)
            log.flush()
            if terminal is not None:
                terminal.write(chunk)
                terminal.flush()
            else:
                sys.stdout.write(chunk.decode("utf-8", errors="replace"))
                sys.stdout.flush()
    code = process.wait()
    if code:
        raise subprocess.CalledProcessError(code, command)
    return captured.decode("utf-8", errors="replace")


def grompp_command(cfg, stage, mdp, coordinate, output, topology="topol.top", index="index.ndx"):
    command = [
        gmx_binary(cfg), "grompp",
        "-f", mdp, "-c", coordinate, "-p", topology, "-n", index, "-o", output,
        "-po", f"{stage}_expanded.mdp",
    ]
    maxwarn = int(cfg.get("grompp_maxwarn", "0") or "0")
    if maxwarn < 0:
        raise SystemExit("grompp_maxwarn 不能是负数。")
    if maxwarn:
        command += ["-maxwarn", str(maxwarn)]
    command += split_extra(cfg, f"{stage}_extra_grompp_args")
    return command


def mdrun_command(cfg, stage, dynamical):
    command = [
        gmx_binary(cfg), "mdrun", "-v", "-deffnm", stage,
        "-ntmpi", str(positive_int(cfg, "hw_mpi", 1)),
        "-ntomp", str(positive_int(cfg, "hw_threads", 8)),
        "-pin", cfg.get("pinning", "on").strip() or "on",
    ]
    gpu_mode = cfg.get("gpu_mode", cfg.get("gpu", "auto")).strip().lower()
    gpu_enabled = gpu_mode not in {"cpu", "off", "关闭", "否", "f", "false"}
    if gpu_enabled:
        command += (
            ["-nb", "gpu", "-pme", "gpu", "-bonded", "gpu"]
            if dynamical
            else ["-nb", "gpu"]
        )
    command += split_extra(cfg, f"{stage}_extra_mdrun_args")
    return command


def parse_mdp(text):
    values = {}
    for raw in text.splitlines():
        body = raw.split(";", 1)[0]
        if "=" in body:
            key, value = body.split("=", 1)
            values[key.strip().lower().replace("_", "-")] = value.strip()
    return values


def patch_mdp(text, updates):
    normalized = {key.lower().replace("_", "-"): str(value) for key, value in updates.items()}
    seen = set()
    output = []
    for raw in text.splitlines():
        body = raw.split(";", 1)[0]
        if "=" in body:
            key = body.split("=", 1)[0].strip()
            normalized_key = key.lower().replace("_", "-")
            if normalized_key in normalized:
                output.append(
                    f"{key:<24} = {normalized[normalized_key]} "
                    "; 由 02_nu_pro 按 TXT 参数写入"
                )
                seen.add(normalized_key)
                continue
        output.append(raw)
    for key, value in normalized.items():
        if key not in seen:
            output.append(f"{key:<24} = {value}")
    return "\n".join(output).rstrip() + "\n"


def template_for_stage(cfg, stage):
    mode = cfg.get(f"{stage}_mdp_mode", cfg.get("mdp_mode", "generate")).strip().lower()
    mode = {"生成": "generate", "自动": "generate", "模板": "template"}.get(mode, mode)
    if mode in {"generate", "generated", "auto"}:
        return None
    if mode != "template":
        raise SystemExit(f"{stage}_mdp_mode 只能是 generate/生成 或 template/模板。")
    raw_path = cfg.get(f"{stage}_mdp_path", "").strip()
    repo = linux_path(raw_path) if raw_path else TOOL_DIR / f"{stage}_mdp"
    files = sorted(repo.glob("*.mdp"))
    if not files:
        raise SystemExit(f"{stage.upper()} MDP 仓库为空：{repo}")
    name = cfg.get(f"{stage}_mdp_name", "").strip()
    if name:
        candidate = repo / name
        if not candidate.is_file():
            raise SystemExit(f"找不到 {stage.upper()} MDP 模板：{candidate}")
        return candidate
    index = positive_int(cfg, f"{stage}_mdp_idx", 1)
    if index > len(files):
        raise SystemExit(f"{stage}_mdp_idx={index} 超出仓库范围 1..{len(files)}")
    return files[index - 1]


def materialize_mdp(cfg, stage, generated_text, output_path, updates):
    template = template_for_stage(cfg, stage)
    text = template.read_text(encoding="utf-8") if template else generated_text
    text = patch_mdp(text, updates)
    output_path.write_text(text, encoding="utf-8")
    parsed = parse_mdp(text)
    if "integrator" not in parsed or "nsteps" not in parsed:
        raise SystemExit(f"{output_path} 缺少 integrator 或 nsteps。")
    print(
        f"MDP ready: {output_path.name} "
        f"(source={'generated' if template is None else template}, "
        f"integrator={parsed['integrator']}, nsteps={parsed['nsteps']})"
    )
    return parsed


def dynamics_common(cfg):
    dt = positive_float(cfg, "dt_ps", 0.002)
    return f"""integrator              = md
dt                      = {dt:g}
continuation            = yes
constraint_algorithm    = lincs
constraints             = {cfg.get('constraints', 'h-bonds') or 'h-bonds'}
lincs_iter              = {positive_int(cfg, 'lincs_iter', 1)}
lincs_order             = {positive_int(cfg, 'lincs_order', 4)}
cutoff-scheme           = Verlet
nstlist                 = {positive_int(cfg, 'nstlist', 20)}
rlist                   = {positive_float(cfg, 'rlist_nm', 1.0):g}
coulombtype             = {cfg.get('coulombtype', 'PME') or 'PME'}
rcoulomb                = {positive_float(cfg, 'rcoulomb_nm', 1.0):g}
vdwtype                 = {cfg.get('vdwtype', 'cutoff') or 'cutoff'}
rvdw                    = {positive_float(cfg, 'rvdw_nm', 1.0):g}
DispCorr                = {cfg.get('dispersion_correction', 'EnerPres') or 'EnerPres'}
pbc                     = xyz
"""


def coupling_block(cfg, pressure):
    temperature = positive_float(cfg, "temperature_k", 300.0)
    solute = cfg.get("solute_group_name", "Protein_Nucleic").strip() or "Protein_Nucleic"
    block = f"""tcoupl                  = {cfg.get('thermostat', 'v-rescale') or 'v-rescale'}
tc-grps                 = {solute} Water_and_ions
tau_t                   = {positive_float(cfg, 'tau_t_ps', 1.0):g} {positive_float(cfg, 'tau_t_ps', 1.0):g}
ref_t                   = {temperature:g} {temperature:g}
"""
    if not pressure:
        return block + "pcoupl                  = no\n"
    return block + f"""pcoupl                  = {cfg.get('barostat', 'C-rescale') or 'C-rescale'}
pcoupltype              = {cfg.get('pcoupltype', 'isotropic') or 'isotropic'}
tau_p                   = {positive_float(cfg, 'tau_p_ps', 5.0):g}
ref_p                   = {positive_float(cfg, 'pressure_bar', 1.0):g}
compressibility         = {cfg.get('compressibility', '4.5e-5') or '4.5e-5'}
"""


def output_block(cfg):
    return f"""nstxout-compressed      = {positive_int(cfg, 'trajectory_stride_steps', 500)}
nstenergy               = {positive_int(cfg, 'energy_stride_steps', 500)}
nstlog                  = {positive_int(cfg, 'log_stride_steps', 500)}
"""
