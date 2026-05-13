import logging
import os
from datetime import datetime, timezone
import requests
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)


def send_slack_alert(failures: list[dict]) -> bool:
    webhook_url = os.getenv("SLACK_WEBHOOK_URL")
    if not webhook_url:
        logger.warning("SLACK_WEBHOOK_URL não configurado — alerta pulado.")
        return False

    violation_lines = []
    for f in failures:
        exp_type = f.get("expectation_type", "unknown")
        human_name = exp_type.replace("expect_", "").replace("_", " ").title()
        col = f.get("kwargs", {}).get("column", "N/A")
        details = f.get("details", "")
        violation_lines.append(f"• `{col}` — {human_name}  {details}")

    violations_text = "\n".join(violation_lines) or "• Detalhes indisponíveis"
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    blocks = [
        {
            "type": "header",
            "text": {
                "type": "plain_text",
                "text": "FALHA NO CONTRATO DE DADOS",
                "emoji": True,
            },
        },
        {
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": (
                    f"*Pipeline:* `weather-observability`\n"
                    f"*Suite:* `weather_data_contract`\n"
                    f"*Status:* 🔴 `FAILED`\n"
                    f"*Timestamp:* `{timestamp}`"
                ),
            },
        },
        {"type": "divider"},
        {
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": f"*Violações Detectadas ({len(failures)}):*\n{violations_text}",
            },
        },
        {"type": "divider"},
        {
            "type": "context",
            "elements": [
                {
                    "type": "mrkdwn",
                    "text": (
                        "Dados bloqueados — não promovidos para a camada analítica. "
                        "Investigue e corrija a fonte antes de re-executar a pipeline."
                    ),
                }
            ],
        },
    ]

    payload = {"blocks": blocks}

    try:
        resp = requests.post(webhook_url, json=payload, timeout=10)
        if resp.status_code == 200:
            logger.info("Alerta enviado ao Slack com sucesso.")
            return True
        else:
            logger.error(
                "Slack respondeu com %d: %s", resp.status_code, resp.text
            )
            return False
    except requests.RequestException as exc:
        logger.error("Falha de rede ao enviar alerta Slack: %s", exc)
        return False