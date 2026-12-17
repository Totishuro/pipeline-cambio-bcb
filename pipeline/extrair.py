"""Extração da PTAX pela API OData pública do Banco Central (sem chave)."""

from __future__ import annotations

import json
import time
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import quote
from urllib.request import urlopen

BASE = "https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/odata"
MOEDAS = ["USD", "EUR", "GBP", "CNY"]
EXEMPLO = Path(__file__).parent / "exemplo_ptax.json"


def url_periodo(moeda: str, inicio: date, fim: date) -> str:
    # A API usa datas no formato MM-DD-AAAA entre aspas simples.
    parametros = (
        f"@moeda='{moeda}'&@dataInicial='{inicio:%m-%d-%Y}'&@dataFinalCotacao='{fim:%m-%d-%Y}'"
        "&$format=json&$select=paridadeCompra,paridadeVenda,cotacaoCompra,cotacaoVenda,dataHoraCotacao,tipoBoletim"
    )
    return f"{BASE}/CotacaoMoedaPeriodo(moeda=@moeda,dataInicial=@dataInicial,dataFinalCotacao=@dataFinalCotacao)?{quote(parametros, safe='@=&$,')}"


def janelas(inicio: date, fim: date, dias: int = 180):
    """Quebra períodos longos em pedaços menores, para não pedir anos de uma vez à API."""
    atual = inicio
    while atual <= fim:
        ate = min(atual + timedelta(days=dias - 1), fim)
        yield atual, ate
        atual = ate + timedelta(days=1)


def converter(moeda: str, registros: list[dict]) -> list[dict]:
    linhas = []
    for r in registros:
        linhas.append({
            "moeda": moeda,
            "data_hora": datetime.fromisoformat(r["dataHoraCotacao"].replace(" ", "T")),
            "tipo_boletim": r["tipoBoletim"],
            "cotacao_compra": r["cotacaoCompra"],
            "cotacao_venda": r["cotacaoVenda"],
            "paridade_compra": r.get("paridadeCompra"),
            "paridade_venda": r.get("paridadeVenda"),
        })
    return linhas


def baixar(moeda: str, inicio: date, fim: date, tentativas: int = 3, abrir=urlopen) -> list[dict]:
    linhas = []
    for de, ate in janelas(inicio, fim):
        for tentativa in range(1, tentativas + 1):
            try:
                with abrir(url_periodo(moeda, de, ate), timeout=60) as resposta:
                    linhas += converter(moeda, json.load(resposta)["value"])
                break
            except OSError:
                if tentativa == tentativas:
                    raise
                time.sleep(2 * tentativa)
    return linhas


def exemplo() -> list[dict]:
    """Dados de exemplo no mesmo formato da API, para rodar sem internet (ver README)."""
    bruto = json.loads(EXEMPLO.read_text(encoding="utf-8"))
    return [linha for moeda, registros in bruto.items() for linha in converter(moeda, registros)]
