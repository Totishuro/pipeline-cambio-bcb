"""Precisa de um Postgres: defina TEST_DATABASE_URL (o GitHub Actions já define)."""

import os
from datetime import date, datetime

import pytest

psycopg = pytest.importorskip("psycopg")
from pipeline import carregar  # noqa: E402

URL = os.getenv("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not URL, reason="sem TEST_DATABASE_URL")


@pytest.fixture
def con():
    with psycopg.connect(URL) as c:
        carregar.preparar(c)
        c.execute("delete from bruto.ptax_boletins where moeda = 'TST'")
        c.commit()
        yield c
        c.execute("delete from bruto.ptax_boletins where moeda = 'TST'")
        c.commit()


def linha(dia, venda, tipo="Fechamento PTAX"):
    return {"moeda": "TST", "data_hora": datetime(2026, 12, dia, 13), "tipo_boletim": tipo,
            "cotacao_compra": venda - 0.001, "cotacao_venda": venda, "paridade_compra": None, "paridade_venda": None}


def contar(con):
    return con.execute("select count(*) from bruto.ptax_boletins where moeda = 'TST'").fetchone()[0]


def test_carga_repetida_nao_duplica(con):
    carregar.carregar(con, [linha(1, 5.0), linha(2, 5.1)])
    carregar.carregar(con, [linha(1, 5.0), linha(2, 5.1)])
    assert contar(con) == 2


def test_boletim_republicado_sobrescreve(con):
    carregar.carregar(con, [linha(1, 5.0)])
    carregar.carregar(con, [linha(1, 5.05)])
    assert float(con.execute("select cotacao_venda from bruto.ptax_boletins where moeda='TST'").fetchone()[0]) == 5.05


def test_inicio_incremental(con):
    assert carregar.inicio_incremental(con, "TST", date(2026, 1, 1)) == date(2026, 1, 1)
    carregar.carregar(con, [linha(15, 5.0)])
    assert carregar.inicio_incremental(con, "TST", date(2026, 1, 1)) == date(2026, 12, 10)
