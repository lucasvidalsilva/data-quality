# 03 · Observabilidade de Dados com Great Expectations

> Dado ruim chega silencioso e estraga decisão. Contratos de qualidade e alertas automáticos previnem que lixo chegue no destino.

## Problema

Sem contratos de dados, qualquer mudança upstream (novo campo nulo, range diferente, tipo errado) propaga silenciosamente até virar bug em dashboard ou modelo de ML. Quando alguém descobre, o estrago já foi feito.

## Solução

Pipeline com camadas de validação usando **Great Expectations**. Cada registro passa por um contrato formal antes de ser promovido para a camada analítica. Falhas são bloqueadas automaticamente e geram alertas no Slack em tempo real.

```
OpenWeather API (5 cidades)
    └── Ingestion (Python → DuckDB)
        └── Great Expectations Checkpoint
            ├── PASS → dbt transform (staging → marts)
            └── FAIL → Slack Alert + JSON Report
```

## Dataset

**OpenWeather API (free tier)**
Série temporal de temperatura, umidade, pressão e condição climática para 5 cidades brasileiras: São Paulo, Rio de Janeiro, Curitiba, Salvador e Brasília.

Fonte: https://openweathermap.org/api

## Stack

| Camada | Tecnologia | Papel |
|---|---|---|
| Fonte | OpenWeather API | Dados climáticos em tempo real |
| Ingestão | Python + DuckDB | Coleta e persistência local |
| Validação | Great Expectations 1.x | Contratos de qualidade automatizados |
| Transformação | dbt Core + dbt-duckdb | staging → marts com testes |
| Alertas | Slack Incoming Webhooks | Notificação em tempo real de falhas |
| Relatórios | JSON Reports | Histórico de validações |

## Estrutura

```
data_quality/
├── src/
│   ├── pipeline/
│   │   └── ingest_weather.py       # API → DuckDB (raw_weather)
│   ├── expectations/
│   │   ├── suite_weather.py        # 6 cláusulas do contrato de dados
│   │   └── checkpoint.py           # Roda validação + alerta + relatório
│   └── alerts/
│       └── slack_notifier.py       # Slack Block Kit dinâmico
├── transform/
│   ├── dbt_project.yml
│   ├── profiles.yml
│   └── models/
│       ├── staging/                # stg_weather (view tipada)
│       └── marts/                  # fct_weather_summary (tabela fato)
├── tests/
│   └── test_expectations.py        # Testes unitários do contrato
├── docs/
│   └── data_contract.md            # Contrato formal documentado
├── reports/                        # Relatórios JSON de validação (gitignored)
├── .env.example
├── pyproject.toml
└── README.md
```

## Como Rodar

```bash
# 1. Clonar e entrar no diretório
cd data_quality

# 2. Instalar dependências
pip install -e ".[dev]"

# 3. Configurar API key + Slack Webhook
cp .env.example .env

# 4. Rodar run.py
python run.py
```

## O que este projeto demonstra

- **Contratos de dados formais** — regras documentadas e versionadas
- **Validação automatizada** — Great Expectations como gate de qualidade
- **Alertas em tempo real** — Slack notifica antes do dado ruim causar estrago
- **Pipeline defensiva** — dado corrompido é bloqueado, não propagado
- **Demonstração controlada** — flag `--inject-error` simula falha para showcase
- **Transformação segura** — dbt só roda sobre dados aprovados pelo contrato
