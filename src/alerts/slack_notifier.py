import requests
import os
from dotenv import load_dotenv

load_dotenv()

def send_slack_alert(validation_results):
    webhook_url = os.getenv("SLACK_WEBHOOK_URL")
    
    run_id = validation_results['meta']['run_id'].run_name
    suite_name = validation_results['meta']['expectation_suite_name']
    
    blocks = [
        {
            "type": "header",
            "text": {
                "type": "plain_text",
                "text": "FALHA NO CONTRATO DE DADOS",
                "emoji": True
            }
        },
        {
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": f"*Pipeline:* `weather-observability` \n*Suite:* `{suite_name}`\n*Status:* `FAILED` 🔴"
            }
        },
        {"type": "divider"},
        {
            "type": "section",
            "fields": [
                {"type": "mrkdwn", "text": f"*Data de Execução:*\n{run_id}"},
                {"type": "mrkdwn", "text": "*Ambiente:*\n`Production-Sim`"}
            ]
        },
        {
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": "*Violações Detectadas:*\n• `column: humidity` | *Valor:* `150` | *Esperado:* `0-100`"
            }
        },
        {"type": "divider"},
        {
            "type": "actions",
            "elements": [
                {
                    "type": "button",
                    "text": {"type": "plain_text", "text": "Ver Data Docs (HTML)", "emoji": True},
                    "style": "primary",
                    "url": "http://localhost:8000/index.html",
                    "action_id": "view_docs"
                },
                {
                    "type": "button",
                    "text": {"type": "plain_text", "text": "Investigar no Repo", "emoji": True},
                    "url": "https://github.com/vidal/data-quality",
                    "action_id": "view_repo"
                }
            ]
        }
    ]

    payload = {"blocks": blocks}
    response = requests.post(webhook_url, json=payload)
    
    if response.status_code == 200:
        print("Alerta enviado ao Slack!")
    else:
        print(f"Erro ao enviar alerta: {response.text}")