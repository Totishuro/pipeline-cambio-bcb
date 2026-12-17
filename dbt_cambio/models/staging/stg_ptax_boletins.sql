select
    moeda,
    data_hora,
    data_hora::date                          as data,
    tipo_boletim,
    tipo_boletim ilike 'fechamento%'         as fechamento,
    cotacao_compra::numeric(18,6)            as cotacao_compra,
    cotacao_venda::numeric(18,6)             as cotacao_venda,
    carregado_em
from {{ source('bruto', 'ptax_boletins') }}
