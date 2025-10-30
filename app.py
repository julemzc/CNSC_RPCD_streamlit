from datetime import datetime
import streamlit as st
import pandas as pd
import requests
from utils import conx, fConsultaScript, fInsertaRegistros, fTransformaInsert, corregirColumnas, lprint

def main():
    st.title("Generador de Scripts desde el servicio de Humano 4")
    fecha_inicio = st.date_input("Fecha Inicial", value=datetime.today())
    fecha_fin = st.date_input("Fecha Final", value=datetime.today())
    if st.button("Generar Scripts para hacer el glpi"):
        with st.spinner("Procesando..."):
            progress_area = st.empty()
            try:
                lprint("inicia")
                rango = f"{fecha_inicio.strftime('%d-%m-%Y')}/{fecha_fin.strftime('%d-%m-%Y')}"
                servicio = 4
                ip = '192.168.100.130'
                serv4 = 'consultarAnotacionesRPCA'
                entidades = fConsultaScript(conx(), """
                    SELECT humano_men||'/'||humano_id as entidades
                    FROM rpcd_migracion.secretarias
                    WHERE humano_men is not null
                    ORDER BY id
                """)['entidades'].tolist()
                dfEj = pd.DataFrame([[str(servicio), '1', fecha_inicio, fecha_fin]], columns=['servicio_id', 'estado_ejecucion_id','fecha_inicial','fecha_final'])
                fInsertaRegistros(conx(), 'rpcd_migracion', 'humano_ejecucion', dfEj)
                lprint("humano_ejecucion1")
                dfEj = fConsultaScript(conx(), "SELECT * FROM rpcd_migracion.humano_ejecucion WHERE id < 1000 ORDER BY id DESC LIMIT 1")
                idsec = dfEj['id'][0]
                lprint("idsec "+str(idsec))
                df = pd.DataFrame()
                mostrar_mensaje = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                log_rows = []
                for entidad in entidades:
                    url = f'http://{ip}:8082/api/serviciomen/{serv4}/{entidad}/{rango}'
                    response = requests.get(url)
                    tiempo = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

                    if response.status_code == 200:
                        data = response.json() if 'totalItems' in response.json() else response.json()[0]
                        total = data['totalItems'] if 'totalItems' in data else 0
                        if 'datos' in data and total > 0:
                            dfJson = pd.DataFrame(data['datos'])
                            dfJson = corregirColumnas(servicio, dfJson, idsec)
                            df = pd.concat([df, dfJson], ignore_index=True)
                        mensaje = f"{tiempo} | {entidad} | {rango} | Items: {total}"
                    else:
                        total = None
                        mensaje = f"{tiempo} | {url} | Error al llamar al servicio - Código {response.status_code}"
                    mostrar_mensaje = mostrar_mensaje + '\n'+ mensaje
                    progress_area.text(mostrar_mensaje)
                    log_rows.append({ 'fecha_hora': tiempo, 'entidad': entidad, 'rango': rango, 'items': total })

                hoy = datetime.now().strftime('%Y-%m-%d')
                archivo = f"humano4_novedad_{hoy}.txt"

                dfEj['total_registros'] = df.shape[0]
                dfEj['detalle'] = f'Inserción por scripts {hoy}'

                with open(archivo, "w", encoding="utf-8") as file:
                    file.write(f"\n--I(1) rpcd_migracion.humano_ejecucion\n")
                    file.write(fTransformaInsert(dfEj, 'rpcd_migracion.humano_ejecucion'))
                    file.write(f"\n\n--I({df.shape[0]}) rpcd_migracion.humano4_novedad\n")
                    file.write(fTransformaInsert(df, 'rpcd_migracion.humano4_novedad'))

                df_log = pd.DataFrame(log_rows)
                df_log['segundos'] = pd.to_datetime(df_log['fecha_hora']).diff().dt.total_seconds().fillna(0).astype(int)
                df_log.to_excel(f'humano4_excel_{hoy}.xlsx', index=False)
                st.success(f"Scripts: {archivo} - Resumen: humano4_excel_{hoy}.xlsx")

            except Exception as e:
                st.error(f"Ocurrió un error: {e}")

if __name__ == "__main__":
    main()
