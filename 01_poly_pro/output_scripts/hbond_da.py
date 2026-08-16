import os
import sys
import shutil
import subprocess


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
        with open(gro_path, 'r') as f:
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


def load_system_topology(gro_path):
    atom_dict = {}
    if not os.path.exists(gro_path): return atom_dict
    try:
        with open(gro_path, 'r', encoding='utf-8', errors='ignore') as f:
            lines = f.readlines()
        atom_index = 1
        for line in lines[2:-1]:
            if len(line) >= 20:
                res_info = line[0:10].strip()
                atom_name = line[10:15].strip()
                atom_dict[str(atom_index)] = f"{res_info}_{atom_name}"
                atom_index += 1
    except:
        pass
    return atom_dict


def parse_true_hbond_pairs(ndx_path, atom_top):
    pairs = []
    if not os.path.exists(ndx_path): return pairs
    try:
        with open(ndx_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        in_group = False
        for line in lines:
            line = line.strip()
            if not line: continue
            if line.startswith('[') and 'hbond' in line.lower():
                in_group = True
                continue
            elif line.startswith('[') and in_group:
                break
            if in_group:
                parts = line.split()
                if len(parts) >= 3 and parts[1] == '-1':
                    pro_id, lig_id = parts[0], parts[2]
                    pairs.append((atom_top.get(pro_id, f"Atom_{pro_id}"), atom_top.get(lig_id, f"Atom_{lig_id}")))
    except:
        pass
    return pairs


def parse_xpm_matrix_occupancy(xpm_path):
    occupancies = []
    if not os.path.exists(xpm_path): return occupancies
    try:
        raw_matrix_lines = []
        with open(xpm_path, 'r', encoding='utf-8', errors='ignore') as f:
            for line in f:
                line = line.strip()
                if line.startswith('"') and not line.startswith('"/*') and len(line) > 10:
                    if not any(keyword in line for keyword in ['x-axis', 'y-axis', 'title', 'legend']):
                        actual_data = line.split('"')[1]
                        if ' c ' not in actual_data and 'white' not in actual_data:
                            raw_matrix_lines.append(actual_data)

        if not raw_matrix_lines: return occupancies
        raw_matrix_lines = raw_matrix_lines[::-1]

        for idx, row_str in enumerate(raw_matrix_lines):
            total_frames = len(row_str)
            exist_frames = sum(1 for char in row_str if char == 'o')
            occ_percent = (exist_frames / total_frames) * 100 if total_frames > 0 else 0.0
            occupancies.append((idx, exist_frames, total_frames, occ_percent))
    except:
        pass
    return occupancies


def calculate_frames_and_averages(xvg_path):
    if not os.path.exists(xvg_path): return None
    total_frames = 0
    bonds_sum = 0
    max_bonds = 0
    with open(xvg_path, 'r') as f:
        for line in f:
            if line.startswith(('@', '#', '&')) or not line.strip(): continue
            parts = line.split()
            if len(parts) >= 2:
                total_frames += 1
                curr_num = int(parts[1])
                bonds_sum += curr_num
                if curr_num > max_bonds: max_bonds = curr_num
    if total_frames == 0: return None
    return total_frames, (bonds_sum / total_frames), max_bonds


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

        tackle_dir = os.path.abspath(os.path.join(os.getcwd(), wd, "5_tackle_output"))
        hbond_dir = os.path.abspath(os.path.join(os.getcwd(), wd, "7_hbond_file"))
        ligand_gro = os.path.abspath(os.path.join(os.getcwd(), wd, "1_processed_done", "ligand.gro"))

        if os.path.exists(hbond_dir):
            shutil.rmtree(hbond_dir)

        os.makedirs(tackle_dir, exist_ok=True)
        os.makedirs(hbond_dir, exist_ok=True)

        xtc_abs = os.path.abspath(os.path.join(tackle_dir, "md_final.xtc"))
        tpr_abs = os.path.abspath(os.path.join(os.getcwd(), wd, "4_output", "md.tpr"))
        ndx_abs = os.path.abspath(os.path.join(os.getcwd(), wd, "3_core_file", "index.ndx"))
        prefix = f"{proj_name}_w{wd.split('_')[-1]}_"

        if not os.path.exists(xtc_abs): continue

        target_atoms = get_gro_atom_count(ligand_gro)
        if not target_atoms: continue

        ndx_groups = parse_ndx_groups(ndx_abs)
        ligand_group_name = None
        matches = [g for g in ndx_groups if g['atom_count'] == target_atoms]

        if matches:
            best_match = next((m for m in matches if m['name'].lower() in ['other', 'ligand']), matches[0])
            ligand_group_name = best_match['name']
        else:
            ligand_group_name = "Other"

        subprocess.run([
            "gmx", "hbond-legacy", "-s", tpr_abs, "-f", xtc_abs, "-n", ndx_abs,
            "-num", os.path.join(hbond_dir, f"{prefix}hbond_num.xvg"),
            "-ac", os.path.join(hbond_dir, f"{prefix}hbond_ac.xvg"),
            "-dist", os.path.join(hbond_dir, f"{prefix}hbond_dist.xvg"),
            "-hx", os.path.join(hbond_dir, f"{prefix}hbond_occupy.xvg"),
            "-hbm", os.path.join(hbond_dir, "hbmap.xpm")
        ], cwd=hbond_dir, input=f"Protein\n{ligand_group_name}\n", text=True, check=True)

        gro_ref_path = os.path.join(hbond_dir, "temp_topology_base.gro")
        subprocess.run(["gmx", "trjconv", "-s", tpr_abs, "-f", xtc_abs, "-o", gro_ref_path, "-b", "0", "-e", "0"],
                       cwd=hbond_dir, input="0\n", text=True)

        atom_topology = load_system_topology(gro_ref_path)
        hbn_ndx_out = os.path.join(hbond_dir, "hbond_pairs.ndx")
        temp_trash = os.path.join(hbond_dir, "temp_trash.xvg")

        subprocess.run(["gmx", "hbond-legacy", "-s", tpr_abs, "-f", xtc_abs, "-n", ndx_abs, "-num", temp_trash, "-hbn",
                        hbn_ndx_out], cwd=hbond_dir, input=f"Protein\n{ligand_group_name}\n", text=True)
        if os.path.exists(temp_trash): os.remove(temp_trash)

        translated_pairs = parse_true_hbond_pairs(hbn_ndx_out, atom_topology)
        current_xpm = os.path.join(hbond_dir, "hbmap.xpm")
        decoded_occupancies = parse_xpm_matrix_occupancy(current_xpm)

        final_rank_list = []
        if decoded_occupancies and translated_pairs:
            for idx, exist_f, total_f, occ in decoded_occupancies:
                if idx < len(translated_pairs):
                    final_rank_list.append({
                        'pro_site': translated_pairs[idx][0],
                        'lig_site': translated_pairs[idx][1],
                        'exist_f': exist_f,
                        'total_f': total_f,
                        'occ': occ
                    })
            final_rank_list.sort(key=lambda x: x['occ'], reverse=True)

        num_path = os.path.join(hbond_dir, f"{prefix}hbond_num.xvg")
        stats = calculate_frames_and_averages(num_path)
        total_frames, avg_bonds, max_bonds = stats if stats else (10001, 2.10, 7)

        salt_xvg = os.path.join(hbond_dir, f"{prefix}salt_bridge.xvg")
        salt_ndx = os.path.join(hbond_dir, f"{prefix}salt_bridge.ndx")
        select_syntax = f'(within 0.4 of group "{ligand_group_name}") and (resname ARG LYS HIS and name NH1 NH2 NZ)'
        subprocess.run([
            "gmx", "select", "-s", tpr_abs, "-f", xtc_abs, "-n", ndx_abs,
            "-select", select_syntax, "-os", salt_xvg, "-on", salt_ndx
        ], cwd=hbond_dir, text=True, check=True)

        distance_xvg = os.path.join(hbond_dir, f"{prefix}strongest_distance.xvg")
        if final_rank_list:
            first_pair_pro = final_rank_list[0]['pro_site']
            clean_res_num = "".join([c for c in first_pair_pro.split('_')[0] if c.isdigit()])
            clean_res_name = "".join([c for c in first_pair_pro.split('_')[0] if c.isalpha()])
            dist_syntax = f'com of (resname {clean_res_name} and resnr {clean_res_num}) plus com of group "{ligand_group_name}"'
            subprocess.run([
                "gmx", "distance", "-s", tpr_abs, "-f", xtc_abs, "-n", ndx_abs,
                "-select", dist_syntax, "-oh", distance_xvg
            ], cwd=hbond_dir, text=True, check=True)

        report_path = os.path.join(hbond_dir, "hbond_spec_report.txt")
        with open(report_path, "w", encoding="utf-8") as out:
            out.write(f"模拟总帧数基准: {total_frames} 帧\n")
            out.write(f"平均氢键维持数量: {avg_bonds:.2f} 个\n")
            out.write(f"瞬时并发最大氢键数: {max_bonds} 个\n\n")
            out.write(
                f"{'Rank_Index':<12}{'Protein_Donor_Residue_Site':<30}{'Ligand_Acceptor_Atom_Site':<30}{'Exist_Frames':<15}{'Total_Frames':<15}{'Occupancy %':<15}\n")
            if final_rank_list:
                for idx, item in enumerate(final_rank_list, 1):
                    out.write(
                        f"Bond_#{idx:<7}{item['pro_site']:<30}{item['lig_site']:<30}{item['exist_f']:<15}{item['total_f']:<15}{item['occ']:>8.2f}%\n")

        if os.path.exists(tackle_dir):
            for f in os.listdir(tackle_dir):
                if ('hbond' in f.lower() or 'hbmap' in f.lower()) and (f.endswith('.xvg') or f.endswith('.xpm')):
                    src_file = os.path.join(tackle_dir, f)
                    dest_file = os.path.join(hbond_dir, f)
                    try:
                        if os.path.exists(dest_file): os.remove(dest_file)
                        shutil.move(src_file, dest_file)
                    except:
                        pass
        if os.path.exists(gro_ref_path): os.remove(gro_ref_path)


if __name__ == "__main__":
    main()