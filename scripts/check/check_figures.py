"""
Recalcula desde data/clean/ cada cifra que publica la pieza y verifica que
aparezca, tal cual, donde la pieza la muestra: los graficos de assets/svg/,
los datos de los pictogramas en output/pieza.js, los contadores del template
y el texto de content/*.json. Falla (exit 1) si alguna no coincide.

Los graficos y esas cifras estan escritos a mano (no los genera ningun
script), asi que esto es lo que asegura que sigan saliendo de los datos.
No cubre las cifras de terceros citadas en el texto (Infobae, IHME, Lancet).

Requiere data/clean/ (correr antes scripts/clean/*.py, o `make clean-data`).

Uso:
    python scripts/check/check_figures.py
"""
import re
import sys
from pathlib import Path

import pandas as pd

CLEAN = Path("data/clean")
SVG = Path("assets/svg")


def read(path: str | Path) -> str:
    # Espacios normalizados, para no depender de la alineacion del JS.
    text = re.sub(r"[ \t]+", " ", Path(path).read_text(encoding="utf-8"))
    return re.sub(r":\s*\{", ": {", text)


SOURCES = {
    "anio": read(SVG / "chart_casos_por_anio.svg"),
    "mes": read(SVG / "chart_casos_por_mes.svg"),
    "hora": read(SVG / "chart_casos_por_hora.svg"),
    "franja": read(SVG / "chart_variacion_franja_etaria.svg"),
    "ansiedad": read(SVG / "chart_ansiedad_por_ingreso.svg"),
    "js": read("output/pieza.js"),
    "template": read("output/pieza_template.html"),
    "parte1": read("content/parte1.json"),
    "parte3": read("content/parte3.json"),
}

failures: list[str] = []
n_checks = 0


def expect(source: str, text: str) -> None:
    global n_checks
    n_checks += 1
    if text not in SOURCES[source]:
        failures.append(f"{source}: falta {text!r}")


def miles(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def dec1(x: float, sign: bool = False) -> str:
    return (f"{x:+.1f}" if sign else f"{x:.1f}").replace(".", ",")


def wpct(mask: pd.Series, weight: pd.Series, valid: pd.Series) -> float:
    return weight[valid & mask].sum() / weight[valid].sum() * 100


# --- SAT (Ministerio de Seguridad), 2017-2024 ---------------------------------
sat = pd.read_csv(CLEAN / "SAT-SS-BU_2017-2024_clean.csv", low_memory=False)
SEX = {"Masculino": "masc", "Femenino": "fem", "Sin determinar": "sindet"}
sat["sexo"] = sat["suicida_sexo"].map(SEX)
if sat["sexo"].isna().any():
    failures.append(f"SAT: valores de sexo no previstos: {sorted(sat.loc[sat['sexo'].isna(), 'suicida_sexo'].unique())}")


def franja(tramo: object) -> str:
    if not isinstance(tramo, str) or not tramo[0].isdigit():
        return "sindet"
    desde = int(re.match(r"\d+", tramo).group())
    for tope, nombre in [(20, "0-19"), (35, "20-34"), (50, "35-49"), (65, "50-64")]:
        if desde < tope:
            return nombre
    return "65+"


sat["franja"] = sat["suicida_tr_edad"].map(franja)

total = len(sat)
expect("template", f'data-count="{total}"')
expect("js", f"total: {total},")
by_sex = sat["sexo"].value_counts()
expect("js", f"bySex: {{ masc: {by_sex['masc']}, fem: {by_sex['fem']}, sindet: {by_sex['sindet']} }}")
cross = pd.crosstab(sat["franja"], sat["sexo"])
for f in ["0-19", "20-34", "35-49", "50-64", "65+", "sindet"]:
    c = cross.loc[f]
    expect("js", f"'{f}': {{ masc: {c['masc']}, fem: {c['fem']}, sindet: {c['sindet']} }}")

por_anio = sat.groupby("anio").size()
for anio, n in por_anio.items():
    expect("anio", f"SAT {anio}: {miles(n)}")
expect("parte1", f"SAT, 2023: {miles(por_anio[2023])} casos")
expect("template", f'data-count="{round(por_anio[2023] / 365)}"')
expect("parte1", f"subieron un {round((por_anio[2023] / por_anio[2021] - 1) * 100)}%")

MESES = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]
por_mes = sat.groupby("mes").size()
for mes, n in por_mes.items():
    expect("mes", f"{MESES[mes - 1]}: {miles(n)}")

