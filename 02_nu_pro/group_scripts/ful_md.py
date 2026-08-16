#!/usr/bin/env python3
"""Prepare all copy_num works, then run MD for work_1..work_begin_md."""

import argparse
import os
import subprocess
import sys
from pathlib import Path


sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
FAMILY = HERE.parent
AUTO = FAMILY / "automated_scripts"
sys.path.insert(0, str(AUTO))
sys.path.insert(0, str(HERE))

from prepare_pressh import prepare  # noqa: E402
from workflow_common import load_project, positive_int  # noqa: E402


def execute(script, project, work_id):
    print(f"\n{'=' * 18} {script} {'=' * 18}", flush=True)
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    subprocess.run(
        [sys.executable, str(AUTO / script), str(project), str(work_id)],
        check=True,
        env=env,
    )


def main():
    parser = argparse.ArgumentParser(
        description="Protein-nucleic full workflow with resumable independent stages"
    )
    parser.add_argument("config_or_project", type=Path)
    args = parser.parse_args()
    target = args.config_or_project.resolve()
    if target.is_dir():
        _, pre_cfg = load_project(target)
        copy_num = positive_int(pre_cfg, "copy_num", 1)
        begin_md = positive_int(pre_cfg, "begin_md")
    else:
        from workflow_common import parse_txt
        pre_cfg = parse_txt(target)
        copy_num = positive_int(pre_cfg, "copy_num", 1)
        begin_md = positive_int(pre_cfg, "begin_md")
    if begin_md > copy_num:
        raise SystemExit(
            f"begin_md={begin_md} 不能大于 copy_num={copy_num}；"
            "copy_num 决定生成数量，begin_md 只决定跑 MD 的数量。"
        )
    project, cfg = prepare(target)
    for work_id in range(1, begin_md + 1):
        print(f"\n########## PRODUCTION MD work_{work_id} / {begin_md} ##########")
        execute("md_mdp_file.py", project, work_id)
        execute("md.py", project, work_id)
        execute("file_tidy.py", project, work_id)
    print(
        f"\n[ALL DONE] prepared {copy_num} work(s); "
        f"production MD completed for {begin_md} work(s)"
    )
    print(f"Project: {project}")


if __name__ == "__main__":
    main()
