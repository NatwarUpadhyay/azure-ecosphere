# Ecosphere developer commands. Run `make` or `make help` for the list.
PY ?= .venv/bin/python
PYTHON ?= python3
PORT ?= 8000

.PHONY: help install demo test evals docs console up down smoke

help:
	@echo "Ecosphere targets:"
	@echo "  make install   create .venv and install API + dev dependencies"
	@echo "  make demo      run the API + console at http://localhost:$(PORT) (in-memory, no Azure)"
	@echo "  make test      333 tests with a 95% branch-coverage gate"
	@echo "  make evals     memory eval gate (6/6) + planner eval gate (12/12)"
	@echo "  make docs      Mermaid, local links, and SVG asset check"
	@echo "  make console   npm ci + build + gzip size budget (JS 110 kB, CSS 15 kB)"
	@echo "  make up        docker compose up --build (one-command local demo)"
	@echo "  make down      docker compose down"
	@echo "  make smoke     curl the MCP endpoint: list tools, remember, recall"

install:
	$(PYTHON) -m venv .venv
	.venv/bin/pip install -r src/api/requirements-dev.txt

demo:
	cd src/api && ../../$(PY) -m uvicorn app.main:app --port $(PORT) --host 127.0.0.1

test:
	cd src/api && ../../$(PY) -m coverage run --branch --source=app -m pytest -q
	cd src/api && ../../$(PY) -m coverage report --skip-empty --fail-under=95

evals:
	$(PY) evals/run_evals.py
	$(PY) evals/run_planner_evals.py

docs:
	$(PY) scripts/check_docs.py

console:
	cd src/api/console-ui && npm ci && npm run build && npm run budget

up:
	docker compose up --build

down:
	docker compose down

smoke:
	curl -s -X POST http://localhost:$(PORT)/mcp \
		-H "X-Ecosphere-Tenant: contoso" -H "X-Ecosphere-User: u_482" \
		-H "Content-Type: application/json" \
		-d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'
	@echo ""
	curl -s -X POST http://localhost:$(PORT)/mcp \
		-H "X-Ecosphere-Tenant: contoso" -H "X-Ecosphere-User: u_482" \
		-H "Content-Type: application/json" \
		-d '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"remember","arguments":{"type":"profile","key":"currency","content":"User prefers EUR currency."}}}'
	@echo ""
	curl -s -X POST http://localhost:$(PORT)/mcp \
		-H "X-Ecosphere-Tenant: contoso" -H "X-Ecosphere-User: u_482" \
		-H "Content-Type: application/json" \
		-d '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"recall","arguments":{"query":"which currency?"}}}'
	@echo ""
