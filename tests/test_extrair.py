import io
import json
from datetime import date, datetime

import pytest
from urllib.parse import unquote

from pipeline import extrair


def test_url_no_formato_da_api():
    url = unquote(extrair.url_periodo("USD", date(2026, 1, 2), date(2026, 3, 31)))
    assert url.startswith("https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/odata/CotacaoMoedaPeriodo(")
    assert "@moeda='USD'" in url
    assert "@dataInicial='01-02-2026'" in url and "@dataFinalCotacao='03-31-2026'" in url
    assert "$format=json" in url


def test_janelas_cobrem_o_periodo_sem_buraco():
    partes = list(extrair.janelas(date(2025, 1, 1), date(2026, 12, 31), dias=180))
    assert partes[0][0] == date(2025, 1, 1) and partes[-1][1] == date(2026, 12, 31)
    for (_, fim), (inicio, _) in zip(partes, partes[1:]):
        assert (inicio - fim).days == 1


def test_converter():
    linha = extrair.converter("EUR", [{
        "paridadeCompra": 1.16, "paridadeVenda": 1.16, "cotacaoCompra": 6.2, "cotacaoVenda": 6.2006,
        "dataHoraCotacao": "2026-12-01 13:06:02.502", "tipoBoletim": "Fechamento PTAX"}])[0]
    assert linha["moeda"] == "EUR"
    assert linha["data_hora"] == datetime(2026, 12, 1, 13, 6, 2, 502000)
    assert linha["cotacao_venda"] == 6.2006


def test_baixar_tenta_de_novo(monkeypatch):
    monkeypatch.setattr(extrair.time, "sleep", lambda s: None)
    chamadas = []

    def abrir(url, timeout):
        chamadas.append(url)
        if len(chamadas) == 1:
            raise OSError("conexão caiu")
        corpo = {"value": [{"cotacaoCompra": 5.0, "cotacaoVenda": 5.01, "dataHoraCotacao": "2026-12-01 13:00:00.000", "tipoBoletim": "Fechamento PTAX"}]}
        return io.BytesIO(json.dumps(corpo).encode())

    linhas = extrair.baixar("USD", date(2026, 12, 1), date(2026, 12, 1), abrir=abrir)
    assert len(chamadas) == 2 and len(linhas) == 1


def test_baixar_desiste_depois_de_3(monkeypatch):
    monkeypatch.setattr(extrair.time, "sleep", lambda s: None)

    def abrir(url, timeout):
        raise OSError("fora do ar")

    with pytest.raises(OSError):
        extrair.baixar("USD", date(2026, 12, 1), date(2026, 12, 1), abrir=abrir)


def test_exemplo_tem_quatro_moedas_e_fechamento_todo_dia():
    linhas = extrair.exemplo()
    assert {l["moeda"] for l in linhas} == set(extrair.MOEDAS)
    fechamentos = [l for l in linhas if l["tipo_boletim"].startswith("Fechamento") and l["moeda"] == "USD"]
    assert len(fechamentos) == len({l["data_hora"].date() for l in linhas if l["moeda"] == "USD"})
