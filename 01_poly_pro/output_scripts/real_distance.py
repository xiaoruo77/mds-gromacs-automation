import os
import sys
import subprocess
import re
import shutil


def format_path(p):
    if not p or p.strip() == "": return ""
    p = p.replace('“', '').replace('”', '').replace('"', '').replace("'", "").strip()
    p = p.replace('\\', '/')
    if len(p) > 1 and p[1] == ':':
        drive = p[0].lower()
        p = f"/mnt/{drive}{p[2:]}"
    return os.path.abspath(p)
def get_gro_atom_count(gro_path):
    if not os.path.exists(gro_path): return None
    try:
        with open(gro_path, 'r', encoding='utf-8', errors='ignore') as f:
            lines = f.readlines()
            if len(lines) >= 2: return int(lines[1].strip())
    except:
        pass
    return None
def parse_ndx_groups(ndx_path):
    groups = []
    if not os.path.exists(ndx_path): return groups
    try:
        with open(ndx_path, 'r') as f:
            current_group = None
            atom_indices = []
            for line in f:
                line = line.strip()
                if line.startswith('['):
                    if current_group:
                        groups.append({'name': current_group, 'atom_count': len(atom_indices)})
                    current_group = line.replace('[', '').replace(']', '').strip()
                    atom_indices = []
                elif line:
                    atom_indices.extend(line.split())
            if current_group:
                groups.append({'name': current_group, 'atom_count': len(atom_indices)})
    except:
        pass
    return groups
def split_res_info(res_token):
    known_res = ['ROH', 'WfA', 'SO3', 'TfA', '4fA', 'ARG', 'LYS', 'HIS', 'ASN', 'ASP', 'SER', 'LEU', 'THR', 'PHE',
                 'TYR']
    known_res.sort(key=len, reverse=True)
    for res in known_res:
        if res_token.endswith(res):
            num_part = res_token[:-len(res)]
            if num_part.isdigit():
                return res, num_part
    match = re.match(r'^(\d+)(.*)$', res_token)
    if match:
        return match.group(2), match.group(1)
    return res_token, "1"


def get_top_residues_from_report(report_path, top_n=5):
    targets = []
    seen_res = set()
    if not os.path.exists(report_path): return targets
    try:
        with open(report_path, 'r', encoding='utf-8') as f:
            start_parsing = False
            for line in f:
                if "Rank_Index" in line:
                    start_parsing = True
                    continue
                if start_parsing and line.strip().startswith("Bond_#"):
                    parts = line.split()
                    if len(parts) >= 4:
                        pro_site = parts[1].split('_')[0]
                        occ_str = parts[-1].replace('%', '')
                        res_name, res_num = split_res_info(pro_site)
                        res_key = f"{res_num}{res_name}"
                        if res_key not in seen_res:
                            seen_res.add(res_key)
                            targets.append((res_name, res_num, occ_str))
                        if len(targets) >= top_n:
                            break
    except:
        pass
    return targets


def main():
    args = sys.argv[1:]
    target_work = None
    path_candidates = []

    if "-w" in args:
        w_idx = args.index("-w")
        try:
            target_work = args[w_idx + 1].strip()
        except IndexError:
            return
        path_candidates = [args[i] for i in range(len(args)) if i != w_idx and i != (w_idx + 1)]
    else:
        path_candidates = args

    target_root = format_path(path_candidates[0] if path_candidates else ".")
    if not os.path.exists(target_root): return

    os.chdir(target_root)
    proj_name = os.path.basename(os.getcwd()).lower()

    work_dirs = [
        f"work_{target_work}" if not str(target_work).startswith("work_") else target_work] if target_work else sorted(
        [d for d in os.listdir('.') if d.startswith("work_") and os.path.isdir(d)],
        key=lambda x: int(x.split('_')[1]) if '_' in x else 0)

    for wd in work_dirs:
        if not os.path.exists(wd): continue
        print(f"\n⚡ 靶向距离提取 (Top 5 占有率): {wd}")

        tackle_dir = os.path.abspath(os.path.join(os.getcwd(), wd, "5_tackle_output"))
        hbond_dir = os.path.abspath(os.path.join(os.getcwd(), wd, "7_hbond_file"))
        dist_dir = os.path.abspath(os.path.join(os.getcwd(), wd, "8_distance_file"))
        ligand_gro = os.path.abspath(os.path.join(os.getcwd(), wd, "1_processed_done", "ligand.gro"))
        report_path = os.path.join(hbond_dir, "hbond_spec_report.txt")

        if os.path.exists(dist_dir):
            shutil.rmtree(dist_dir)
        os.makedirs(dist_dir, exist_ok=True)

        xtc_abs = os.path.abspath(os.path.join(tackle_dir, "md_final.xtc"))
        tpr_abs = os.path.abspath(os.path.join(os.getcwd(), wd, "4_output", "md.tpr"))
        ndx_abs = os.path.abspath(os.path.join(os.getcwd(), wd, "3_core_file", "index.ndx"))
        w_num = wd.split('_')[-1]

        if not os.path.exists(xtc_abs) or not os.path.exists(tpr_abs) or not os.path.exists(ndx_abs):
            continue

        target_atoms = get_gro_atom_count(ligand_gro)
        if not target_atoms: continue

        ndx_groups = parse_ndx_groups(ndx_abs)
        ligand_group_name = "Other"
        matches = [g for g in ndx_groups if g['atom_count'] == target_atoms]
        if matches:
            best_match = next((m for m in matches if m['name'].lower() in ['other', 'ligand']), matches[0])
            ligand_group_name = best_match['name']

        targets = get_top_residues_from_report(report_path, top_n=5)
        if not targets:
            print("  ⚠️ 未找到有效残基记录，请确认 7_hbond_file 中存在 report 且包含占有率。")
            continue

        for res_name, res_num, occ_str in targets:
            select_syntax = f'com of (resname {res_name} and resnr {res_num}) plus com of group "{ligand_group_name}"'
            output_xvg = os.path.join(dist_dir,
                                      f"{proj_name}_w{w_num}_real_distance_{res_num}{res_name}_occ{occ_str}.xvg")

            print(f"  🔍 计算残基: {res_num}{res_name} [占有率: {occ_str}%]")
            cmd_base = ["gmx", "distance", "-s", tpr_abs, "-f", xtc_abs, "-n", ndx_abs, "-select", select_syntax]

            try:
                subprocess.run(cmd_base + ["-oall", output_xvg], cwd=dist_dir, text=True, check=True,
                               capture_output=True)
                print(f"  ✅ 产出: {os.path.basename(output_xvg)}")
            except subprocess.CalledProcessError as e:
                if "Unknown command-line option" in e.stderr or "Invalid command-line" in e.stderr:
                    subprocess.run(cmd_base + ["-oh", output_xvg], cwd=dist_dir, text=True, check=True,
                                   capture_output=True)
                    print(f"  ✅ 产出 (自适应 -oh): {os.path.basename(output_xvg)}")
                else:
                    print(f"  ❌ 执行失败: {e.stderr}")


if __name__ == "__main__":
    main()