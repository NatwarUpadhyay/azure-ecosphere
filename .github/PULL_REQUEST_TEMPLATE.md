## What changed and why

<!-- One or two sentences. Link the issue if one exists. -->

## Checks I ran

- [ ] `coverage run --branch --source=app -m pytest -q` and `coverage report --skip-empty --fail-under=95` (from `src/api`)
- [ ] `python evals/run_evals.py`
- [ ] `python scripts/check_docs.py`
- [ ] `npm run build` and `npm run budget` (only if the console page changed; commit the rebuilt bundle in `src/api/app/console/`)

## Honesty check

- [ ] Any claim I added or changed is true and, where it is about Azure, is marked as verified or not verified.
- [ ] No secret, token, or `.env` file is in this pull request.
- [ ] Docs and tests are updated in the same pull request.
