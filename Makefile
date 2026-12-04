# Pipeline completo: datos crudos -> datos limpios -> datos procesados -> pieza.
# Uso: make setup && make all

PY ?= .venv/bin/python

.PHONY: setup clean-data process build docs explore figures all lint check

setup:
	python3 -m venv .venv
	.venv/bin/pip install -r requirements.txt -r requirements-dev.txt

# data/raw/ -> data/clean/ (no versionado)
clean-data:
	for s in scripts/clean/clean_*.py; do $(PY) $$s || exit 1; done

# data/raw/ -> data/processed/ (insumos del mapa mundial)
process:
	$(PY) scripts/process/process_who_suicide_rates.py
	$(PY) scripts/process/process_world_map.py

# content/ + assets/svg/ + output/pieza_template.html -> output/pieza_site*.html
build:
	$(PY) scripts/build/build_pieza.py

# Copia la version con nombre real a docs/, que es lo que sirve GitHub Pages.
docs: build
	cp output/pieza_site.html docs/index.html
	mkdir -p docs/media
	cp output/media/* docs/media/

# Graficos exploratorios en output/exploracion/ (no versionado)
explore: clean-data
	for s in scripts/explore/explore_*.py; do $(PY) $$s || exit 1; done

# Verifica que cada cifra publicada (graficos, pictogramas, texto) salga de data/clean/.
figures: clean-data
	$(PY) scripts/check/check_figures.py

all: clean-data process docs

lint:
	$(PY) -m ruff check scripts

# Corre todo y falla si algun archivo versionado cambio: chequeo de reproducibilidad.
check: lint all figures explore
	git diff --exit-code -- data/processed output docs
