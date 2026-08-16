# GROMACS Automation Scripts

This project automates molecular dynamics preparation, equilibration, production MD, and basic trajectory analysis with GROMACS.

## Supported workflows

- `01_poly_pro/` — protein + ligand / GLYCAM carbohydrate systems.
- `02_nu_pro/` — protein + RNA/DNA systems.

## Stable entry points

Use the group scripts for end-to-end runs:

```bash
# prepare and equilibrate only
python3 01_poly_pro/group_scripts/prepare_pressh.py config.txt

# prepare, equilibrate, and run production MD
python3 01_poly_pro/group_scripts/ful_md.py config.txt

# resume production MD from an existing project directory
python3 01_poly_pro/group_scripts/ful_md.py /path/to/project
```

For protein-nucleic systems, use the same commands under `02_nu_pro/group_scripts`.

`automated_scripts/` contains the individual stage scripts. Normally you do not need to call them directly; the group scripts orchestrate them and support resuming after interruption.

## Documentation

- [Getting started from zero](docs/GETTING_STARTED.md)
- [Quick start for the two group scripts](docs/USAGE_SIMPLE.md)
- [Detailed usage for every script](docs/USAGE_DETAILED.md)

## Example configuration

An example configuration file is available at:

- [examples/example_protein_ligand.txt](examples/example_protein_ligand.txt)

## Configuration files

Configuration files use `key = value` syntax. `#` starts a comment.

Example templates:

- `00_tool_file/auto_setting/template.txt` — legacy protein/ligand workflow.
- `00_tool_file/auto_setting/nu_pro_template.txt` — protein/nucleic workflow.
- `02_nu_pro/nu_pro_template.txt` — protein/nucleic workflow template.

All example paths should be replaced with your own paths.

## Important directories

- `00_tool_file/em_mdp/`, `nvt_mdp/`, `npt_mdp/`, `md_mdp/` — default `.mdp` templates.
- `00_tool_file/global_fuc/as_fuc.py` — installs a small `as` helper into `~/.zshrc`.
- `00_tool_file/force_field/` — intentionally not included in this repository. Populate it with the GROMACS force-field directories you want to use before running workflows that depend on it.

## Requirements

- GROMACS installed and available as `gmx`, or configured with `gmx_path`.
- Python 3.
- Optional, depending on workflow:
  - acpype
  - ParmEd
  - AmberTools (`tleap`)
  - PDBFixer/OpenMM
  - NVIDIA GPU and drivers for GPU-accelerated `mdrun`

## Notes

- `01_poly_pro/group_scripts/inter_auto.py` and `inter_pressh.py` are legacy interactive controllers. Prefer `prepare_pressh.py` and `ful_md.py`.
- `01_poly_pro/output_scripts/` includes analysis and file-archiving scripts. Some are workflow-specific and may require paths inside an existing project.
- Old backup scripts and personal/experimental data were not included in this open-source copy.

## License

See [LICENSE](LICENSE).
