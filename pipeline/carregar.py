"""Carga idempotente na camada bruta do Postgres."""

from __future__ import annotations

import os
from datetime import date, timedelta

import psycopg

URL_PADRAO = "postgresql://cambio:cambio@localhost:5432/cambio"

DDL = """
create schema if not exists bruto;
create table if not exists bruto.ptax_boletins (
    moeda            text        not null,
    data_hora        timestamp   not null,
    tipo_boletim     text        not null,
    cotacao_compra   numeric(18,6) not null,
    cotacao_venda    numeric(18,6) not null,
    paridade_compra  numeric(18,6),
    paridade_venda   numeric(18,6),
    carregado_em     timestamptz not null default now(),
    primary key (moeda, data_hora, tipo_boletim)
);
"""

UPSERT = """
insert into bruto.ptax_boletins
    (moeda, data_hora, tipo_boletim, cotacao_compra, cotacao_venda, paridade_compra, paridade_venda)
values (%(moeda)s, %(data_hora)s, %(tipo_boletim)s, %(cotacao_compra)s, %(cotacao_venda)s, %(paridade_compra)s, %(paridade_venda)s)
on conflict (moeda, data_hora, tipo_boletim) do update set
    cotacao_compra = excluded.cotacao_compra,
    cotacao_venda = excluded.cotacao_venda,
    paridade_compra = excluded.paridade_compra,
    paridade_venda = excluded.paridade_venda,
    carregado_em = now()
"""


def conectar(url: str | None = None) -> psycopg.Connection:
    return psycopg.connect(url or os.getenv("DATABASE_URL", URL_PADRAO))


def preparar(con: psycopg.Connection) -> None:
    con.execute(DDL)
    con.commit()


def carregar(con: psycopg.Connection, linhas: list[dict]) -> int:
    preparar(con)
    with con.cursor() as cur:
        cur.executemany(UPSERT, linhas)
    con.commit()
    return len(linhas)


def inicio_incremental(con: psycopg.Connection, moeda: str, padrao: date, folga_dias: int = 5) -> date:
    """Recomeça alguns dias antes do último carregado: o BC pode republicar um boletim."""
    preparar(con)
    ultimo = con.execute("select max(data_hora)::date from bruto.ptax_boletins where moeda = %s", (moeda,)).fetchone()[0]
    return max(padrao, ultimo - timedelta(days=folga_dias)) if ultimo else padrao
