from pathlib import Path
import pandas as pd
import numpy as np

ACTIVITY_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = ACTIVITY_DIR / "data"
OUTPUT_FILE_A = ACTIVITY_DIR / "submission" / "client.csv"
OUTPUT_FILE_B = ACTIVITY_DIR / "submission" / "campaign.csv"
OUTPUT_FILE_C = ACTIVITY_DIR / "submission" / "economics.csv"

CLIENT_COLUMNS = ["client_id", "age", "job", "marital", 
  "education", "credit_default", "mortgage"]

CAMPAIGN_COLUMNS = ["client_id", "number_contacts", "contact_duration", 
  "previous_campaign_contacts", "previous_outcome", "campaign_outcome", "last_contact_date"]

ECONOMICS_COLUMNS = ["client_id", "cons_price_idx", "euribor_three_months"]

MONTHS = {"jan":"01", "feb":"02", "mar":"03", "apr":"04", "may":"05", "jun":"06",
  "jul":"07", "aug":"08", "sep":"09", "oct":"10", "nov":"11", "dec":"12"}

def normalize_date(date):
  y, m, d = date.split("-")
  m = MONTHS[m]
  if len(d) == 1:
    d = "0" + d
  return "-".join((y,m,d))

def clean_campaign_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
  df_clients = pd.DataFrame(columns=CLIENT_COLUMNS)
  df_campaign = pd.DataFrame(columns=CAMPAIGN_COLUMNS)
  df_economics = pd.DataFrame(columns=ECONOMICS_COLUMNS)

  for data_file in DATA_DIR.glob("*.csv.gz"):
    df = pd.read_csv(data_file, compression="gzip", encoding="utf-8")

    df["last_contact_date"] = "2022-" + df["month"] + "-" + df["day"].astype("string")
    df["last_contact_date"] = df["last_contact_date"].apply(normalize_date)
    df["job"] = df["job"].astype("string").str.removesuffix(".").str.replace("-", "_")
    df["education"] = df["education"].astype("string").str.replace(".", "_").replace("unknown", np.nan)

    y_n = lambda s: 1 if s == "yes" or s == "success" else 0
    df["mortgage"] = df["mortgage"].apply(y_n).astype("int8")
    df["credit_default"] = df["credit_default"].apply(y_n).astype("int8")
    df["previous_outcome"] = df["previous_outcome"].apply(y_n).astype("int8")
    df["campaign_outcome"] = df["campaign_outcome"].apply(y_n).astype("int8")

    df_clients = pd.concat([df_clients, df[CLIENT_COLUMNS]], axis=0)
    df_campaign = pd.concat([df_campaign, df[CAMPAIGN_COLUMNS]], axis=0)
    df_economics = pd.concat([df_economics, df[ECONOMICS_COLUMNS]], axis=0)

  return (df_clients, df_campaign, df_economics)

df_clients, df_campaign, df_economics = clean_campaign_data()
df_clients.to_csv(OUTPUT_FILE_A, index=False, encoding="utf-8")
df_campaign.to_csv(OUTPUT_FILE_B, index=False, encoding="utf-8")
df_economics.to_csv(OUTPUT_FILE_C, index=False, encoding="utf-8")

"""
Los datos de una campaña de mercadeo bancario llegaron repartidos en diez
archivos comprimidos, "data/bank-marketing-campaing-*.csv.gz", con
información mezclada del cliente, de la campaña y del contexto económico.
Su tarea es leerlos directamente desde los archivos comprimidos, sin
descomprimirlos a mano, y separarlos en tres tablas limpias.
Guarde cada tabla como un CSV sin comprimir en "submission/", sin el índice
de Pandas y con las columnas en el orden indicado:
1. "client.csv": "client_id", "age", "job", "marital", "education",
   "credit_default" y "mortgage".
   - En "job", elimine los puntos y cambie los guiones por guiones bajos.
   - En "education", cambie los puntos por guiones bajos y deje el valor
     "unknown" como faltante.
   - En "credit_default" y "mortgage", escriba 1 si el valor es "yes" y 0
     en cualquier otro caso.
2. "campaign.csv": "client_id", "number_contacts", "contact_duration",
   "previous_campaign_contacts", "previous_outcome", "campaign_outcome" y
   "last_contact_date".
   - En "previous_outcome", escriba 1 si el valor es "success" y 0 en
     cualquier otro caso.
   - En "campaign_outcome", escriba 1 si el valor es "yes" y 0 en
     cualquier otro caso.
   - Construya "last_contact_date" a partir de las columnas "month" y
     "day", usando el año 2022 y el formato "AAAA-MM-DD".
3. "economics.csv": "client_id", "cons_price_idx" y
   "euribor_three_months".
La función también debe retornar las tres tablas, en el orden "client",
"campaign" y "economics".
Ejemplo del formato de "campaign.csv":
    client_id,number_contacts,contact_duration,...,last_contact_date
    0,1,261,...,2022-05-13
    ...
"""