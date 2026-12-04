# Contar con datos

Pieza de periodismo de datos sobre la mortalidad por suicidio en Argentina. Las cifras se recalculan desde los microdatos crudos de fuentes oficiales (SAT, DEIS, ENFR, EMSE, Censo 2022 y OMS), y la pieza es una página interactiva con gráficos, quizzes y un mapa mundial.

**Versión publicada:** [agustinroca.github.io/contar-con-datos](https://agustinroca.github.io/contar-con-datos/). GitHub Pages sirve la carpeta `docs/`.

> Si vos o alguien que conocés está pasando un momento difícil: Línea 135 (CABA y GBA) o 0800-345-1435, gratuita, las 24 horas, en todo el país.

## Reproducir

Hace falta Python 3.13 (ver `.python-version`).

```bash
make setup   # crea .venv e instala las versiones exactas de requirements.txt
make all     # limpia los datos, procesa los insumos del mapa y arma la pieza
```

Con las versiones de `requirements.txt`, `make all` reproduce byte a byte los archivos versionados en `data/processed/`, `output/` y `docs/`. Los gráficos de `assets/svg/` y las cifras de los pictogramas están escritos a mano, así que `make figures` las recalcula desde `data/clean/` y falla si alguna no coincide. `make check` corre todo eso y falla si algo cambió. Es lo mismo que corre CI en cada push.

| Comando | Qué hace |
| --- | --- |
| `make clean-data` | `data/raw/` → `data/clean/` (no versionado) |
| `make process` | `data/raw/` → `data/processed/` (tasas de la OMS y mapa mundial) |
| `make build` | Arma `output/pieza_site.html` y `output/pieza_site_anon.html` |
| `make docs` | `build` y copia la versión con nombre a `docs/` |
| `make figures` | Verifica que cada cifra publicada coincida con `data/clean/` |
| `make explore` | Gráficos exploratorios en `output/exploracion/` (no versionado) |
| `make lint` | `ruff` sobre `scripts/` |

## Estructura

| Ruta | Contenido |
| --- | --- |
| `content/*.json` | Todo el texto editorial, un archivo por sección. Para cambiar una frase se edita acá, no en el HTML. |
| `assets/svg/` | Cada gráfico y divisor en su propio SVG |
| `output/pieza_template.html`, `pieza.css`, `pieza.js` | Esqueleto, estilos y lógica interactiva de la página |
| `output/media/` | Video del cierre y su póster |
| `scripts/clean/` | Un script de limpieza por fuente |
| `scripts/process/` | Insumos derivados para el mapa mundial |
| `scripts/explore/` | Exploración por fuente, no usada directamente en la pieza |
| `scripts/check/check_figures.py` | Recalcula las cifras de la pieza y verifica que coincidan con los gráficos, el JS y el texto |
| `scripts/build/build_pieza.py` | Inyecta texto y gráficos en el esqueleto y genera las versiones publicables |
| `data/raw/` | Datos crudos de las fuentes que usa la pieza |
| `data/processed/` | Datos derivados que consume la pieza |
| `docs/` | Copia publicada por GitHub Pages |

`build_pieza.py` genera dos versiones: `pieza_site.html`, con nombre y link al repo (la que va a `docs/`), y `pieza_site_anon.html`, anónima para la entrega al concurso. La anónima no se versiona.

## Fuentes

- **SAT**, Sistema de Alerta Temprana de Suicidios (Ministerio de Seguridad), 2017-2024: [datos.gob.ar](https://datos.gob.ar/dataset/suicidios-sistema-de-alerta-temprana-estadisticas-criminales-en-la-republica-argentina)
- **DEIS**, defunciones por causa CIE-10 (Ministerio de Salud), 2017-2024: [argentina.gob.ar](https://www.argentina.gob.ar/salud/deis/datos/defunciones)
- **ENFR**, Encuesta Nacional de Factores de Riesgo (INDEC), 2018: [indec.gob.ar](https://www.indec.gob.ar/indec/web/Nivel4-Tema-4-32-68)
- **EMSE**, Encuesta Mundial de Salud Escolar (Ministerio de Salud), 2018: [datos.gob.ar](https://datos.gob.ar/dataset/base-de-datos-de-la-3-encuesta-mundial-de-salud-escolar-emse-con-resultados-nacionales-argentin)
- **Censo Nacional 2022** (INDEC), población por provincia: [censo.gob.ar](https://censo.gob.ar/)
- **OMS**, tasas de suicidio estandarizadas por edad, 2021: [Global Health Observatory](https://www.who.int/data/gho/data/indicators/indicator-details/GHO/age-standardized-suicide-rates-(per-100-000-population))

La lista completa, con las cifras que se toman de terceros, está en el pie de la pieza (`content/footer.json`).

## Licencia

El código (`scripts/`, `output/pieza.js`, `output/pieza.css` y el template) está bajo licencia [MIT](LICENSE). Los datos crudos pertenecen a sus fuentes y se redistribuyen bajo sus términos. El texto, los gráficos y el video de la pieza son © Agustín Roca, todos los derechos reservados.
