import pandas as pd
from pathlib import Path
import matplotlib.pyplot as plt
import seaborn as sns
from matplotlib.ticker import PercentFormatter

ACTIVITY_DIR = Path(__file__).resolve().parents[1]
INPUT_FILE = ACTIVITY_DIR / "data" / "sales.csv.gz"
OUTPUT_FILE = ACTIVITY_DIR / "submission" / "cohort_retention.csv"
OUTPUT_IMG = ACTIVITY_DIR / "submission" / "cohort_retention_heatmap.png"

COHORT_COLUMNS = ["cohort_month","period_index","active_customers","cohort_size","retention_rate"]

def to_num(month_series):
    return month_series.str.slice(5,7).apply(int).astype("int64")

def build_cohort_analysis() -> pd.DataFrame:
    df = pd.read_csv(INPUT_FILE, compression="gzip", encoding="utf-8")

    df["order_month"] = df["OrderDate"].str.slice(0,7).astype("string")

    df = df[["CustomerID", "order_month"]]

    df["cohort_month"] = df.groupby("CustomerID")["order_month"].transform(min)

    df["period_index"] = to_num(df["order_month"]) - to_num(df["cohort_month"])

    df["cohort_size"] = df.groupby("cohort_month")["CustomerID"].transform(lambda s: len(s.drop_duplicates()))

    df["active_customers"] = df.groupby(["cohort_month", "period_index"])["CustomerID"].transform(lambda s: len(s.drop_duplicates()))

    df["retention_rate"] = df["active_customers"].astype("float64") / df["cohort_size"].astype("float64")

    df = df.groupby(COHORT_COLUMNS, as_index=False)[COHORT_COLUMNS].agg("first")

    df = df.sort_values(by=["cohort_month", "period_index"], ascending=True, ignore_index=True)

    return df

df = build_cohort_analysis()

df.to_csv(OUTPUT_FILE, index=False, encoding="utf-8")

matriz_retencion = (
    df.pivot(index="cohort_month", columns="period_index", values="retention_rate")
    .sort_index()
)

fig, ax = plt.subplots(figsize=(10, 6))

sns.heatmap(
    matriz_retencion,
    annot=True,
    fmt=".1%",           
    cmap="YlGnBu",          
    vmin=0.0,
    vmax=1.0,
    linewidths=0.5,
    linecolor="white",
    mask=matriz_retencion.isna(), 
    cbar_kws={
        "label": "Tasa de retención",
        "format": PercentFormatter(xmax=1.0),
    },
    ax=ax,
)

ax.set_title("Retención de Clientes por Cohorte", fontsize=14, pad=14)
ax.set_xlabel("Período (meses desde la adquisición)", fontsize=11)
ax.set_ylabel("Cohorte (mes de adquisición)", fontsize=11)
ax.set_yticklabels(ax.get_yticklabels(), rotation=0)

plt.tight_layout()

plt.savefig(OUTPUT_IMG, dpi=300, bbox_inches="tight")
    
"""
Una tienda quiere saber si sus clientes vuelven a comprar después de su
primera compra. Para responder, agrupe a los clientes en cohortes según
el mes de su primera compra y mida, mes a mes, qué proporción de cada
cohorte vuelve a comprar. Use "data/sales.csv.gz", que tiene una fila por
orden con su cliente ("CustomerID") y su fecha ("OrderDate").

Use estas definiciones:

- "cohort_month": el mes de la primera compra del cliente, escrito como
  "AAAA-MM".
- "period_index": los meses transcurridos desde "cohort_month"; es 0 en el
  mes de la primera compra, 1 en el mes siguiente, y así sucesivamente.
- "active_customers": la cantidad de clientes distintos de la cohorte que
  compraron en ese período.
- "cohort_size": la cantidad de clientes de la cohorte, es decir, sus
  clientes activos en el período 0.
- "retention_rate": "active_customers" sobre "cohort_size".

Genere dos archivos en "submission/":

1. "cohort_retention.csv", sin el índice de Pandas, con las columnas
    "cohort_month", "period_index", "active_customers", "cohort_size" y
    "retention_rate", y una fila por cada combinación cohorte–período
    observada, ordenadas por cohorte y período.

2. "cohort_retention_heatmap.png", un mapa de calor de "retention_rate"
    con una fila por cohorte (eje vertical) y una columna por período
    (eje horizontal). Muestre los valores como porcentajes. Los períodos
    que todavía no se pueden observar para una cohorte no significan
    retención cero: déjelos vacíos en el mapa.

La función también debe retornar la tabla de retención.

Ejemplo del formato de "cohort_retention.csv":

    cohort_month,period_index,active_customers,cohort_size,retention_rate
    2022-01,0,100,100,1.0
    2022-01,1,26,100,0.26
    ...
"""