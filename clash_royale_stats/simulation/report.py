"""Brazilian Portuguese tables generated from serialized runs."""
import json


def markdown(data: dict) -> str:
    lines = ["# Laboratório experimental · resultados", "",
             f"Semente {data['seed']}, {data['replications']} replicações por linha. "
             f"Python {data['python']}, NumPy {data['numpy']}, SciPy {data['scipy']}.", "",
             f"Parâmetros de referência `{json.dumps(data['parameters'])}`.", "",
             "Uniforme distribui igualmente. Halving reduz o grupo por etapas. Adaptive "
             "compara líder e desafiante. Early testa o piso de desempenho e pode se abster.",
             "", "As partidas são binárias. O modelo supõe chances fixas e independência. "
             "Os testes de robustez alteram o ambiente. Não extrapole para decks reais.", "",
             "Cada célula mostra média ± um erro padrão de Monte Carlo. Taxas em %, "
             "perda simples em pontos percentuais apenas entre decisões. Acerto e proximidade "
             "incluem abstenções no denominador. Exclusão significa eliminar todos os ótimos. "
             "Δ acerto é a diferença pareada para a uniforme em pontos percentuais. "
             "Traço indica valor indisponível.", ""]
    for name, p in data["scenarios"].items():
        lines.append(f"- {name} — " + ", ".join(f"{x:.4f}" for x in p))
    near = [f"near_{m:g}" for m in data["margins"]]
    headers = ["Cenário", "Teto", "Política", "Variação", "Acerto", "Δ acerto",
               *[f"Até {100*m:g} pp" for m in data["margins"]], "Perda", "Partidas",
               "Exclusão", "Abaixo do piso", "Abstenção", "Tempo (s)"]
    for group, title in (("evaluation", "Avaliação"), ("calibration", "Sensibilidade"),
                         ("stress", "Robustez")):
        rows = [r for r in data["results"] if r["group"] == group]
        if not rows:
            continue
        lines.extend(["", "## " + title, "", "| " + " | ".join(headers) + " |",
                      "|" + "---|" * len(headers)])
        for r in rows:
            changes = ", ".join(f"{k}={v}" for k, v in r["parameters"].items()
                                if data["parameters"][k] != v)
            cells = [r["scenario"], str(r["budget"]), r["policy"], changes or "—"]
            for k in ["correct", "delta_correct", *near, "regret", "matches",
                      "eliminated_all_best", "unsatisfactory", "inconclusive"]:
                e = r["metrics"].get(k)
                factor = 1 if k == "matches" else 100
                if e is None or e["mean"] is None:
                    cells.append("—")
                else:
                    cell = f"{factor*e['mean']:.2f}"
                    if e["se"] is not None:
                        cell += f" ± {factor*e['se']:.2f}"
                    cells.append(cell)
            lines.append("| " + " | ".join(cells + [f"{r['seconds']:.3f}"]) + " |")
    return "\n".join(lines) + "\n"
