import argparse
import json
import logging
import os
import sys
import duckdb
import pandas as pd
import great_expectations as gx
from dotenv import load_dotenv
from src.expectations.suite_weather import build_suite
from src.alerts.slack_notifier import send_slack_alert

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, PROJECT_ROOT)

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

REPORT_DIR = os.path.join(PROJECT_ROOT, "reports")

def _load_from_duckdb() -> pd.DataFrame:
    db_path = os.getenv("DUCKDB_PATH", "data/weather.duckdb")
    conn = duckdb.connect(db_path, read_only=True)
    df = conn.execute("SELECT * FROM raw_weather").fetchdf()
    conn.close()
    return df


def _inject_errors(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    if len(df) >= 1:
        df.loc[df.index[0], "humidity"] = 150  # viola contrato 0-100
        logger.warning("humidity=150 injetado (viola CONTRACT 3)")

    if len(df) >= 2:
        df.loc[df.index[1], "city"] = None  # viola not-null
        logger.warning("city=NULL injetado (viola CONTRACT 1)")

    if len(df) >= 3:
        df.loc[df.index[2], "temp"] = 999.0  # viola faixa -60..60
        logger.warning("temp=999 injetado (viola CONTRACT 2)")

    return df


def _extract_failures(result) -> list[dict]:
    failures = []
    for run_result in result.run_results.values():
        for exp_result in run_result.results:
            if not exp_result.success:
                config = exp_result.expectation_config
                failures.append({
                    "expectation_type": config.type,
                    "kwargs": dict(config.kwargs),
                    "details": str(exp_result.result),
                })
    return failures


def _save_report(result, passed: bool, failures: list[dict]) -> str:
    os.makedirs(REPORT_DIR, exist_ok=True)
    report_path = os.path.join(REPORT_DIR, "latest_validation.json")

    report = {
        "success": passed,
        "total_expectations": sum(
            len(rr.results) for rr in result.run_results.values()
        ),
        "failed_expectations": len(failures),
        "failures": failures,
    }

    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False, default=str)

    logger.info("Relatório salvo em: %s", report_path)
    return report_path

def run_checkpoint(inject_error: bool = False) -> bool:
    logger.info("=" * 60)
    logger.info("CHECKPOINT: Validação do Contrato de Dados")
    logger.info("=" * 60)

    df = _load_from_duckdb()
    logger.info("Dados carregados: %d registros de raw_weather", len(df))

    if df.empty:
        logger.error("Tabela raw_weather vazia. Execute a ingestão primeiro:")
        logger.error("  python src/pipeline/ingest_weather.py")
        sys.exit(1)

    if inject_error:
        logger.warning("⚠ MODO DEMO: Injetando dados corrompidos...")
        df = _inject_errors(df)

    context = gx.get_context(mode="ephemeral")

    data_source = context.data_sources.add_pandas(name="weather_source")
    data_asset = data_source.add_dataframe_asset(name="raw_weather")
    batch_def = data_asset.add_batch_definition_whole_dataframe(
        name="full_table"
    )

    suite = build_suite(context)
    logger.info("Suite '%s' carregada com %d expectativas", suite.name, len(suite.expectations))

    validation_def = context.validation_definitions.add(
        gx.ValidationDefinition(
            name="weather_validation",
            data=batch_def,
            suite=suite,
        )
    )

    checkpoint = context.checkpoints.add(
        gx.Checkpoint(
            name="weather_checkpoint",
            validation_definitions=[validation_def],
        )
    )

    logger.info("Executando validação...")
    result = checkpoint.run(batch_parameters={"dataframe": df})

    passed = result.success
    failures = _extract_failures(result)

    _save_report(result, passed, failures)

    if passed:
        logger.info("─" * 60)
        logger.info("RESULTADO: Todos os contratos satisfeitos!")
        logger.info("Dados aprovados para promoção à camada analítica.")
        logger.info("─" * 60)
    else:
        logger.error("─" * 60)
        logger.error("RESULTADO: Contrato de dados VIOLADO!")
        logger.error("%d expectativa(s) falharam:", len(failures))
        for f in failures:
            logger.error("✗ %s → %s", f["expectation_type"], f["kwargs"])
        logger.error("Dados BLOQUEADOS — não serão promovidos.")
        logger.error("─" * 60)

        try:
            send_slack_alert(failures=failures)
        except Exception as exc:
            logger.error("Falha ao enviar alerta Slack: %s", exc)

    return passed


def main():
    parser = argparse.ArgumentParser(
        description="Roda validação do contrato de dados climáticos"
    )
    parser.add_argument(
        "--inject-error",
        action="store_true",
        help="Injeta dados corrompidos para demonstrar o fluxo de alerta",
    )
    args = parser.parse_args()

    success = run_checkpoint(inject_error=args.inject_error)
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()