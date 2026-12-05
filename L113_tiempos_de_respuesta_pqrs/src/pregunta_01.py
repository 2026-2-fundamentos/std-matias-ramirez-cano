import pandas as pd
from pathlib import Path
import datetime
from numpy import nan

ACTIVITY_DIR = Path(__file__).resolve().parents[1]
INPUT_FILE_A = ACTIVITY_DIR / "data" / "historical_requests_web.csv.gz"
INPUT_FILE_B = ACTIVITY_DIR / "data" / "historical_requests_letter.csv.gz"
OUTPUT_FILE_A = ACTIVITY_DIR / "submission" / "channel_summary.csv"
OUTPUT_FILE_B = ACTIVITY_DIR / "submission" / "yearly_summary.csv"
OUTPUT_FILE_C = ACTIVITY_DIR / "submission" / "entry_day_summary.csv"

CHANNEL_COLS = ["channel", "requests", "answered", "pending", "median_business_days", "on_time_rate"]

YEARLY_COLS = ["year", "channel", "requests", "pending", "on_time_rate"]

ENTRY_DAY_COLS = ["day_name", "requests", "median_calendar_days", "median_business_days"]
   
def pregunta_01() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    df_w = pd.read_csv(INPUT_FILE_A, compression="gzip", encoding="utf-8")
    df_l = pd.read_csv(INPUT_FILE_B, compression="gzip", encoding="utf-8")

    df_w["channel"] = "web"
    df_l["channel"] = "letter"

    df = pd.concat((df_w, df_l), axis=0, ignore_index=True)
    df = df.drop_duplicates()

    business_days = []
    calendar_days = []

    for row in df[["in_date", "out_date"]].itertuples():
        if row.out_date is nan:
            business_days.append(nan)
            calendar_days.append(nan)
            continue
        in_date = datetime.date.fromisoformat(row.in_date)
        out_date = datetime.date.fromisoformat(row.out_date)
        time_delta = out_date - in_date
        days_delta = time_delta.days
        business_days_count = 0
        for i in range(1, days_delta + 1):
            in_between_date = in_date + datetime.timedelta(days=i)
            if in_between_date.isoweekday() <= 5:
                business_days_count += 1
        business_days.append(business_days_count)
        calendar_days.append(days_delta)

    df["business_days"] = business_days
    df["calendar_days"] = calendar_days

    df["on_time"] = df["business_days"].apply(lambda x: 1 if x <= 15 else 0)

    channel_df = df.groupby("channel", as_index=False, sort=True).agg(
        requests=("record_id", "size"),
        answered=("out_date", "count"),
        pending=("out_date", lambda s: s.isna().sum()),
        median_business_days=("business_days", lambda s: s.dropna().median()),
        on_time=("on_time", "sum")
    )
    channel_df["on_time_rate"] = channel_df["on_time"] / channel_df["requests"]

    channel_df = channel_df[CHANNEL_COLS]

    df["year"] = df["in_date"].str.slice(0,4).astype("int64")

    yearly_df = df.groupby(["year", "channel"], as_index=False, sort=True).agg(
        requests=("record_id", "size"),
        pending=("out_date", lambda s: s.isna().sum()),
        on_time=("on_time", "sum")
    )
    yearly_df["on_time_rate"] = yearly_df["on_time"] / yearly_df["requests"]

    yearly_df = yearly_df[YEARLY_COLS]

    df["day_number"] = df["in_date"].astype("datetime64[s]").dt.weekday

    entry_day_df = df.groupby(["day_number", "day_name"], as_index=False, sort=True).agg(
        requests=("record_id", "size"),
        median_calendar_days=("calendar_days", lambda s: s.dropna().median()),
        median_business_days=("business_days", lambda s: s.dropna().median())
    )

    entry_day_df = entry_day_df[ENTRY_DAY_COLS]

    return (channel_df, yearly_df, entry_day_df)

channel_df, yearly_df, entry_day_df = pregunta_01()
channel_df.to_csv(OUTPUT_FILE_A, index=False, encoding="utf-8")
yearly_df.to_csv(OUTPUT_FILE_B, index=False, encoding="utf-8")
entry_day_df.to_csv(OUTPUT_FILE_C, index=False, encoding="utf-8")

"""
Una entidad pública recibe peticiones, quejas, reclamos y sugerencias
(PQRS) por dos canales, la página web y las cartas, y la ley le da 15 días
hábiles para responder cada una. Su tarea es medir si la entidad cumple
ese plazo.

Los archivos "data/historical_requests_web.csv.gz" y
"data/historical_requests_letter.csv.gz" tienen una fila por solicitud
recibida entre 2016 y 2021 por cada canal, con su identificador
("record_id"), la fecha de entrada ("in_date"), el día de la semana de
entrada ("day_name") y la fecha de respuesta ("out_date"). Si "out_date"
está vacía, la solicitud todavía no ha sido respondida.

Tenga en cuenta lo siguiente:

- Algunas solicitudes aparecen repetidas: elimine las filas idénticas
  dentro de cada canal, para contar cada solicitud una sola vez. Las
  filas sin "record_id" son solicitudes válidas.
- Llame "letter" al canal de las cartas y "web" al de la página web.
- Los días hábiles de respuesta son los días de lunes a viernes
  posteriores a la fecha de entrada, hasta la fecha de respuesta
  incluida. Por ejemplo, una solicitud que entra un viernes y se responde
  el lunes siguiente tardó 1 día hábil. No considere los festivos.
- Los días calendario de respuesta son la diferencia entre la fecha de
  respuesta y la de entrada.
- Una solicitud cumple el plazo si fue respondida en 15 días hábiles o
  menos. Una solicitud pendiente no ha cumplido el plazo.
- "on_time_rate" es la proporción de solicitudes que cumplen el plazo,
  sobre el total de solicitudes, incluidas las pendientes.
- Las medianas de días se calculan solamente con las solicitudes
  respondidas.

Genere tres archivos en "submission/", sin el índice de Pandas y con las
columnas en el orden indicado:

1. "channel_summary.csv", con una fila por canal, en orden alfabético:
    "channel", "requests", "answered", "pending",
    "median_business_days" y "on_time_rate".

2. "yearly_summary.csv", con una fila por año de entrada y canal,
    ordenada por año y luego por canal: "year", "channel", "requests",
    "pending" y "on_time_rate".

3. "entry_day_summary.csv", con una fila por día de entrada, de lunes a
    domingo, con los dos canales juntos: "day_name", "requests",
    "median_calendar_days" y "median_business_days".

Observe en el tercer archivo cómo cambia la lectura del tiempo de
respuesta según se cuenten días calendario o días hábiles.

La función también debe retornar las tres tablas, en el mismo orden.

Ejemplo del formato de "channel_summary.csv":

    channel,requests,answered,pending,median_business_days,on_time_rate
    letter,28138,...
    ...
"""
