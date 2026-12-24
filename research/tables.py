"""Generate anonymous Markdown tables from the local aggregate file."""
import json

from .collect import ROOT


def tables(data: dict) -> str:
    rows = ["# Fase 3A · tabelas empíricas", "",
            "Amostra inicial sem a segunda consulta. Resultados descritivos dos dois lados.",
            "", "## Modalidades", "",
            "| Tipo / modo / ID | Únicas | Elegíveis | Composições | Configurações |",
            "|---|---:|---:|---:|---:|"]
    for mode, n in sorted(data["modes"].items()):
        s = data["by_mode"].get(mode, {})
        rows.append(f"| {mode} | {n} | {s.get('games',0)} | {s.get('compositions',0)} | "
                    f"{s.get('configurations',0)} |")
    rows.extend(["", "Elegíveis têm seleção collection, um participante por lado, oito cartas "
                 "e coroas disponíveis. Linhas com zero elegíveis ficam fora dos cálculos abaixo."])
    for mode, s in sorted(data["by_mode"].items()):
        rows.extend(["", f"## {mode}", "", f"{s['games']} partidas, {s['sides']} lados, "
                     f"{s['mirrors']} confrontos entre composições iguais. "
                     f"Em {s['pairs']} pares de jogadores, {s['repeated_pairs']} se repetiram.", "",
                     f"Formas inferidas por carta — {s['variants']}.",
                     "", "Distribuição de composições por taxa de vitória observada (%) "
                     f"— {s['win_bands']}.", "",
                     "Até cinco composições mais frequentes, por aparições. Pilotos são "
                     "tags distintas. Não há ajuste por habilidade.", "",
                     "| Cartas | Aparições | Pilotos | Vitórias |", "|---|---:|---:|---:|"])
        for x in s["decks"][:5]:
            rows.append(f"| {', '.join(x['cards'])} | {x['n']} | {x['pilots']} | {x['wins']} |")
        if mode.startswith("pathOfLegend/"):
            rows.extend(["", "### Frequências por carta no ranqueado", "",
                         "| Carta | Aparições | Evolução | Herói |", "|---|---:|---:|---:|"])
            for name, count in s["cards"].items():
                rows.append(f"| {name} | {count} | {s['specials'].get('evolution/'+name,0)} | "
                            f"{s['specials'].get('hero/'+name,0)} |")
            rows.extend(["", "### Níveis brutos no ranqueado", "",
                         "| level / maxLevel | Ocorrências |", "|---|---:|"])
            rows.extend(f"| {k} | {v} |" for k,v in s["level_pairs"].items())
    return "\n".join(rows)


if __name__ == "__main__":
    print(tables(json.loads((ROOT/"audit.json").read_text())))
