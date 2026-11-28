# Repository Guidelines

## Project Structure

Keep simulation and analysis code in `archetypal_dynamics/`. The baseline experiment runs through `experiment.py`. For later experiments, follow the existing division of work. For example, geometry calculations live in `geometry_math.py`, metrics in `geometry_metrics.py`, and report generation in `geometry_report.py`. Shared report images live in `archetypal_dynamics/assets/`.

Each study has a directory under `experiments/`, such as `001-memory/`. Read its `protocol.md` and `config.json` before changing its analysis. Use the recorded `results/` directory to compare a new run with the original.

## Build and Development Commands

Run commands from the repository root. The project uses Python 3.12 and locks dependencies in `uv.lock`.

- `uv sync --locked` installs the locked environment.
- `uv build` builds the source distribution and wheel using Hatchling.
- `uv run python -m archetypal_dynamics --config experiments/001-memory/config.json --out /tmp/001-memory-trial` runs the baseline study. Choose a fresh output path for each run so previous results remain available for comparison.

## Coding Style

Use four spaces for indentation, `snake_case` for modules and functions, `PascalCase` for classes, and uppercase names for constants. Follow the neighboring module’s formatting. The project configuration specifies no formatter or linter.

## Testing Guidelines

Run `uv run python -m unittest discover -s tests` for the full suite. To check a single module, append `-p 'test_geometry_math.py'`. Name test files `test_*.py` and test methods `test_*`. Follow the existing `unittest.TestCase` pattern and use temporary directories for tests that write experiment outputs. No minimum coverage percentage is configured.

## Commits and Pull Requests

Use a short imperative commit subject that names the affected experiment or module. In a pull request, identify the protocol or issue motivating the change, list the tests run, and explain any differences in reported results. For changes to figures, include the updated figure so reviewers can inspect it.
