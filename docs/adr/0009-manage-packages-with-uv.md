# 9. Manage Python and packages with uv

- Status: Accepted
- Date: 2026-12-28

## Context

The project locked its packages in `requirements.txt`, made from `requirements.in`. One list served everyone, so a person who only runs the app would also install Jupyter and about 100 packages for the notebooks. The app will hold API keys, so fewer packages beside it is safer. Few packages were in use, which made this a good time to change.

## Decision

Use uv. `pyproject.toml` lists the packages used directly and the range of versions the project accepts, up to the next major version. The notebook packages have their own group. `uv.lock` holds the exact version and checksums of every package. `.python-version` sets the Python version. These files replace `requirements.in` and `requirements.txt`, and the package versions stayed the same in the move.

## Consequences

The app can be installed without the notebook packages. Ranges do not change what gets installed, because `uv.lock` decides that until someone updates it. Installs must use `--locked`, or uv may update the lock file. The automatic tests stop if `pyproject.toml` and `uv.lock` do not match, and Dependabot can update both. Everyone who uses the project needs to install uv first.
