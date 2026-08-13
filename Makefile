.PHONY: install install-backend install-frontend dev backend frontend doctor stop

ROOT := $(CURDIR)
BACKEND := $(ROOT)/backend
FRONTEND := $(ROOT)/frontend

install: install-backend install-frontend

install-backend:
	pip install -e "$(BACKEND)"

install-frontend:
	cd "$(FRONTEND)" && pnpm install

backend:
	uvicorn app.gateway.main:app --app-dir "$(BACKEND)" --host 0.0.0.0 --port 8001 --reload

frontend:
	cd "$(FRONTEND)" && pnpm dev

# Run Gateway only in this Make target; start frontend in another terminal with `make frontend`.
dev: backend

doctor:
	@python -c "import sys; print('python', sys.version)"
	@test -f config.yaml || (echo 'missing config.yaml (copy from config.example.yaml)' && exit 1)
	@test -f .env || (echo 'missing .env (copy from .env.example)' && exit 1)
	@python -c "from deerflow.config.loader import get_config; c=get_config(); print('models:', len(c.models)); print('ok')"

stop:
	@echo "Stop uvicorn / next via Ctrl+C in their terminals."
