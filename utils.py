from datetime import datetime, date
import pandas as pd
import re
import psycopg2
import logging
import pandas.io.sql as psql

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def conx():
    return psycopg2.connect(
        user="usrsimo",
        password="12345",
        host="caribe1.cnsc.net",
        port="5432",
        database="simo40"
    )

def lprint(mensaje, log_dir="./logs/"):
    log_file = log_dir + "log_" + datetime.now().strftime('%Y%m%d') + ".txt"
    log = datetime.now().strftime('%Y-%h-%d-%H:%M:%S') + ', ' + mensaje + '\n'
    logger.info(log)
    with open(log_file, "a") as f:
        f.write(log)

def fConsultaScript(conexion, query):
    df = None
    try:
        df = psql.read_sql(query, conexion)
    finally:
        conexion.close()
    return df

def fInsertaRegistros(conexion, esquema, tabla, df):
    cursor = conexion.cursor()
    cols = ",".join([str(i) for i in df.columns.tolist()])
    for i, row in df.iterrows():
        sql = f"INSERT INTO {esquema}.{tabla} ({cols}) VALUES ({'%s,'*(len(row)-1)}%s)"
        cursor.execute(sql, tuple(row))
    conexion.commit()
    conexion.close()

def corregirColumnas(servicio, dfJson, idsec):
    columnas = list(map(lambda x: re.sub(r'(?<!^)(?=[A-Z])', '_', x).lower(), dfJson.columns))
    dfJson.columns = columnas
    dfJson['ejecucion_id'] = idsec
    return dfJson


def fTransformaInsert(df, table_name):
    columns = ', '.join(df.columns)
    values_list = []
    for _, row in df.iterrows():
        values = []
        for value in row:
            if pd.isna(value):
                values.append("NULL")
            elif isinstance(value, str):
                convertido = False
                for fmt in ("%d/%m/%Y", "%Y-%m-%d"):
                    try:
                        fecha = datetime.strptime(value, fmt)
                        values.append(f"'{fecha.strftime('%Y-%m-%d')}'")
                        convertido = True
                        break
                    except:
                        continue
                if not convertido:
                    if value.strip() == '':
                        values.append("NULL")
                    else:
                        values.append(f"'{value.replace("'", "")}'")
            elif isinstance(value, (date)):
                values.append(f"'{value.strftime('%Y-%m-%d')}'")
            elif isinstance(value, (datetime)):
                values.append(f"'{value.strftime('%Y-%m-%d %H:%M:%S')}'")
            else:
                values.append(str(value))
        values_list.append(f"({', '.join(values)})")
    return f"INSERT INTO {table_name} ({columns}) VALUES\n" + ",\n".join(values_list) + ";" 
