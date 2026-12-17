# pipeline-cambio-bcb

Pipeline de dados com a PTAX do Banco Central: busca as cotações na API pública do BC, grava no Postgres, transforma com dbt e gera um painel.

Fiz porque quase todo trabalho com dado de negócio tem esse mesmo formato: uma fonte externa, uma carga que não pode duplicar, uma regra que transforma o bruto em algo que alguém usa, e um painel no fim. No meu dia a dia isso fica escondido dentro do Power Query. Aqui cada camada está separada, testada e versionada.

## Camadas

```
API PTAX do BC  ->  bruto.ptax_boletins  ->  staging.stg_ptax_boletins  ->  marts.fct_cotacao_diaria  ->  painel.html
  (extrair.py)        (carregar.py)             (dbt, view)                   marts.fct_cambio_mensal      (painel.py)
```

- **Extração** (`pipeline/extrair.py`). API OData do BC, sem chave. Períodos longos vão em janelas de 180 dias e cada chamada tenta de novo até 3 vezes.
- **Carga** (`pipeline/carregar.py`). Chave primária por moeda, horário e tipo de boletim, com `on conflict do update`: rodar duas vezes não duplica, e um boletim que o BC republicar é sobrescrito. A carga é incremental e recomeça 5 dias antes do último dia carregado.
- **Transformação** (`dbt_cambio/`). O BC publica 4 boletins por dia; a PTAX que vale para contrato é a de fechamento. `fct_cotacao_diaria` pega o fechamento, a faixa do dia, a variação contra o dia anterior e a média móvel de 21 dias úteis. `fct_cambio_mensal` resume o mês: média, mínima, máxima, variação e volatilidade.
- **Testes de dado no dbt.** Um fechamento por moeda e dia, venda nunca menor que compra, moeda sempre cadastrada, e variação diária acima de 10% derruba o build (quase sempre é vírgula trocada).
- **Painel** (`pipeline/painel.py`). Um HTML sozinho, sem servidor: um cartão por moeda com a última PTAX, variação no dia, no mês e no período, gráfico com a média móvel e a tabela mensal.

Moedas: dólar, euro, libra e iuane. Para mudar, `--moedas USD EUR` e uma linha em `dbt_cambio/seeds/moedas.csv`.

## Rodando

```bash
git clone https://github.com/Totishuro/pipeline-cambio-bcb.git
cd pipeline-cambio-bcb
docker compose up -d                       # Postgres local (usuário, senha e banco: cambio)
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e .[dev]

python -m pipeline tudo --de 2025-01-01    # API do BC -> Postgres -> dbt -> saida/painel.html
```

Sem internet, `python -m pipeline tudo --exemplo` usa `pipeline/exemplo_ptax.json`. **Os valores desse arquivo são inventados** (gerados por `scripts/gerar_exemplo.py`), só para o pipeline rodar e os testes terem dado. Não use para nada de verdade.

Também dá para rodar por etapa: `carregar`, `transformar` (dbt seed + build) e `painel`. A conexão vem de `DATABASE_URL`.

### No Power BI

Os marts são tabelas comuns no Postgres. No Power BI: Obter dados → Banco de dados PostgreSQL → `localhost` / `cambio`, e importar `marts.fct_cotacao_diaria` e `marts.fct_cambio_mensal`. A regra já vem pronta do dbt; o Power BI só desenha.

## Testes

```bash
python -m pytest -q
```

12 testes em Python: montagem da URL da API, janelas de datas, retry, conversão, carga idempotente, carga incremental e o gráfico do painel. Os testes de carga precisam de um Postgres em `TEST_DATABASE_URL` e são pulados sem ele. No GitHub Actions sobe um Postgres e roda também o pipeline inteiro com os dados de exemplo, incluindo os 9 testes de dado do dbt.

## Próximos passos

- Agendar a carga diária (GitHub Actions com cron ou Agendador de Tarefas do Windows).
- Juntar com a Selic e o IPCA (mesma API do BC, série SGS) para olhar câmbio real.
