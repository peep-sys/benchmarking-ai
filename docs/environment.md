# Setting up a local environment

This page tells you how to create a Python environment that runs everything in this repository.

## What you need

| Requirement | Version | Why |
| --- | --- | --- |
| Python | 3.12 | The environment in this checkout uses 3.12.16. The code also ran under 3.14 during development |
| numpy | Tested with 2.5.5 | Used by one module, `suites/forecast_stream/forecast_stream/reference.py`, for the closed-event learner |
| SQLite support in Python | Comes with standard Python builds | The episode server stores transcripts in SQLite files |
| Linux or macOS | — | The episode server locks transcript files with `fcntl`, which Windows does not have. Use WSL on Windows |

numpy is the only package to install. The generator, renderer, server, scorer, answer parser and text-only reference agents use the Python standard library alone. Tests use `unittest`, which is part of Python.

The list of packages lives in one place: `suites/forecast_stream/requirements.txt`. If a dependency is added, it is added there and this page is updated.

## Create the environment

The environment lives outside the repository, in the folder that contains the checkout. With the checkout at `agi-benchmarks/benchmarking-ai`, the environment is `agi-benchmarks/.venv`.

From the repository root:

```sh
python3.12 -m venv ../.venv
../.venv/bin/python -m pip install --upgrade pip
../.venv/bin/python -m pip install -r suites/forecast_stream/requirements.txt
```

Each person creates their own. If you prefer to keep yours inside the checkout as `.venv/`, Git ignores that directory, and you drop one `../` from every path on this page.

## Check that it works

```sh
cd suites/forecast_stream
../../../.venv/bin/python -B -m unittest discover -s tests
```

Expected: 29 tests, `OK`, in about ten seconds.

If you run the same command with a Python that has no numpy, 26 tests pass and 3 fail with `ModuleNotFoundError: No module named 'numpy'`. Those 3 are the tests of the closed-event learner.

## Use it

Either call the environment's Python directly, as above, or activate it for the current shell:

```sh
source ../.venv/bin/activate
cd suites/forecast_stream
python -m forecast_stream generate --level L2 --seed 9 --counts
```

Commands are run from `suites/forecast_stream`, because that directory holds the `forecast_stream` package.

## What needs numpy and what does not

| Task | numpy needed |
| --- | --- |
| Generate episodes, render text, run the episode server | No |
| Run a text-only reference agent, or connect your own agent | No |
| Score a transcript against a reference key that was already computed | No |
| Compute a reference key for a generated episode (`python -m forecast_stream references`) | Yes |
| Run the closed-event learner or the full test suite | Yes |

An agent under test needs none of this. It reads text from the server and writes answer lines.
