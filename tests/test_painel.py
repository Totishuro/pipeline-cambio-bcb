from datetime import date

from pipeline.painel import _pct, grafico_svg


def test_grafico():
    pontos = [(date(2026, 12, d), v) for d, v in [(1, 5.0), (2, 5.2), (3, 5.1)]]
    svg = grafico_svg(pontos, pontos, "#000", largura=100, altura=50)
    assert svg.count("<polyline") == 2
    assert "mínima 5.0000, máxima 5.2000" in svg
    # o ponto máximo fica no topo (y = margem) e o mínimo embaixo
    assert "50.0,6.0" in svg and "6.0,44.0" in svg


def test_grafico_com_um_ponto():
    assert "Sem dados" in grafico_svg([(date(2026, 1, 1), 5.0)], [], "#000")


def test_percentual():
    assert ">+1,25%<" in _pct(1.25) and "sobe" in _pct(1.25)
    assert "desce" in _pct(-0.5)
    assert _pct(None) == "–"
