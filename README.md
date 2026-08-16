# GROMACS Automation Scripts

Automated GROMACS molecular dynamics workflows for protein-ligand/glycan and protein-nucleic acid systems.

[![CI](https://github.com/xiaoruo77/mds-gromacs-automation/actions/workflows/ci.yml/badge.svg)](https://github.com/xiaoruo77/mds-gromacs-automation/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

## Table of Contents

- [What this project does](#what-this-project-does)
- [Repository layout](#repository-layout)
- [Workflow overview](#workflow-overview)
- [Getting started](#getting-started)
- [Documentation](#documentation)
- [Example configuration](#example-configuration)
- [Requirements](#requirements)
- [Notes](#notes)
- [Contributing](#contributing)
- [Changelog](#changelog)
- [License](#license)

## What this project does

This repository automates the following GROMACS stages:

```text
project initialization
→ topology preparation
→ periodic box
→ solvation
→ salt and neutralization
→ index groups
→ EM
→ NVT
→ NPT
→ production MD
```

The main entry points are:

```bash
prepare_pressh.py
ful_md.py
```

They orchestrate the smaller scripts under `automated_scripts/`.

## Repository layout

```text
.
├── 00_tool_file/
│   ├── auto_setting/
│   ├── em_mdp/
│   ├── nvt_mdp/
│   ├── npt_mdp/
│   ├── md_mdp/
│   └── force_field/
├── 01_poly_pro/
│   ├── group_scripts/
│   ├── automated_scripts/
│   └── output_scripts/
└── 02_nu_pro/
    ├── group_scripts/
    └── automated_scripts/
```

- `01_poly_pro/` handles protein + ligand / GLYCAM carbohydrate systems.
- `02_nu_pro/` handles protein + RNA/DNA systems.

## Workflow overview

```mermaid
flowchart LR
    A[Input PDBs] --> B[Initialize project]
    B --> C[Prepare topology]
    C --> D[Box + solvate]
    D --> E[Add salt + neutralize]
    E --> F[Build index groups]
    F --> G[EM]
    G --> H[NVT]
    H --> I[NPT]
    I --> J[Production MD]
    J --> K[Outputs in work_N/4_output]
```

## Getting started

New users should start here:

- [Getting started from zero](docs/GETTING_STARTED.md)

Quickest path:

```bash
git clone https://github.com/xiaoruo77/mds-gromacs-automation.git
cd mds-gromacs-automation

# Install GROMACS, prepare input PDBs, and populate force fields.

cp examples/example_protein_ligand.txt my_config.txt
python3 01_poly_pro/group_scripts/prepare_pressh.py my_config.txt
python3 01_poly_pro/group_scripts/ful_md.py my_config.txt
```

## Documentation

- [Getting started from zero](docs/GETTING_STARTED.md)
- [Quick start for the two group scripts](docs/USAGE_SIMPLE.md)
- [Detailed usage for every script](docs/USAGE_DETAILED.md)

## Example configuration

An annotated example configuration is available at:

- [examples/example_protein_ligand.txt](examples/example_protein_ligand.txt)

## Requirements

- Python 3
- GROMACS (`gmx`)
- Optional depending on workflow:
  - acpype
  - ParmEd
  - AmberTools (`tleap`)
  - PDBFixer / OpenMM
  - NVIDIA GPU and drivers for GPU-accelerated `mdrun`

## Notes

- `01_poly_pro/group_scripts/inter_auto.py` and `inter_pressh.py` are legacy interactive controllers. Prefer `prepare_pressh.py` and `ful_md.py`.
- `01_poly_pro/output_scripts/` includes trajectory analysis and file-archiving scripts.
- This public repository intentionally excludes force-field files, caches, backups, input PDBs, and generated simulation data.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).

## Changelog

See [CHANGELOG.md](CHANGELOG.md).

## License

[MIT License](LICENSE)
