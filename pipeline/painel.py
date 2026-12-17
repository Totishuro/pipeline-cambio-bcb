"""Painel em HTML puro a partir dos marts (abre em qualquer navegador, sem servidor)."""

from __future__ import annotations

import html
from datetime import date
from pathlib import Path

CORES = {"USD": "#1f6feb", "EUR": "#8250df", "GBP": "#1a7f37", "CNY": "#bf3989"}


def grafico_svg(pontos: list[tuple[date, float]], media: list[tuple[date, float]], cor: str,
                largura: int = 560, altura: int = 160) -> str:
    """Linha da PTAX e da média móvel, escala própria por moeda."""
    if len(pontos) < 2:
        return "<p>Sem dados suficientes.</p>"
    valores = [v for _, v in pontos] + [v for _, v in media]
    menor, maior = min(valores), max(valores)
    faixa = (maior - menor) or 1
    margem = 6

    def xy(i: int, v: float) -> str:
        x = margem + i * (largura - 2 * margem) / (len(pontos) - 1)
        y = margem + (maior - v) * (altura - 2 * margem) / faixa
        return f"{x:.1f},{y:.1f}"

    linha = " ".join(xy(i, v) for i, (_, v) in enumerate(pontos))
    linha_media = " ".join(xy(i, v) for i, (_, v) in enumerate(media))
    titulo = f"{pontos[0][0]:%d/%m/%Y} a {pontos[-1][0]:%d/%m/%Y}: mínima {menor:.4f}, máxima {maior:.4f}"
    return (
        f'<svg viewBox="0 0 {largura} {altura}" width="100%" role="img" aria-label="{html.escape(titulo)}">'
        f"<title>{html.escape(titulo)}</title>"
        f'<polyline fill="none" stroke="{cor}" stroke-width="1.6" points="{linha}"/>'
        f'<polyline fill="none" stroke="#888" stroke-width="1" stroke-dasharray="4 3" points="{linha_media}"/>'
        "</svg>"
    )


def _pct(v) -> str:
    if v is None:
        return "–"
    v = float(v)
    classe = "sobe" if v > 0 else "desce" if v < 0 else ""
    return f'<span class="{classe}">{v:+.2f}%</span>'.replace(".", ",")


def gerar(con, destino: Path) -> Path:
    diario = con.execute(
        "select moeda, nome_moeda, data, ptax_venda, media_movel_21, variacao_dia_pct "
        "from marts.fct_cotacao_diaria order by moeda, data"
    ).fetchall()
    mensal = con.execute(
        "select moeda, mes, dias_uteis, media, minima, maxima, variacao_mes_pct, volatilidade_diaria_pct "
        "from marts.fct_cambio_mensal order by moeda, mes"
    ).fetchall()

    por_moeda: dict[str, list] = {}
    for linha in diario:
        por_moeda.setdefault(linha[0], []).append(linha)

    cartoes = []
    for moeda, linhas in por_moeda.items():
        ultimo = linhas[-1]
        do_mes = [m for m in mensal if m[0] == moeda][-1]
        variacao_periodo = 100 * (float(ultimo[3]) / float(linhas[0][3]) - 1)
        cartoes.append(f"""
<section class="cartao">
  <h2>{html.escape(ultimo[1])} <small>{moeda}</small></h2>
  <p class="valor">R$ {float(ultimo[3]):.4f}</p>
  <p>No dia {_pct(ultimo[5])} · no mês {_pct(do_mes[6])} · no período {_pct(variacao_periodo)}</p>
  {grafico_svg([(l[2], float(l[3])) for l in linhas], [(l[2], float(l[4])) for l in linhas], CORES.get(moeda, "#333"))}
  <p class="nota">PTAX de venda no fechamento ({ultimo[2]:%d/%m/%Y}). Tracejado: média móvel de 21 dias úteis.</p>
</section>""")

    linhas_tabela = "".join(
        f"<tr><td>{m[0]}</td><td>{m[1]:%m/%Y}</td><td>{m[2]}</td><td>{float(m[3]):.4f}</td>"
        f"<td>{float(m[4]):.4f}</td><td>{float(m[5]):.4f}</td><td>{_pct(m[6])}</td>"
        f"<td>{'' if m[7] is None else f'{float(m[7]):.3f}'}</td></tr>"
        for m in mensal
    )
    pagina = f"""<!doctype html><html lang="pt-br"><head><meta charset="utf-8">
<title>Câmbio PTAX</title><style>
body{{font-family:system-ui,sans-serif;margin:2rem auto;max-width:1200px;color:#222}}
.grade{{display:grid;grid-template-columns:repeat(auto-fit,minmax(360px,1fr));gap:1rem}}
.cartao{{border:1px solid #ddd;border-radius:8px;padding:1rem}}.valor{{font-size:1.8rem;margin:.2rem 0}}
.sobe{{color:#b42318}}.desce{{color:#1a7f37}}.nota{{color:#666;font-size:.85rem}}
table{{border-collapse:collapse;width:100%;margin-top:1.5rem}}td,th{{border-bottom:1px solid #eee;padding:.35rem;text-align:right}}
td:first-child,th:first-child{{text-align:left}}</style></head><body>
<h1>Câmbio: PTAX do Banco Central</h1>
<div class="grade">{''.join(cartoes)}</div>
<h2>Resumo mensal</h2>
<table><tr><th>Moeda</th><th>Mês</th><th>Dias úteis</th><th>Média</th><th>Mínima</th><th>Máxima</th><th>Variação</th><th>Volatilidade diária (%)</th></tr>
{linhas_tabela}</table>
</body></html>"""
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(pagina, encoding="utf-8")
    return destino
