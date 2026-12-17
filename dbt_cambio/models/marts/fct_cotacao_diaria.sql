-- Uma linha por moeda e dia útil: a PTAX de fechamento (a que vale para contrato),
-- a faixa do dia pelos boletins e a média móvel de 21 dias úteis (cerca de um mês).
with dia as (
    select
        moeda,
        data,
        max(cotacao_venda)  filter (where fechamento) as ptax_venda,
        max(cotacao_compra) filter (where fechamento) as ptax_compra,
        min(cotacao_venda)                            as minima_dia,
        max(cotacao_venda)                            as maxima_dia,
        count(*)                                      as boletins
    from {{ ref('stg_ptax_boletins') }}
    group by moeda, data
)
select
    d.moeda,
    m.nome as nome_moeda,
    d.data,
    d.ptax_venda,
    d.ptax_compra,
    d.minima_dia,
    d.maxima_dia,
    d.boletins,
    round(100 * (d.ptax_venda / lag(d.ptax_venda) over w - 1), 4) as variacao_dia_pct,
    round(avg(d.ptax_venda) over (w rows between 20 preceding and current row), 6) as media_movel_21
from dia d
join {{ ref('moedas') }} m using (moeda)
where d.ptax_venda is not null   -- dia sem fechamento publicado ainda fica de fora
window w as (partition by d.moeda order by d.data)
