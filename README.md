# Data Quality — contratos antes da transformação

Projeto demonstrativo de qualidade de dados climáticos com Python, DuckDB, Great Expectations e modelos dbt.

**Estado:** os componentes existem e os testes unitários cobrem o contrato em memória. Ainda não há um orquestrador que conecte ingestão, validação e dbt; o Slack é opcional e o envio real não possui teste automatizado.

## Problema

Mudanças de schema, nulos e valores fora de domínio podem chegar à camada analítica sem quebrar tecnicamente um pipeline. Este projeto explicita seis regras antes da transformação:

- cidade e condição não nulas;
- temperatura entre -60 °C e 60 °C;
- umidade entre 0% e 100%;
- pressão entre 870 hPa e 1084 hPa;
- conjunto de colunas esperado.

## Componentes implementados

```mermaid
flowchart LR
    API["OpenWeather API"] --> ING["ingest_weather.py"]
    ING --> RAW["DuckDB · raw_weather"]
    RAW --> GX["Great Expectations checkpoint"]
    GX -->|PASS| READY["dados aptos para dbt"]
    GX -->|FAIL| REPORT["JSON report"]
    GX -->|FAIL e webhook configurado| SLACK["Slack"]
    READY -. execução manual .-> DBT["dbt staging + mart"]
```

O checkpoint encerra com código diferente de zero quando o contrato falha. O modo `--inject-error` altera uma cópia em memória para demonstrar o caminho de rejeição. O arquivo `reports/latest_validation.json` versionado contém um exemplo de falha com três expectativas violadas; não é histórico operacional contínuo.

## Configuração

Pré-requisitos: Python 3.10+ e uma chave da OpenWeather.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
```

O `SLACK_WEBHOOK_URL` pode ficar vazio; nesse caso o código registra que o alerta foi pulado.

## Executar por etapa

```bash
# 1. Ingestão para DuckDB
python -m src.pipeline.ingest_weather

# 2. Validação do contrato
python -m src.expectations.checkpoint

# 3. Demonstração de falha controlada
python -m src.expectations.checkpoint --inject-error

# 4. Transformações, somente depois de um PASS
cd transform
dbt run --profiles-dir .
dbt test --profiles-dir .
```

Não existe `run.py` neste repositório. A promoção ao dbt depende hoje de o operador respeitar a ordem acima; o código ainda não impede uma execução manual do dbt após falha.

## Testes

```bash
python -m pytest -q
```

Os seis testes usam DataFrames locais e confirmam cenários válidos, nulos e faixas inválidas. Eles não acessam OpenWeather, DuckDB persistente, dbt ou Slack.

## Estrutura

```text
src/pipeline/          ingestão da API para DuckDB
src/expectations/      suite e checkpoint Great Expectations
src/alerts/            notificação opcional ao Slack
transform/             projeto dbt-duckdb
tests/                 contrato unitário em memória
docs/data_contract.md  regras e justificativas
reports/               exemplo de relatório JSON
```

## Limitações e roadmap

- falta um comando único que só execute dbt após validação bem-sucedida;
- a ingestão usa HTTP, não HTTPS, para a OpenWeather;
- não há deduplicação por cidade e instante de coleta;
- alerta Slack e transformações dbt não são cobertos por testes;
- o contrato documentado aceita `temp`, `humidity` e `pressure` nulos, mas as expectations de faixa não equivalem a regras `not_null`;
- não há CI versionado.

O próximo incremento útil é um orquestrador testado que produza um run ID, preserve o relatório e bloqueie programaticamente o dbt em caso de falha.
