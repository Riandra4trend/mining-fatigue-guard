# Developer shortcuts. GNU make from the repository root (Git Bash on Windows). `make help` lists every target.
# Every target delegates to the npm script of the same purpose in the root package.json, so on a machine without
# make, `npm run <name>` is the equivalent (`make check` is `npm run check`, `make compose-check` is
# `npm run compose:check`).

.PHONY: help version setup lint lint-py lint-text lint-web format typecheck check test test-py test-web build ci \
	central seed edge viewer simulate demo evaluate dashboard preview screenshots models openapi compose-check

help: ## List the available targets
	@grep -E '^[a-zA-Z0-9_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-15s %s\n", $$1, $$2}'

version: ## Print the product version (root package.json)
	@npm run --silent version

setup: ## Install the Python workspace (uv, Python 3.12) and the dashboard
	npm run setup

lint: ## Ruff, the repository text rules and Biome
	npm run lint

lint-py: ## Ruff check and format check
	npm run lint:py

lint-text: ## No em or en dashes anywhere, no full stops ending Markdown list items
	npm run lint:text

lint-web: ## Biome check of the dashboard
	npm run lint:web

format: ## Format Python and TypeScript
	npm run format

typecheck: ## mypy strict and the TypeScript check
	npm run typecheck

check: ## Lint and typecheck, as the pre-push check
	npm run check

test: ## Every test suite: Python (contracts, edge, central, simulator, end to end) then the dashboard
	npm run test

test-py: ## Python tests, one process, no GPU and no network
	npm run test:py

test-web: ## Dashboard tests (Vitest, two workers)
	npm run test:web

build: ## Production build of the dashboard (dashboard/dist)
	npm run build

ci: ## What CI runs: check, every test suite, the build and the compose validation
	npm run ci

central: ## Run the central API on http://127.0.0.1:8000
	npm run central

seed: ## Create the demo roster, devices and supervisor tokens in the central database
	npm run seed

edge: ## Run one cab agent (synthetic camera by default) against the central API
	npm run edge

viewer: ## Open the cab debug viewer on the synthetic stream
	npm run viewer

simulate: ## Drive a simulated fleet against a running central API
	npm run simulate

demo: ## Central API, a backfilled shift and a live simulated fleet in one process
	npm run demo

evaluate: ## Synthetic evaluation, written into docs/status.md
	npm run evaluate

dashboard: ## Vite dev server on http://localhost:5173 (proxies /api to the central API)
	npm run dashboard

preview: ## Serve the production build on http://localhost:4173
	npm run preview

screenshots: ## Capture docs/screenshots from a running dashboard with Playwright
	npm run screenshots

models: ## Download the Face Landmarker and YOLOX-Nano model files into models/
	npm run models

openapi: ## Write the OpenAPI document to docs/openapi.json
	npm run openapi

compose-check: ## Validate docker-compose.yml against .env.example without starting anything
	npm run compose:check
