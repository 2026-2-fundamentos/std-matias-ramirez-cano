from pathlib import Path
import pandas as pd
import json

ACTIVITY_DIR = Path(__file__).resolve().parents[1]
INPUT_FILE = ACTIVITY_DIR / "data" / "insurance.csv.gz"
JSON_OUTPUT_FILE = ACTIVITY_DIR / "submission" / "privacy_report.json"
CSV_OUTPUT_FILE = ACTIVITY_DIR / "submission" / "insurance_published.csv"

QUASI_IDENTIFIERS = ["age", "sex", "bmi", "children", "region"]

ANON_SCHEME_A = ["age_group", "sex", "bmi_group", "children_group", "region"]

ANON_SCHEME_B = ["age_group", "sex", "bmi_group", "region"]

INFO = ["smoker", "charges"]

K_TARGET = 5

def generalize_age(age):
    match age:
      case n if n <= 29: return "18-29"
      case n if n <= 39: return "30-39"
      case n if n <= 49: return "40-49"
      case _: return "50-64"

def generalize_bmi(bmi):
    match bmi:
      case n if n < 18.5: return "bajo peso"
      case n if n < 25.0: return "normal"
      case n if n < 30.0: return "sobrepeso"
      case _: return "obesidad"

def generalize_children(children):
    match children:
      case n if n == 0: return "0"
      case n if n <= 2: return "1-2"
      case _: return "3+"

def pregunta_01():
    df_og = pd.read_csv(INPUT_FILE, compression="gzip", encoding="utf-8")

    group_size_per_row = df_og.groupby(QUASI_IDENTIFIERS).transform("size")

    original_k = int(group_size_per_row.min())

    original_unique_records = int(len(df_og[group_size_per_row == 1]))

    df_og["age_group"] = df_og["age"].apply(generalize_age)

    df_og["bmi_group"] = df_og["bmi"].apply(generalize_bmi)

    df_og["children_group"] = df_og["children"].apply(generalize_children)

    cases = [(ANON_SCHEME_A, "with_children"), (ANON_SCHEME_B, "without_children")]

    min_suppresion = len(df_og)

    selected_scheme = None

    selected_df = None

    schemes = dict()

    for case in cases:
       scheme, name = case

       schemes[name] = dict()

       df_anon = df_og[scheme + INFO].copy()

       schemes[name]["quasi_identifiers"] = scheme

       classes = df_anon.groupby(scheme).size()

       schemes[name]["equivalence_classes"] = int(len(classes))

       schemes[name]["k_before_suppression"] = int(classes.min())

       class_size_per_row = df_anon.groupby(scheme).transform("size")

       df_anon = df_anon[class_size_per_row >= K_TARGET]

       suppresed_records = int(len(df_og) - len(df_anon))

       schemes[name]["suppressed_records"] = suppresed_records

       if suppresed_records < min_suppresion:
          selected_scheme = name
          selected_df = df_anon

       schemes[name]["published_records"] = int(len(df_anon))

       classes = df_anon.groupby(scheme).agg(smoker_values=("smoker", pd.Series.nunique), records=("smoker", "size"))

       schemes[name]["published_classes"] = int(len(classes))

       classes = classes[classes["smoker_values"] == 1]

       schemes[name]["classes_without_smoker_diversity"] = int(len(classes))

       schemes[name]["records_without_smoker_diversity"] = int(classes["records"].sum())

    mean_charges_original = float(df_og["charges"].mean())
    
    mean_charges_published = float(selected_df["charges"].mean())

    smoker_rate_original = float(len(df_og[df_og["smoker"] == "yes"])) / float(len(df_og))

    smoker_rate_published = float(len(selected_df[selected_df["smoker"] == "yes"])) / float(len(selected_df))

    report = {
        "original_k":original_k,
        "original_unique_records":original_unique_records,
        "schemes":schemes,
        "selected_scheme":selected_scheme,
        "mean_charges_original":mean_charges_original,
        "mean_charges_published":mean_charges_published,
        "smoker_rate_original":smoker_rate_original,
        "smoker_rate_published":smoker_rate_published
    }

    selected_df.to_csv(CSV_OUTPUT_FILE, index=False, encoding="utf-8")

    with open(JSON_OUTPUT_FILE, mode="w", encoding="utf-8") as json_file:
       json.dump(report, json_file, indent=4, ensure_ascii=False)

    return report

