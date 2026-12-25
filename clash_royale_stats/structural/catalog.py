"""Qualitative stress tests. A cut is a conditional loss, never a damage calculation."""

GOALS = {
    "preserve_primary_defensive_capacity": ["air", "ground", "heavy_defense"],
    "exploit_opponent_counter_unavailability": ["bait_window"],
    "create_counterattack_opportunities": ["counterpush"],
    "maintain_independent_tower_pressure": ["independent"],
}
PLANS = {
    "reactive_bait": list(GOALS),
    "cycle": ["cycle", "independent"],
    "spell cycle": ["cycle", "spell_chip"],
    "bridge spam": ["pressure", "independent"],
    "control": ["area_control", "counterpush"],
    "hybrid": ["objective", "independent"],
    "siege": ["siege"],
    "split": ["split_pressure"],
    "swarm": ["bait_window", "counterpush"],
    "bait": ["bait_window", "independent"],
    "beatdown": ["escorted", "tanking"],
    "air beatdown": ["air_objective", "escorted"],
}
DEFENSE = "air ground heavy_defense"
OFFENSE = "objective independent counterpush bait_window escorted pressure siege air_objective"


def scenario(description, condition, needs, consequence, cut="", minimum=1):
    return dict(description=description, preconditions=condition, capabilities=needs.split(),
                consequence=consequence, cut=cut.split(), minimum=minimum,
                rule="F1", limitations="Teste condicional de cobertura. Alcance, tempo, mão e letalidade incertos.")


THREATS = {
    "activation_gap": scenario("Janela especial fechada", "Ciclo incompleto ou ativação manual indisponível",
                               "evolution:activation hero:activation base:activation",
                               "Efeito especial indisponível, preservando o estado básico", "gated"),
    "area_damage": scenario("Dano em área", "Corpos agrupados na zona atingida", DEFENSE + " counterpush",
                            "Perda simultânea de corpos", "area"),
    "cheap_swarm_neutralization": scenario("Remoção barata", "Feitiço mais barato cobre o enxame e é letal",
                                           DEFENSE + " counterpush bait_window", "Investimento perdido", "swarm"),
    "defensive_building_neutralization": scenario("Construção neutralizada", "Estrutura fora de ação durante avanço",
                                                  DEFENSE + " kite siege", "Avanço sem interceptação", "building"),
    "air_pressure": scenario("Pressão aérea", "Atacante voador em alcance", "air", "Contato aéreo"),
    "heavy_ground": scenario("Frente terrestre pesada", "Alvo durável protegido", "heavy_ground", "Ruptura da defesa"),
    "split_pressure": scenario("Duas rotas", "Ataques terrestres separados exigem duas cartas", "ground",
                               "Uma rota descoberta", minimum=2),
    "bridge": scenario("Ponte", "Janela curta de resposta", "emergency", "Contato imediato"),
    "distraction": scenario("Distração", "Alvo alternativo elegível", OFFENSE, "Perda de foco", "diversion"),
    "movement_control": scenario("Controle de movimento", "Contato atrasado além da janela", OFFENSE,
                                  "Perda de contato", "movement_control"),
    "reset": scenario("Reinício", "Interrupção de carga ou progressão", "heavy_defense pressure objective",
                      "Perda de progressão", "reset"),
    "enemy_bait": scenario("Isca adversária", "Uma resposta já comprometida", "swarm_control",
                           "Segunda onda sem controle", "one"),
    "fast_cycle": scenario("Retorno rápido", "Ameaça reaparece antes da resposta anterior", DEFENSE,
                            "Defesa fora de rotação", "one"),
    "spell_attrition": scenario("Desgaste por feitiços", "Adversário repete dano direto", "independent spell_chip",
                                "Sem contrapressão a tempo"),
    "unavailable": scenario("Indisponibilidade", "Uma peça está fora da mão ou do orçamento", DEFENSE + " " + OFFENSE,
                             "Plano temporariamente interrompido", "one"),
    "simultaneous_defensive_failure": scenario("Falha combinada", "Remoção barata letal E construção inativa na mesma janela",
                                               DEFENSE, "Colapso da resposta de campo", "swarm building"),
    "shared_spell": scenario("Exposição comum", "Mesmo tipo de feitiço neutraliza cada alternativa exposta quando jogada",
                             DEFENSE + " counterpush independent", "Alternativas correlacionadas", "spell"),
}
RULES = {
    "C1": "Alvo primário de tropa ou construção. Separar torre, feitiço, corpo misto e efeito ativado.",
    "C2": "Papel/contexto interpretado. Exigir condição, sobrevivência, posição, ciclo ou ativação registrados.",
    "D1": "Cada rota exige todas as cartas listadas. Alternativas são disjuntivas. Ciclo de apoio é potencial.",
    "E1": "Somar apenas custos fixos sem conflito por rota. Alto investimento individual a partir de 5.",
    "S1": "Compatibilidade mecânica de alvos ou controle. Exige alcance e alinhamento.",
    "S2": "Papéis complementares sugerem uso conjunto sob condições indicadas.",
    "S3": "Duas iscas expostas a feitiço, ambas com pressão independente ou contra-ataque sobrevivente.",
    "F1": "Cortar rotas expostas e contar alternativas disjuntas restantes por capacidade.",
    "severity": "Critical para perda total de objetivo prioritário, High para perda total de objetivo ou parcial prioritária de objetivo, Moderate para demais perdas, Low para cobertura nominal sem perda, Unknown sem evidência.",
    "residual": "High sem rota suficiente após perda, Critical se também crítico. Moderate com uma cobertura mínima ou exposição comum, Low com folga diversificada. Moderate para perda especial fora dos objetivos. Unknown sem evidência.",
    "confidence": "Moderate só para compatibilidade direta de alvo sem corte. Low para hipóteses. Unknown sem rota documentada.",
    "unknowns": ["frequência", "níveis e patch compatíveis", "mão", "elixir disponível", "posição", "sobrevivência", "resposta adversária"],
}
