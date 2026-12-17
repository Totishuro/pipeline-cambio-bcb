"""python -m pipeline carregar | transformar | painel | tudo"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

from . import carregar as carga
from . import extrair, painel

RAIZ = Path(__file__).parent.parent
DBT = RAIZ / "dbt_cambio"


def _env_dbt() -> dict:
    """Passa a mesma conexão do DATABASE_URL para o dbt."""
    url = urlparse(os.getenv("DATABASE_URL", carga.URL_PADRAO))
    return {**os.environ, "PGHOST": url.hostname or "localhost", "PGPORT": str(url.port or 5432),
            "PGUSER": url.username or "", "PGPASSWORD": url.password or "", "PGDATABASE": url.path.lstrip("/")}


def cmd_carregar(a) -> None:
    with carga.conectar() as con:
        if a.exemplo:
            linhas = extrair.exemplo()
        else:
            linhas = []
            for moeda in a.moedas:
                inicio = carga.inicio_incremental(con, moeda, date.fromisoformat(a.de))
                linhas += extrair.baixar(moeda, inicio, date.today())
                print(f"{moeda}: a partir de {inicio:%d/%m/%Y}")
        print(f"{carga.carregar(con, linhas)} boletins gravados em bruto.ptax_boletins")


def cmd_transformar(_) -> None:
    for passo in (["seed"], ["build"]):
        r = subprocess.run(["dbt", *passo, "--project-dir", str(DBT), "--profiles-dir", str(DBT)], env=_env_dbt())
        if r.returncode:
            sys.exit(r.returncode)


def cmd_painel(a) -> None:
    with carga.conectar() as con:
        print(f"Painel em {painel.gerar(con, Path(a.saida))}")


def main() -> None:
    p = argparse.ArgumentParser(prog="python -m pipeline")
    sub = p.add_subparsers(dest="comando", required=True)
    for nome in ("carregar", "tudo"):
        s = sub.add_parser(nome)
        s.add_argument("--de", default="2025-01-01", help="primeira data da carga inicial")
        s.add_argument("--moedas", nargs="+", default=extrair.MOEDAS)
        s.add_argument("--exemplo", action="store_true", help="usa os dados de exemplo em vez da API")
        s.add_argument("--saida", default="saida/painel.html")
    sub.add_parser("transformar")
    s = sub.add_parser("painel")
    s.add_argument("--saida", default="saida/painel.html")
    a = p.parse_args()

    if a.comando in ("carregar", "tudo"):
        cmd_carregar(a)
    if a.comando in ("transformar", "tudo"):
        cmd_transformar(a)
    if a.comando in ("painel", "tudo"):
        cmd_painel(a)


if __name__ == "__main__":
    main()
