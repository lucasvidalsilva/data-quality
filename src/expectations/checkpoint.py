import great_expectations as gx
import pandas as pd

def run_validation():
    context = gx.get_context()
    
    df = pd.read_csv("data/current_weather.csv")
    
    data_source = context.data_sources.add_pandas(name="weather_source")
    data_asset = data_source.add_dataframe_asset(name="current_batch")
    
    checkpoint = context.checkpoints.add(
        gx.Checkpoint(
            name="weather_checkpoint",
            batch_request=data_asset.build_batch_request(dataframe=df),
            expectation_suite_name="weather_data_contract",
        )
    )
    
    result = checkpoint.run()
    
    if result.success:
        print("DADOS APROVADOS! Movendo para o DuckDB...")
        # Aqui chamamos a função de persistência no DuckDB
    else:
        print("FALHA NO CONTRATO DE DADOS!")
        # Aqui dispararemos o alerta no Slack (próximo passo)
        print(result)

if __name__ == "__main__":
    run_validation()