import pandas as pd
import great_expectations as gx
from src.expectations.suite_weather import build_suite

def _make_valid_df() -> pd.DataFrame:
    return pd.DataFrame([
        {"city": "São Paulo", "temp": 25.0, "humidity": 60, "pressure": 1013, "condition": "Clear", "ingested_at": "2026-01-01 12:00:00"},
        {"city": "Curitiba", "temp": 15.0, "humidity": 80, "pressure": 1020, "condition": "Clouds", "ingested_at": "2026-01-01 12:00:00"},
        {"city": "Salvador", "temp": 30.0, "humidity": 75, "pressure": 1010, "condition": "Rain", "ingested_at": "2026-01-01 12:00:00"},
    ])


def _make_invalid_df() -> pd.DataFrame:
    return pd.DataFrame([
        {"city": None, "temp": 25.0, "humidity": 60, "pressure": 1013, "condition": "Clear", "ingested_at": "2026-01-01 12:00:00"},
        {"city": "Curitiba", "temp": 999.0, "humidity": 150, "pressure": 1020, "condition": None, "ingested_at": "2026-01-01 12:00:00"},
    ])


def _run_validation(df: pd.DataFrame) -> bool:
    context = gx.get_context(mode="ephemeral")

    data_source = context.data_sources.add_pandas(name="test_source")
    data_asset = data_source.add_dataframe_asset(name="test_data")
    batch_def = data_asset.add_batch_definition_whole_dataframe(name="full")

    suite = build_suite(context)

    validation_def = context.validation_definitions.add(
        gx.ValidationDefinition(
            name="test_validation",
            data=batch_def,
            suite=suite,
        )
    )

    checkpoint = context.checkpoints.add(
        gx.Checkpoint(
            name="test_checkpoint",
            validation_definitions=[validation_def],
        )
    )

    result = checkpoint.run(batch_parameters={"dataframe": df})
    return result.success


class TestWeatherContract:
    def test_valid_data_passes(self):
        """Dados dentro do contrato devem passar todas as expectativas."""
        df = _make_valid_df()
        assert _run_validation(df) is True

    def test_invalid_data_fails(self):
        """Dados corrompidos devem falhar a validação."""
        df = _make_invalid_df()
        assert _run_validation(df) is False

    def test_humidity_out_of_range_fails(self):
        """Umidade acima de 100 deve violar o contrato."""
        df = _make_valid_df()
        df.loc[0, "humidity"] = 150
        assert _run_validation(df) is False

    def test_temperature_out_of_range_fails(self):
        """Temperatura acima de 60°C deve violar o contrato."""
        df = _make_valid_df()
        df.loc[0, "temp"] = 999.0
        assert _run_validation(df) is False

    def test_null_city_fails(self):
        """Cidade nula deve violar o contrato."""
        df = _make_valid_df()
        df.loc[0, "city"] = None
        assert _run_validation(df) is False

    def test_pressure_out_of_range_fails(self):
        """Pressão fora da faixa histórica deve violar o contrato."""
        df = _make_valid_df()
        df.loc[0, "pressure"] = 200  # impossível
        assert _run_validation(df) is False
