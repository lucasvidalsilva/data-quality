import great_expectations as gx
import pandas as pd
import argparse
import os
import duckdb
import subprocess
from dotenv import load_dotenv
from src.alerts.slack_notifier import send_slack_alert

load_dotenv()

def persist_to_duckdb(df):
    db_path = os.getenv("DUCKDB_PATH", "data/weather_data.duckdb")
    con = duckdb.connect(db_path)
    con.execute("CREATE TABLE IF NOT EXISTS raw_weather AS SELECT * FROM df WHERE 1=0")
    con.execute("INSERT INTO raw_weather SELECT * FROM df")
    con.close()
    print("Camada Bronze: Dados persistidos no DuckDB.")

def run_dbt():
    print("Iniciando transformações dbt...")
    try:
        subprocess.run(["dbt", "run"], check=True)
        subprocess.run(["dbt", "test"], check=True)
        print("dbt: Transformações e testes internos concluídos.")
    except subprocess.CalledProcessError as e:
        print(f"dbt: Falha na execução. Verifique os logs do dbt.")

def run_validation():
    parser = argparse.ArgumentParser()
    parser.add_argument("--inject-error", action="store_true")
    args = parser.parse_args()

    if args.inject_error:
        print("MODO TESTE: Injetando anomalia na humidade...")
        df = pd.read_csv("data/current_weather.csv")
        df.at[0, "humidity"] = 150 
        df.to_csv("data/current_weather.csv", index=False)

    context = gx.get_context()
    df = pd.read_csv("data/current_weather.csv")
    
    ds_name = "weather_source"
    ds = context.data_sources.get(ds_name) if ds_name in context.data_sources.all() else context.data_sources.add_pandas(name=ds_name)
    asset = ds.add_dataframe_asset(name="current_batch")
    
    checkpoint = context.checkpoints.add(
        gx.Checkpoint(
            name="weather_checkpoint",
            batch_request=asset.build_batch_request(dataframe=df),
            expectation_suite_name="weather_data_contract",
        )
    )
    
    result = checkpoint.run()
    
    context.build_data_docs()
    print("Data Docs atualizados com o resultado desta execução.")

    if result.success:
        print("CONTRATO: Dados aprovados pela inspeção.")
        persist_to_duckdb(df)
        run_dbt()
    else:
        print("VIOLAÇÃO: Enviando alerta de incidente...")
        send_slack_alert(result) 
        exit(1)

if __name__ == "__main__":
    run_validation()