hora = sat["hora_hecho"].astype(str)
por_hora = hora.str[:2].astype(int).value_counts()
exactas_00 = int((hora == "00:00:00").sum())
expect("hora", f"Exactamente 00:00:00: {miles(exactas_00)} casos")
expect("hora", f"00:00, sin ser exactamente 00:00:00: {miles(por_hora[0] - exactas_00)} casos")
for h in range(1, 24):
    expect("hora", f"{h:02d}:00: {miles(por_hora[h])}")

anio_franja = pd.crosstab(sat["franja"], sat["anio"])
for f in ["0-19", "20-34", "35-49", "50-64", "65+"]:
    variacion = (anio_franja.loc[f, 2024] / anio_franja.loc[f, 2017] - 1) * 100
    expect("franja", f"{f}: {dec1(variacion, sign=True)}% (2017 a 2024)")

# --- DEIS (Ministerio de Salud), 2017-2024 -----------------------------------
deis = pd.concat(
    pd.read_csv(p, dtype=str).assign(anio=int(re.search(r"\d{4}", p.name).group()))
    for p in sorted((CLEAN / "deis").glob("defweb_*_clean.csv"))
)
deis["n"] = pd.to_numeric(deis["CUENTA"])
causa = deis["CAUSA"].str[:3]
suicidio = causa.between("X60", "X84")
indeterminada = causa.between("Y10", "Y34")
for anio, n in deis[suicidio].groupby("anio")["n"].sum().items():
    expect("anio", f"DEIS {anio}: {miles(n)}")
expect("template", f'data-count="{deis.loc[suicidio, "n"].sum()}"')
expect("template", f'data-count="{deis.loc[indeterminada, "n"].sum()}"')

# --- ENFR 2018 (INDEC): ansiedad/depresion hoy, ponderado con wf1p -----------
enfr = pd.read_csv(CLEAN / "enfr/enfr_2018_clean.csv", low_memory=False)
w = pd.to_numeric(enfr["wf1p"], errors="coerce")
bisg06 = pd.to_numeric(enfr["bisg06"], errors="coerce")
quintil = pd.to_numeric(enfr["quintil_uc"], errors="coerce")
respondio = bisg06.isin([1, 2, 3])
ansiedad = bisg06.isin([2, 3])
expect("parte1", f"**{dec1(wpct(ansiedad, w, respondio))}%**")
for q in range(1, 6):
    etiqueta = {1: "Quintil 1 (más pobre)", 5: "Quintil 5 (más rico)"}.get(q, f"Quintil {q}")
    expect("ansiedad", f"{etiqueta}: {dec1(wpct(ansiedad, w, respondio & (quintil == q)))}%")

# --- EMSE 2018 (Ministerio de Salud), ponderado con weight -------------------
emse = pd.read_csv(CLEAN / "emse/emse_2018_clean.csv", low_memory=False)
w = emse["weight"]
expect("js", f"total: {len(emse)},")
expect("parte3", f"{miles(len(emse))} estudiantes")
for col, cond in [("q24", emse["q24"] == 1), ("q25", emse["q25"] == 1), ("q26", emse["q26"].isin([2, 3, 4, 5]))]:
    expect("template", f'data-count="{round(wpct(cond, w, emse[col].notna()))}" data-suffix="%"')

idea = emse["q24"] == 1
intento = emse["q26"].isin([2, 3, 4, 5])
resultados = {"intento": intento, "idea_sin": idea & ~intento, "ninguno": ~idea & ~intento}
base = emse["q24"].notna() & emse["q26"].notna()


def emse_row(grupo: pd.Series, valid: pd.Series) -> str:
    return ", ".join(f"{k}: {wpct(grupo & m, w, valid):.6f}" for k, m in resultados.items())


todos = pd.Series(True, index=emse.index)
expect("js", f"none: {{ {emse_row(todos, base)} }}")
for codigo, clave in [(1, "masc"), (2, "fem")]:
    expect("js", f"{clave}: {{ {emse_row(emse['q2'] == codigo, base & emse['q2'].notna())} }}")
SOLEDAD = ["nunca", "rara_vez", "algunas_veces", "casi_siempre", "siempre"]
for codigo, clave in enumerate(SOLEDAD, start=1):
    expect("js", f"{clave}: {{ {emse_row(emse['q22'] == codigo, base & emse['q22'].notna())} }}")

# -----------------------------------------------------------------------------
if failures:
    print(f"{len(failures)} de {n_checks} cifras no coinciden con los datos:")
    print("\n".join(f"  - {f}" for f in failures))
    sys.exit(1)
print(f"OK: las {n_checks} cifras de la pieza coinciden con data/clean/.")
