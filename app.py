import os
import subprocess
import sys
import time
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.rule import Rule

os.environ["PYTHONIOENCODING"] = "utf-8"
if sys.platform == "win32":
    os.environ["PYTHONUTF8"] = "1"
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

console = Console()

def run_step(command: list[str], description: str, expect_fail: bool = False) -> tuple[bool, str, str]:
    """
    Executa um comando e mostra o progresso.
    Retorna (success, stdout, stderr).
    """
    console.print(f"\n[bold blue]▸[/bold blue] {description}")

    with console.status("[dim]Executando...[/dim]", spinner="dots"):
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            cwd=os.path.dirname(os.path.abspath(__file__)),
            encoding="utf-8",
            errors="replace",
        )

    success = result.returncode == 0

    if expect_fail:
        if result.returncode == 1:
            console.print("[bold green]  ✓[/bold green] Falha detectada corretamente (comportamento esperado)")
            return True, result.stdout, result.stderr
        elif result.returncode == 0:
            console.print("[bold yellow]  ⚠[/bold yellow] Esperava falha mas passou — verifique os dados")
            return False, result.stdout, result.stderr
    
    if success:
        console.print("[bold green]  ✓[/bold green] Concluído com sucesso")
    else:
        console.print("[bold red]  ✗[/bold red] Falhou")

    return success, result.stdout, result.stderr


def print_output_lines(stdout: str, prefix: str = "    ", max_lines: int = 15):
    """Imprime as linhas relevantes do stdout de forma formatada."""
    lines = [l.strip() for l in stdout.strip().splitlines() if l.strip()]
    lines = [l for l in lines if "Calculating Metrics" not in l and "it/s]" not in l]
    
    if not lines:
        return

    for line in lines[-max_lines:]:
        # Colorir baseado no conteúdo
        if "✓" in line or "PASS" in line or "passed" in line:
            console.print(f"{prefix}[green]{line}[/green]")
        elif "✗" in line or "FAIL" in line or "VIOLADO" in line or "ERROR" in line:
            console.print(f"{prefix}[red]{line}[/red]")
        elif "WARNING" in line or "⚠" in line or "💉" in line:
            console.print(f"{prefix}[yellow]{line}[/yellow]")
        elif "INFO" in line:
            console.print(f"{prefix}[dim]{line}[/dim]")
        else:
            console.print(f"{prefix}{line}")


def check_env() -> bool:
    """Verifica se o .env existe e tem as variáveis necessárias."""
    env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    
    if not os.path.exists(env_path):
        console.print(Panel(
            "[bold red]Arquivo .env não encontrado![/bold red]\n\n"
            "Copie o template e configure suas chaves:\n"
            "[cyan]  cp .env.example .env[/cyan]\n"
            "[cyan]  # Edite .env com sua API key da OpenWeather[/cyan]",
            title="⚠ Configuração",
            border_style="red",
        ))
        return False

    from dotenv import load_dotenv
    load_dotenv(env_path)

    missing = []
    if not os.getenv("OPENWEATHER_API_KEY") or os.getenv("OPENWEATHER_API_KEY") == "your_api_key_here":
        missing.append("OPENWEATHER_API_KEY")
    if not os.getenv("DUCKDB_PATH"):
        missing.append("DUCKDB_PATH")

    if missing:
        console.print(Panel(
            f"[bold red]Variáveis obrigatórias ausentes no .env:[/bold red]\n"
            + "\n".join(f"  • [cyan]{v}[/cyan]" for v in missing),
            title="⚠ Configuração",
            border_style="red",
        ))
        return False

    # Slack é opcional — apenas avisa
    if not os.getenv("SLACK_WEBHOOK_URL") or "YOUR" in os.getenv("SLACK_WEBHOOK_URL", ""):
        console.print("[dim]  ℹ SLACK_WEBHOOK_URL não configurado — alertas Slack serão pulados[/dim]")

    return True


def get_python() -> str:
    """Retorna o caminho do Python do venv se existir, senão o atual."""
    venv_python = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".venv", "Scripts", "python.exe")
    if os.path.exists(venv_python):
        return venv_python
    
    venv_python_unix = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".venv", "bin", "python")
    if os.path.exists(venv_python_unix):
        return venv_python_unix

    return sys.executable

