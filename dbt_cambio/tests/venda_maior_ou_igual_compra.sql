select * from {{ ref('stg_ptax_boletins') }} where cotacao_venda < cotacao_compra
