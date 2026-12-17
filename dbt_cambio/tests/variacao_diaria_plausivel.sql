-- Variação de mais de 10% num dia é quase certamente dado errado (vírgula, moeda trocada).
select * from {{ ref('fct_cotacao_diaria') }} where abs(variacao_dia_pct) > 10