def main():
    python = get_python()
    results = {}

    console.print()
    console.print(Panel.fit(
        "[bold white]OBSERVABILIDADE DE DADOS[/bold white]\n"
        "[dim]Great Expectations · DuckDB · Slack Alerts[/dim]",
        border_style="magenta",
        padding=(1, 4),
    ))

    console.print(Rule("[bold]Verificando Pré-requisitos[/bold]", style="blue"))

    if not check_env():
        sys.exit(1)
    console.print("[bold green]  ✓[/bold green] Variáveis de ambiente configuradas")

    console.print(Rule("[bold]Step 1 · Ingestão de Dados[/bold]", style="cyan"))
    console.print("[dim]  Coletando dados climáticos de 5 cidades brasileiras via OpenWeather API[/dim]")

    ok, stdout, stderr = run_step(
        [python, "src/pipeline/ingest_weather.py"],
        "Ingerindo dados → DuckDB (raw_weather)"
    )
    print_output_lines(stdout)
    results["Ingestão (API → DuckDB)"] = ok

    if not ok:
        console.print(Panel(
            "[bold red]Ingestão falhou. Verifique sua OPENWEATHER_API_KEY no .env[/bold red]\n\n"
            f"[dim]{stderr[:300]}[/dim]",
            title="Erro",
            border_style="red",
        ))
        sys.exit(1)

    console.print(Rule("[bold]Step 2 · Validação do Contrato (dados reais)[/bold]", style="cyan"))
    console.print("[dim]  Rodando 6 expectativas do contrato contra os dados ingeridos[/dim]")

    ok, stdout, stderr = run_step(
        [python, "src/expectations/checkpoint.py"],
        "Validando contrato de dados"
    )
    print_output_lines(stdout)
    results["Validação (dados reais)"] = ok

    console.print(Rule("[bold]Step 3 · Demonstração de Falha (--inject-error)[/bold]", style="cyan"))
    console.print("[dim]  Injetando dados corrompidos para demonstrar o fluxo de alerta[/dim]")
    console.print("[dim]  → humidity=150, city=NULL, temp=999°C[/dim]")

    ok, stdout, stderr = run_step(
        [python, "src/expectations/checkpoint.py", "--inject-error"],
        "Forçando violação do contrato",
        expect_fail=True,
    )
    print_output_lines(stdout)
    results["Detecção de falha (inject-error)"] = ok

    console.print(Rule("[bold]Step 4 · Testes Unitários[/bold]", style="cyan"))
    console.print("[dim]  Validando o contrato com DataFrames sintéticos (sem API, sem DuckDB)[/dim]")

    ok, stdout, stderr = run_step(
        [python, "-m", "pytest", "tests/", "-v", "--tb=short", "--no-header"],
        "Rodando pytest"
    )
    print_output_lines(stdout)
    results["Testes unitários (pytest)"] = ok

    console.print()
    console.print(Rule("[bold]Resumo[/bold]", style="magenta"))

    table = Table(show_header=True, header_style="bold white", border_style="dim")
    table.add_column("Etapa", style="white", min_width=35)
    table.add_column("Status", justify="center", min_width=10)

    all_passed = True
    for step, passed in results.items():
        status = "[bold green]✅ PASS[/bold green]" if passed else "[bold red]❌ FAIL[/bold red]"
        table.add_row(step, status)
        if not passed:
            all_passed = False

    console.print(table)

    if all_passed:
        console.print(Panel(
            "[bold green]Pipeline executado com sucesso![/bold green]\n\n"
            "[white]Artefatos gerados:[/white]\n"
            "[cyan]data/weather.duckdb[/cyan]         — dados brutos no DuckDB\n"
            "[cyan]reports/latest_validation.json[/cyan] — relatório da última validação\n\n"
            "[dim]Para rodar as transformações dbt:[/dim]\n"
            "  [cyan]cd transform && dbt run --profiles-dir .[/cyan]",
            title="Concluído",
            border_style="green",
            padding=(1, 2),
        ))
    else:
        console.print(Panel(
            "[bold red]Algumas etapas falharam.[/bold red]\n"
            "[dim]Verifique os logs acima para detalhes.[/dim]",
            title="⚠ Atenção",
            border_style="red",
        ))

    sys.exit(0 if all_passed else 1)

if __name__ == "__main__":
    main()
