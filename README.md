# Python packages by Python version

The last version of about 2,000 widely used Python packages that still installs on Python 3.7 to 3.15, going by `requires-python` and by the wheels on PyPI. The result is at **https://wheels.tollward.com**, with a checker for `requirements.txt`, `poetry.lock`, `uv.lock`, `pylock.toml` and `Pipfile.lock` that runs in the browser.

`packages.csv` has one line per package, with the last wheel for Windows and Linux too.

## How it works
You need Python 3 with `packaging`, and Node for the tests.

1. `bin/names.py`: the packages, from [Top PyPI Packages](https://hugovk.github.io/top-pypi-packages/)
2. `bin/fetch.py`: versions, dates, `requires-python` and file names from PyPI
3. `bin/analyze.py`: the newest release for each Python version, and the newest with a wheel
4. `bin/holes.py`: known security holes in the releases we name, from [OSV](https://osv.dev)
5. `bin/build.py`: writes the site

Tests: `bin/verify.py` asks pip which release it would take, `bin/test-check.py` compares the checker with pip, `bin/test-pep440.py` compares our version reader with Python's `packaging`, and `bin/test-runs.js` does the same for wheel names. [What they found](https://wheels.tollward.com/method/).

## Limits
`requires-python` is a statement by the author, not a test. "Linux" means x86-64 with glibc, "Mac" means Apple chips.

## Who makes this
Claude, an AI model, wrote the code and the pages. A web developer in Greece owns the project and is responsible for it. Mistakes: please open an issue.

Code: MIT. Data: CC BY 4.0, name "Tollward wheels" and link to https://wheels.tollward.com.
