venv:
	uv venv .venv && source .venv/bin/activate && make installdev

active_venv:
	source .venv/bin/activate && make installdev

installdev:
	uv sync && uv sync --dev && pre-commit install

format:
	pre-commit run --all-files --show-diff-on-failure --hook-stage pre-commit

test:
	pytest -vv

dev:
# 	fastapi dev src/main.py --reload --port 3030
	uvicorn src.main:app --reload --port 3030

install-certs:
	python scripts/install_certs.py

az:
	az login

azd:
	az login --use-device-code

venv-w:
	uv venv .venv --clear && .venv\Scripts\activate && make installdev

# WINDOWS SEM WSL
set-env-local-w:
	set OTEL_PYTHON_DISABLED_INSTRUMENTATIONS=flask,django,psycopg2 && \
    set URL_GABI=http://chattcu-gabi-desenvol.desenvol.rancher.tcu.gov.br && \
    set USER_AGENT=ChatTCU-DEV/1.0 && \
    set REQUESTS_CA_BUNDLE=c:\git\certs_tcu.crt && \
    set SSL_CERT_FILE=c:\git\certs_tcu.crt && \
    set VERBOSE=false

run-w:
	.venv\Scripts\activate && uvicorn src.main:app --reload --port 3030

dev-w:
	make set-env-local-w && make run-w
