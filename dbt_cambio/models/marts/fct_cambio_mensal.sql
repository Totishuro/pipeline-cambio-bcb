-- Resumo do mês por moeda: o que compras e financeiro olham para orçar importação.
with base as (
    select *, date_trunc('month', data)::date as mes
    from {{ ref('fct_cotacao_diaria') }}
),
pontas as (
    select distinct
        moeda, mes,
        first_value(ptax_venda) over (partition by moeda, mes order by data) as primeira,
        first_value(ptax_venda) over (partition by moeda, mes order by data desc) as ultima
    from base
)
select
    b.moeda,
    b.mes,
    count(*)                                             as dias_uteis,
    round(avg(b.ptax_venda), 4)                          as media,
    min(b.ptax_venda)                                    as minima,
    max(b.ptax_venda)                                    as maxima,
    p.primeira,
    p.ultima,
    round(100 * (p.ultima / p.primeira - 1), 2)          as variacao_mes_pct,
    round(stddev_samp(b.variacao_dia_pct), 3)            as volatilidade_diaria_pct
from base b
join pontas p using (moeda, mes)
group by b.moeda, b.mes, p.primeira, p.ultima
