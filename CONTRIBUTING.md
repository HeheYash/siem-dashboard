# Contributing

This started as a portfolio project, but issues and PRs are welcome if you find a bug or want to extend it.

## Development setup

```bash
python3 -m venv .venv
source .venv/bin/activate        # .venv\Scripts\activate on Windows
pip install -r requirements-dev.txt

python3 -m backend.sample_data.generate_sample_logs
uvicorn backend.main:app --reload --port 8000
```

```bash
cd frontend
npm install
npm run dev
```

## Running tests and lint

```bash
pytest tests/ --cov=backend --cov-report=term-missing
flake8 backend/
```

Both run automatically in CI on every push and PR (see `.github/workflows/ci.yml`).

## Adding a detection rule

Rules live in `rules/correlation_rules.yaml` and don't require touching Python. See the comments at the top of that file for the schema, and `docs/ARCHITECTURE.md` for how the correlation engine evaluates them.

## Reporting bugs

Open an issue with:
- what you ran (command, OS, Python/Node version)
- what you expected vs. what happened
- the full traceback/error output if there is one

## Pull requests

- Keep PRs focused on one change
- Add/update a test in `tests/test_api.py` if you're changing backend behavior
- Make sure `pytest` and `flake8` pass before opening the PR