pregunta_01()
    
"""
Una aseguradora quiere publicar datos de sus afiliados para que un grupo
de investigación estudie el costo de los seguros, sin que nadie pueda
reconocer a una persona. El archivo "data/insurance.csv.gz" tiene una fila
por afiliado con su edad ("age"), sexo ("sex"), índice de masa corporal
("bmi"), número de hijos ("children"), si fuma ("smoker"), región
("region") y el costo de su seguro ("charges").

El archivo no tiene nombres ni documentos, pero eso no basta: la edad, el
sexo, el índice de masa corporal, el número de hijos y la región son
cuasi-identificadores, porque combinados pueden señalar a una persona.
"smoker" es el atributo sensible que se quiere proteger.

En este laboratorio usted va a medir el riesgo de reidentificación y a
decidir qué publicar. Use estas definiciones:

- Una clase de equivalencia es un grupo de registros con los mismos
  valores en todos los cuasi-identificadores. Un conjunto de datos cumple
  k-anonimato si toda clase tiene al menos k registros. Use k = 5.
- "age_group": "18-29", "30-39", "40-49" o "50-64".
- "bmi_group": "bajo peso" (menos de 18.5), "normal" (desde 18.5 y menos
  de 25), "sobrepeso" (desde 25 y menos de 30) u "obesidad" (30 o más).
- "children_group": "0", "1-2" o "3+".

Evalúe dos esquemas de generalización:

- "with_children": "age_group", "sex", "bmi_group", "children_group" y
  "region".
- "without_children": "age_group", "sex", "bmi_group" y "region"; el
  número de hijos no se publica.

En cada esquema, suprima (no publique) los registros de las clases con
menos de 5 registros. Luego, entre las clases publicadas, identifique las
que no tienen diversidad en el atributo sensible, es decir, aquellas en
las que todos los afiliados fuman o ninguno fuma: en esas clases, saber
que alguien pertenece a ellas revela si fuma.

Escriba "submission/privacy_report.json" con estas claves:

- "original_k": el menor tamaño de clase usando los cuasi-identificadores
  originales, sin generalizar.
- "original_unique_records": cuántos registros son los únicos de su clase
  con los cuasi-identificadores originales.
- "schemes": un diccionario con una entrada por esquema ("with_children" y
  "without_children"), cada una con las claves "quasi_identifiers" (la
  lista de columnas del esquema), "equivalence_classes" (clases antes de
  suprimir), "k_before_suppression", "suppressed_records",
  "published_records", "published_classes",
  "classes_without_smoker_diversity" y
  "records_without_smoker_diversity".
- "selected_scheme": el esquema que suprime menos registros.
- "mean_charges_original" y "mean_charges_published": el costo promedio
  de todos los afiliados y el de los registros publicados con el esquema
  seleccionado.
- "smoker_rate_original" y "smoker_rate_published": la proporción de
  fumadores en ambos casos.

Escriba también "submission/insurance_published.csv", sin el índice de
Pandas, con los registros publicados del esquema seleccionado, en el
mismo orden del archivo original, y las columnas del esquema seguidas de
"smoker" y "charges".

La función también debe retornar el reporte como un diccionario.

Ejemplo del formato del reporte:

    {
      "original_k": 1,
      "original_unique_records": 1330,
      "schemes": {
        "with_children": {
          "quasi_identifiers": ["age_group", "sex", ...],
          "equivalence_classes": 278,
          ...
        },
        ...
      },
      ...
    }
"""
