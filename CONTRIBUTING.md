# Contributing to Ecosphere

Thanks for your interest. Ecosphere is a small reference stack, and focused
pull requests are welcome.

## Good first contributions

- **Memory design:** TTL policy, supersede rules, consolidation, eval
  scenarios. See [docs/memory-design.md](docs/memory-design.md).
- **Azure stack:** Bicep modules, policy, networking, cost notes. See
  [docs/architecture.md](docs/architecture.md).
- **Console and docs:** fixes to the product page, README, guides, and
  diagrams.
- **Adapters and clients:** Python, TypeScript, or MCP improvements. See
  [docs/mcp.md](docs/mcp.md).

Open an issue first for anything larger than a small fix, so the design can be
agreed before you write code.

## Local setup

```bash
cd src/api
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
pip install -e .
```

The local mode needs no Azure account and no model.

## Checks to run before you open a pull request

```bash
# From src/api — tests and branch coverage (CI fails under 95%)
coverage run --branch --source=app -m pytest -q
coverage report --skip-empty --fail-under=95

# From the repo root
python evals/run_evals.py            # eval gate, must pass 6/6
python scripts/check_docs.py         # diagrams, local links, SVG assets

# If you changed the console page (src/api/console-ui)
npm ci && npm run build && npm run budget
```

CI runs the same checks, plus the OpenAPI spec check and the Bicep compiles.
The build output in `src/api/app/console/` is committed: rebuild it when you
change a file in `src/api/console-ui/`.

## Ground rules

- Keep the claims honest. If something is not verified against Azure, say so.
- Never commit a secret, a token, or a `.env` file.
- Follow the [Code of Conduct](CODE_OF_CONDUCT.md).
- Report security problems privately, as described in [SECURITY.md](SECURITY.md),
  not in a public issue.
- Update the docs and the tests in the same pull request as the code.
- Use one clear sentence per change in the commit message. The pull request
  template asks what you ran.

## Architecture decisions

Large design changes need an ADR in [docs/adr/](docs/adr/). ADR 0001 explains
the format.

## License

By contributing, you agree that your contributions are licensed under the
[MIT License](LICENSE).
