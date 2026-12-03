from pathlib import Path
import pandas as pd

ACTIVITY_DIR = Path(__file__).resolve().parents[1]
INPUT_FILE = ACTIVITY_DIR / "data" / "superstore_orders.csv.gz"
OUTPUT_FILE_A = ACTIVITY_DIR / "submission" / "profitability_summary.csv"
OUTPUT_FILE_B = ACTIVITY_DIR / "submission" / "discount_summary.csv"
OUTPUT_FILE_C = ACTIVITY_DIR / "submission" / "priority_segments.csv"

PROFITABILITY_COLUMNS = ["lines", "orders", "sales", "profit", 
    "profit_margin", "loss_lines", "loss_line_rate", "lost_profit"]

DISCOUNT_COLUMNS = ["discount_band", "lines", "sales", "profit", 
    "profit_margin", "loss_line_rate", "lost_profit"]

SEGMENTS_COLUMNS = ["Customer Segment", "Product Category", "lines", 
    "sales", "profit", "profit_margin", "lost_profit"]

def categorize_discount(discount):
    match discount:
      case x if x == 0.00: return "0%"
      case x if x <= 0.05: return "1%-5%"
      case x if x <= 0.10: return "6%-10%"
      case _: return "más de 10%"

def loss_lines_aggregator(series):
    return series.apply(lambda x: 1 if x > 0.0 else 0).astype("int64").sum()

def pregunta_01() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    df = pd.read_csv(INPUT_FILE, sep=";", compression="gzip", encoding="utf-8")

    for num_col in ["Discount", "Profit", "Sales"]:
        df[num_col] = df[num_col].str.replace(",", ".").astype("float64")

    df["discount_band"] = df["Discount"].apply(categorize_discount)

    df["loss"] = df["Profit"].apply(lambda x: abs(x) if x < 0.0 else 0.0).astype("float64")

    lines = len(df)
    orders = len(df["Order ID"].drop_duplicates())
    sales = df["Sales"].sum()
    profit = df["Profit"].sum()
    profit_margin = profit / sales
    loss_lines = len(df[df["loss"] > 0.0])
    loss_line_rate = loss_lines / lines
    lost_profit = df["loss"].sum()

    profitability_df = pd.DataFrame(
        [[lines,orders,sales,profit,profit_margin,loss_lines,loss_line_rate,lost_profit]],
        columns=PROFITABILITY_COLUMNS
    )

    discount_df = df.groupby("discount_band", as_index=False).agg(
        lines=("Row ID", "size"),
        sales=("Sales", sum),
        profit=("Profit", sum),
        loss_lines=("loss", loss_lines_aggregator),
        lost_profit=("loss", sum)
    )
    discount_df["profit_margin"] = discount_df["profit"] / discount_df["sales"]
    discount_df["loss_line_rate"] = discount_df["loss_lines"] / discount_df["lines"]

    discount_df = discount_df[DISCOUNT_COLUMNS]

    segments_df = df.groupby(["Customer Segment", "Product Category"]).filter(lambda group: len(group) >= 100)
    segments_df = segments_df.groupby(["Customer Segment", "Product Category"], as_index=False).agg(
        lines=("Row ID", "size"),
        sales=("Sales", sum),
        profit=("Profit", sum),
        lost_profit=("loss", sum)
    )
    segments_df["profit_margin"] = segments_df["profit"] / segments_df["sales"]

    segments_df = segments_df.sort_values(by="lost_profit", ascending=False).reset_index()

    segments_df = segments_df[SEGMENTS_COLUMNS].iloc[0:5,:]

    return (profitability_df, discount_df, segments_df)

profitability_df, discount_df, segments_df = pregunta_01()

profitability_df.to_csv(OUTPUT_FILE_A, sep=",", index=False, encoding="utf-8")
discount_df.to_csv(OUTPUT_FILE_B, sep=",", index=False, encoding="utf-8")
segments_df.to_csv(OUTPUT_FILE_C, sep=",", index=False, encoding="utf-8")

"""
Una cadena de suministros de oficina vende mucho, pero la gerencia
sospecha que parte de esas ventas no deja utilidad. El archivo
"data/superstore_orders.csv.gz" tiene una fila por línea de pedido, con
el número de pedido ("Order ID"), las ventas ("Sales"), la utilidad
("Profit"), el descuento aplicado ("Discount", como proporción), el
segmento del cliente ("Customer Segment") y la categoría del producto
("Product Category"). Una utilidad negativa significa que la línea se
vendió con pérdida.

Use estas definiciones:

- Margen ("profit_margin"): utilidad sobre ventas.
- Línea con pérdida: una línea cuya utilidad es negativa.
- "loss_line_rate": la proporción de líneas con pérdida.
- "lost_profit": la suma de las pérdidas de las líneas con pérdida,
escrita como número positivo.
- Rango de descuento ("discount_band"): "0%" si no hubo descuento,
"1%-5%" si fue mayor que 0 y hasta 5 %, "6%-10%" si fue mayor que 5 % y
hasta 10 %, y "más de 10%" en otro caso.

Genere tres archivos en "submission/", sin el índice de Pandas y con las
columnas en el orden indicado:

1. "profitability_summary.csv", con una sola fila: "lines" (cantidad de
   líneas), "orders" (pedidos distintos), "sales", "profit",
   "profit_margin", "loss_lines" (cantidad de líneas con pérdida),
   "loss_line_rate" y "lost_profit".

2. "discount_summary.csv", con una fila por rango de descuento, en el
   orden en que se definieron arriba: "discount_band", "lines", "sales",
   "profit", "profit_margin", "loss_line_rate" y "lost_profit".

3. "priority_segments.csv", con los cinco segmentos segmento–categoría
   que más utilidad pierden: "Customer Segment", "Product Category",
   "lines", "sales", "profit", "profit_margin" y "lost_profit". Considere
   solamente segmentos con al menos 100 líneas y ordénelos por
   "lost_profit" de mayor a menor.

La función también debe retornar las tres tablas, en el mismo orden.

Ejemplo del formato de "discount_summary.csv":

   discount_band,lines,sales,profit,profit_margin,loss_line_rate,...
   0%,166,170539.05,29472.3789,0.1728,0.488,...
   ...
"""
