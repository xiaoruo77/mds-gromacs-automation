# Contributing

Thanks for helping improve this project.

## How to contribute

1. Open an issue first when proposing a new feature or reporting a bug.
2. Fork the repository.
3. Create a feature branch.
4. Make focused, small changes.
5. Keep Python code compatible with Python 3.9+.
6. Avoid committing generated files, caches, simulation inputs, force fields, or trajectory data.
7. Run the syntax check locally before pushing:

```bash
find . -name "*.py" -not -path "./.git/*" -not -path "*/__pycache__/*" -print0 |
  xargs -0 python -m py_compile
```

8. Open a pull request and describe what problem it solves.

## Repository rules

- Do not commit personal paths.
- Do not commit PDB, CIF, topology, trajectory, log, or force-field files.
- Keep the stable entry points documented.
- Keep `prepare_pressh.py` and `ful_md.py` compatible with configuration files.

## Style

- Prefer clear names over abbreviations.
- Keep scripts independently testable where practical.
- Use comments for scientific decisions and non-obvious automation behavior.
