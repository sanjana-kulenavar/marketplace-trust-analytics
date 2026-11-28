PYTHON ?= .venv/bin/python
DBT ?= .venv/bin/dbt
DB_PATH ?= data/marketplace_trust.duckdb
DOCS_PORT ?= 8082

.PHONY: setup data build test report dashboard docs docs-serve all clean

setup:
	uv venv --python 3.12 .venv
	uv pip install --python $(PYTHON) -r requirements.txt

data:
	$(PYTHON) scripts/generate_data.py

build: data
	cd dbt_project && MARKETPLACE_TRUST_DUCKDB_PATH=../$(DB_PATH) ../$(DBT) build --profiles-dir .

test:
	cd dbt_project && MARKETPLACE_TRUST_DUCKDB_PATH=../$(DB_PATH) ../$(DBT) test --profiles-dir .

report:
	$(PYTHON) scripts/report.py

dashboard:
	$(PYTHON) -m streamlit run dashboard/app.py

docs:
	cd dbt_project && MARKETPLACE_TRUST_DUCKDB_PATH=../$(DB_PATH) ../$(DBT) docs generate --profiles-dir .

docs-serve: docs
	cd dbt_project && MARKETPLACE_TRUST_DUCKDB_PATH=../$(DB_PATH) ../$(DBT) docs serve --profiles-dir . --port $(DOCS_PORT)

all: build report

clean:
	rm -rf $(DB_PATH) $(DB_PATH).wal dbt_project/target dbt_project/logs reports/*.md reports/*.json
