-- Falha se algum dia tiver mais de um boletim de fechamento para a mesma moeda.
select moeda, data, count(*)
from {{ ref('stg_ptax_boletins') }}
where fechamento
group by moeda, data
having count(*) > 1
