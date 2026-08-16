from __future__ import annotations

import argparse
import fcntl
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path


CURRENT_DIR = Path(__file__).resolve().parent
AUTO_ROOT = CURRENT_DIR.parent


def format_path(value: str) -> str:
    value = value.replace("\\", "/").strip(" \"'")
    if len(value) > 1 and value[1] == ":":
        value = f"/mnt/{value[0].lower()}{value[2:]}"
    return os.path.abspath(value)


def read_config(path: Path) -> dict[str, str]:
    cfg: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        cfg[key.strip()] = value.strip()
    return cfg


def positive_begin_md(cfg: dict[str, str]) -> int:
    raw = cfg.get("begin_md", "").strip()
    if not raw:
        raise SystemExit(
            "begin_md is blank. Set begin_md to a positive integer, for example "
            "begin_md = 3, before running ful_md."
        )
    try:
        count = int(raw)
    except ValueError as exc:
        raise SystemExit(f"begin_md must be a positive integer, got: {raw!r}") from exc
    if count < 1:
        raise SystemExit(f"begin_md must be >= 1, got: {count}")
    return count


def positive_copy_num(cfg: dict[str, str]) -> int:
    raw = cfg.get("copy_num", "").strip()
    try:
        count = int(raw)
    except ValueError as exc:
        raise SystemExit(f"copy_num must be a positive integer, got: {raw!r}") from exc
    if count < 1:
        raise SystemExit(f"copy_num must be >= 1, got: {count}")
    return count


def discover_work_ids(project: Path) -> list[int]:
    ids = sorted(
        int(path.name.split("_", 1)[1])
        for path in project.glob("work_*")
        if path.is_dir()
        and path.name.split("_", 1)[1].isdigit()
        and (path / "3_core_file" / "npt.gro").is_file()
    )
    if not ids:
        raise SystemExit(
            f"No NPT-ready work_* directories found in project: {project}"
        )
    return ids


def saved_project_config(project: Path) -> dict[str, str]:
    for path in sorted(
        [*project.glob("*.txt"), *(project / ".workflow").glob("*.txt")]
    ):
        try:
            cfg = read_config(path)
        except OSError:
            continue
        if cfg.get("project_name") == project.name:
            return cfg
    return {}


def continuation_work_ids(project: Path) -> tuple[list[int], int | None]:
    ready_ids = discover_work_ids(project)
    cfg = saved_project_config(project)
    if not cfg or not cfg.get("begin_md", "").strip():
        return ready_ids, None
    count = positive_begin_md(cfg)
    copy_count = positive_copy_num(cfg)
    if count > copy_count:
        raise SystemExit(
            f"Saved begin_md ({count}) cannot exceed copy_num ({copy_count}) "
            f"in project {project}."
        )
    requested = list(range(1, count + 1))
    missing = [work_id for work_id in requested if work_id not in ready_ids]
    if missing:
        raise SystemExit(
            "The following begin_md work directories are not NPT-ready: "
            + ", ".join(f"work_{work_id}" for work_id in missing)
        )
    return requested, count


def run_production(project: Path, work_ids: list[int]) -> None:
    os.chdir(project)
    md_script = AUTO_ROOT / "automated_scripts" / "md.py"
    for work_id in work_ids:
        output = project / f"work_{work_id}" / "4_output" / "md.gro"
        if output.is_file() and output.stat().st_size > 0:
            print(f"[SKIP] work_{work_id}: validated MD already completed.")
            continue
        print(f"[EXEC/RESUME] Production MD: work_{work_id}", flush=True)
        subprocess.run([sys.executable, str(md_script), str(work_id)], check=True)
        if not output.is_file() or output.stat().st_size == 0:
            raise SystemExit(f"Production MD did not create a valid output: {output}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run GROMACS preparation and production MD for begin_md work directories."
    )
    parser.add_argument(
        "input",
        help="configuration .txt for a full PDB-to-MD run, or an existing project directory to continue after prepare_pressh",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="validate the configuration and print the plan without running GROMACS",
    )
    args = parser.parse_args()

    input_path = Path(format_path(args.input)).resolve()
    config_mode = input_path.is_file()
    if config_mode:
        config = input_path
        cfg = read_config(config)
        count = positive_begin_md(cfg)
        copy_count = positive_copy_num(cfg)
        if count > copy_count:
            raise SystemExit(
                f"begin_md ({count}) cannot exceed copy_num ({copy_count}). "
                "copy_num controls how many work directories are prepared; "
                "begin_md controls how many of them run production MD."
            )
        project = Path(format_path(cfg["target_path"])) / cfg["project_name"]
        work_ids = list(range(1, count + 1))
        print(
            f"GROMACS full workflow plan: prepare work_1 .. work_{copy_count} "
            f"(copy_num={copy_count}), then production MD only for "
            f"work_1 .. work_{count} (begin_md={count})"
        )
    elif input_path.is_dir():
        config = None
        cfg = {}
        project = input_path
        work_ids, saved_begin_md = continuation_work_ids(project)
        limit_note = (
            f" (saved begin_md={saved_begin_md})"
            if saved_begin_md is not None
            else ""
        )
        print(
            f"GROMACS continuation plan: reuse {project}, then start/resume production "
            f"MD for {', '.join(f'work_{x}' for x in work_ids)}{limit_note}"
        )
    else:
        raise SystemExit(f"Input is neither a config file nor a project directory: {input_path}")
    if args.dry_run:
        return

    lock_path = project.parent / f".{project.name}.ful_md.lock"
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    lock_handle = lock_path.open("a+", encoding="utf-8")
    try:
        fcntl.flock(lock_handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        raise SystemExit(f"Another ful_md process is already working on {project}")

    if config_mode:
        subprocess.run(
            [sys.executable, str(CURRENT_DIR / "prepare_pressh.py"), str(config)],
            check=True,
        )
        shutil.copy2(config, project / config.name)

    run_production(project, work_ids)

    status = {
        "engine": "gromacs",
        "project": project.name,
        "mode": "config" if config_mode else "directory_continue",
        "completed_work_ids": work_ids,
        "status": "completed",
        "completed_at": datetime.now().isoformat(timespec="seconds"),
    }
    (project / "ful_md.status.json").write_text(
        json.dumps(status, indent=2) + "\n", encoding="utf-8"
    )
    print(f"[ALL DONE] GROMACS full MD complete for {len(work_ids)} work directories.")


if __name__ == "__main__":
    main()
