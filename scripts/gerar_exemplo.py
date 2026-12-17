"""Gera pipeline/exemplo_ptax.json no formato da API do BC.

Os valores são inventados (passeio aleatório com semente fixa), NÃO são cotações reais.
Servem para rodar e testar o pipeline sem internet.
"""

import json
import random
from datetime import date, timedelta
from pathlib import Path

INICIO, FIM = date(2026, 9, 1), date(2026, 12, 16)
BASE = {"USD": (5.40, 1.0), "EUR": (6.25, 1.157), "GBP": (7.20, 1.333), "CNY": (0.758, 7.12)}
BOLETINS = [("Abertura", "10:05:12.311"), ("Intermediário", "11:04:40.120"),
            ("Intermediário", "12:03:58.947"), ("Fechamento PTAX", "13:06:02.502")]


def main():
    rnd = random.Random(2026)
    saida = {}
    for moeda, (taxa, paridade) in BASE.items():
        registros, dia = [], INICIO
        while dia <= FIM:
            if dia.weekday() < 5:
                for tipo, hora in BOLETINS:
                    taxa *= 1 + rnd.gauss(0.0002, 0.0035)
                    venda = round(taxa, 4)
                    registros.append({
                        "paridadeCompra": paridade, "paridadeVenda": paridade,
                        "cotacaoCompra": round(venda - 0.0006, 4), "cotacaoVenda": venda,
                        "dataHoraCotacao": f"{dia.isoformat()} {hora}", "tipoBoletim": tipo,
                    })
            dia += timedelta(days=1)
        saida[moeda] = registros
    destino = Path(__file__).parent.parent / "pipeline" / "exemplo_ptax.json"
    destino.write_text(json.dumps(saida, ensure_ascii=False, indent=0), encoding="utf-8")
    print(destino, sum(len(v) for v in saida.values()), "registros")


if __name__ == "__main__":
    main()
