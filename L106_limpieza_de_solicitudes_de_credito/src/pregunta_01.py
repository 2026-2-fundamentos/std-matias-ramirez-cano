from pathlib import Path
import pandas as pd

ACTIVITY_DIR = Path(__file__).resolve().parents[1]
INPUT_FILE = ACTIVITY_DIR / "data" / "solicitudes_de_credito.csv.gz"
OUTPUT_FILE = ACTIVITY_DIR / "submission" / "solicitudes_de_credito.csv"

def standardize_date(date):
   a, b, c = date.split("/")
   if len(a) == 1:
      return "0" + a + "/" + b + "/" + c
   elif len(a) == 4:
      return c + "/" + b + "/" + a
   else:
      return date

def pregunta_01():
    
    df = pd.read_csv(INPUT_FILE, sep=";", compression="gzip", encoding="utf-8")

    df = df.iloc[:, 1:]

    df = df.dropna(subset=["tipo_de_emprendimiento", "barrio"])

    text_columns = ["sexo", "tipo_de_emprendimiento", "idea_negocio", "barrio", "línea_credito"]
    
    for col in text_columns:
        df[col] = df[col].astype("string").str.strip().str.lower().str.removesuffix("-").str.replace("-", " ")

    df["monto_del_credito"] = df["monto_del_credito"].str.removeprefix("$ ").str.removesuffix(".00").str.replace(",", "").astype("int64")

    df["fecha_de_beneficio"] = df["fecha_de_beneficio"].apply(lambda d: standardize_date(d)).astype("string")

    df = df.drop_duplicates()

    df.to_csv(OUTPUT_FILE, sep=";", index=False, encoding="utf-8")

pregunta_01()
    
"""
El archivo `data/solicitudes_de_credito.csv.gz` contiene las solicitudes de
un programa de crédito, pero llegó sucio: tiene una columna de índice que
no pertenece a los datos, registros duplicados, registros incompletos y
valores que representan lo mismo escritos de formas distintas en los
campos de texto, las fechas, el estrato y el monto.
Su tarea es limpiarlo y guardar el resultado en
`submission/solicitudes_de_credito.csv`, usando punto y coma (`;`) como
separador y sin el índice de Pandas.
El archivo limpio debe cumplir lo siguiente:
- Contiene solamente las nueve columnas `sexo`, `tipo_de_emprendimiento`,
  `idea_negocio`, `barrio`, `estrato`, `comuna_ciudadano`,
  `fecha_de_beneficio`, `monto_del_credito` y `línea_credito`, en ese
  orden.
- Los campos de texto están en minúsculas y sus palabras separadas por
  espacios.
- `estrato` y `monto_del_credito` son números enteros, sin símbolos ni
  separadores de miles.
- Todas las fechas de `fecha_de_beneficio` usan un mismo formato, por
  ejemplo `AAAA-MM-DD`.
- No hay registros incompletos. La única excepción es
  `comuna_ciudadano`: sus valores faltantes son parte de los datos
  originales y deben conservarse.
- No hay registros duplicados.
Ejemplo del formato del archivo:
    sexo;tipo_de_emprendimiento;idea_negocio;barrio;estrato;...
    femenino;comercio;almacen de ropa en;los cerros el vergel;2;...
    ...
"""
