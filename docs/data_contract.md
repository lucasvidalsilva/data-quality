# Contrato de Dados: `raw_weather`

> Documento formal que define as garantias de qualidade que os dados
> climáticos devem cumprir antes de serem promovidos para a camada analítica.

## Metadados

| Campo | Valor |
|---|---|
| **Owner** | Time de Data Engineering |
| **Source** | OpenWeather API (free tier) |
| **Sink** | DuckDB — tabela `raw_weather` |
| **Frequência** | Sob demanda (manual) ou agendável via cron |
| **SLA** | Dados devem passar validação antes de qualquer transformação |
| **Versão** | 1.0.0 |

## Schema Esperado

| Coluna | Tipo | Nullable | Descrição |
|---|---|---|---|
| `city` | `VARCHAR` | **Não** | Nome da cidade retornado pela API |
| `temp` | `DOUBLE` | Sim | Temperatura em °C |
| `humidity` | `INTEGER` | Sim | Umidade relativa (%) |
| `pressure` | `INTEGER` | Sim | Pressão atmosférica (hPa) |
| `condition` | `VARCHAR` | **Não** | Condição climática principal |
| `ingested_at` | `TIMESTAMP` | **Não** | Momento da coleta (UTC) |

## Regras de Validação (Contratos)

### CONTRACT 1 — City Not Null
- **Coluna:** `city`
- **Regra:** Nunca pode ser nula
- **Justificativa:** `city` é a chave de partição. Sem ela, o registro não pode ser atribuído a nenhuma localidade e corrompe agregações downstream.

### CONTRACT 2 — Temperature Range
- **Coluna:** `temp`
- **Regra:** Valor entre **-60°C** e **60°C**
- **Justificativa:** Os recordes globais históricos são -89.2°C (Vostok, Antártica) e 56.7°C (Death Valley, EUA). A faixa é relaxada para cobrir qualquer cenário real enquanto detecta valores claramente corrompidos (ex: 999°C).

### CONTRACT 3 — Humidity Range
- **Coluna:** `humidity`
- **Regra:** Valor entre **0%** e **100%**
- **Justificativa:** Umidade relativa é fisicamente limitada a [0, 100]. Qualquer valor fora dessa faixa indica sensor defeituoso ou bug na API.

### CONTRACT 4 — Pressure Range
- **Coluna:** `pressure`
- **Regra:** Valor entre **870 hPa** e **1084 hPa**
- **Justificativa:** Recordes globais de pressão atmosférica ao nível do mar. Valores fora indicam dado corrompido ou unidade de medida incorreta.

### CONTRACT 5 — Condition Not Null
- **Coluna:** `condition`
- **Regra:** Nunca pode ser nula
- **Justificativa:** Condição climática é essencial para categorizações e agregações na camada marts. Sem ela, o modelo `fct_weather_summary` produz resultados incompletos.

### CONTRACT 6 — Schema Integrity
- **Colunas:** todas
- **Regra:** As colunas `city`, `temp`, `humidity`, `pressure`, `condition`, `ingested_at` devem existir
- **Justificativa:** Mudanças upstream (renomear/remover colunas na API) devem ser detectadas imediatamente, antes de quebrar os modelos dbt downstream.

## Fluxo de Violação

```
Validação falha
    ├── Dados BLOQUEADOS (não são promovidos para staging/marts)
    ├── Alerta enviado ao Slack com detalhes da violação
    └── Relatório JSON gerado em reports/latest_validation.json
```

## Histórico de Versões

| Versão | Data | Mudança |
|---|---|---|
| 1.0.0 | 2026-05-13 | Contrato inicial com 6 cláusulas |
