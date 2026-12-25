# Phase 6A · Prontidão para validação empírica

**Recomendação em 25/12/2026 — manter a coleta e adiar a abertura confirmatória da Phase 6B.** Apenas H2, H3 e H7 têm as quatro combinações observáveis na janela documentada. Mesmo nesses casos há pouca informação para distinguir interações de 5 pontos percentuais. Não estimamos efeitos reais, taxas de vitória ou desempenho preditivo.

## Registro e independência

O [registro local](phase6a-registration.json) de 25/12/2026 às 14:58:37.649105 UTC identifica o [protocolo v1.0.0](../clash_royale_stats/validation/protocol.md), o calendário e o motor. O SHA-256 do próprio arquivo é o identificador R abaixo. É um compromisso local verificável sem certificação externa de data. O motor v1.0.0 conferiu com 5d13ac93b175b6bb90d831e85ef4e402e6d38c48b5629aac96efa90919c74a8f, os 11 casos públicos e os dez arquivos do manifesto da base 2026-12-25 passaram. A suíte completa passou em 144 testes.

O [diagnóstico cego](phase6a-coverage.json) inclui 2.302 eventos do modo ranqueado especificado no protocolo. Todos os candidatos da consulta tinham duas configurações utilizáveis. A contagem é anterior à exclusão de conflitos, empates e desfechos ausentes. Os históricos das fases anteriores ficam em desenvolvimento por precaução, inclusive quando o grau de exposição prévia é incerto. Nenhum resultado foi lido da população nesta fase. O banco pessoal não foi aberto pelo pipeline.

* Desenvolvimento contém 2.301 eventos. Ficaram separados 24 de 16/12 e 371 de 25/12. Há um evento em calibração de 25/12 e zero em validação. A reserva temporal começa em 08/01/2027 às 14:58:37.649105 UTC e termina em 09/03/2027 no mesmo horário, exclusivo.
* O calendário recuperado da [Phase 3B](phase3b.md) aponta mudanças em 08 e 16/12. Não há hora efetiva verificada aqui. Os dias completos confirmados são 09–15 e 17–24. A mudança seguinte à de 16/12 é desconhecida. A vigência em 25/12 é presumida e segregada por dia. O fim da verificação não comprova expiração. O lançamento da base no dia 25 tampouco certifica compatibilidade retroativa. Não houve nova confirmação externa. Revisar documentalmente antes de liberar qualquer período.
* Entre 17 e 24/12 houve 1.906 partidas, 1.386 pilotos, 223 pilotos efetivos por inverso do HHI de aparições, máximo individual de 1,39%, 1.017 composições e 73 famílias, apenas 18,5 efetivas. Há forte concentração temporal com 1.195 eventos em 24/12. As 3.812 aparições descrevem diversidade. Cada contraste usa somente uma orientação por evento.

## O que a API permite investigar

As células seguem X,Z do registro. A coluna final conta pilotos efetivos de A e adversários distintos em 11. As margens são escolhas de planejamento anteriores aos desfechos. Não representam limiares comprovados de relevância estratégica.

| Hipótese | 00 | 01 | 10 | 11 | Pilotos efetivos / adversários | Diagnóstico |
|---|---:|---:|---:|---:|---:|---|
| H1 concentração defensiva | 220 | 49 | 1 | 0 | 0 / 0 | sem contraste |
| H2 vulnerabilidade comum | 1061 | 166 | 220 | 51 | 22,2 / 42 | candidata primária com maior suporte |
| H3 alternativas defensivas | 1407 | 121 | 324 | 30 | 18,8 / 21 | pressão aérea rara |
| H4 pressão independente | — | — | — | — | — | requer plano e resposta anotados |
| H5 ameaças combinadas | 9 | 1 | 2 | 0 | 0 / 0 | sem contraste |
| H6 dependência condicional | — | — | — | — | — | requer ativação e janela de uso |
| H7 bait | 424 | 137 | 181 | 46 | 13,6 / 39 | secundária, um piloto reúne 21,7% de 11 |
| H8 ganho incremental | — | — | — | — | — | sem amostra independente compatível |

H2, H3 e H7 são as primeiras candidatas a novos diagnósticos cegos. H1 e H5 precisam sobretudo de mais pilotos nas combinações ausentes. Não há base para prever data de suficiência. H4 e H6 ficam como **Not testable with available data**. As demais permanecem sem conclusão empírica. As exposições nos dois sentidos documentam matchup potencial. O battlelog não revela disponibilidade na mão, execução, sucesso nem modo de falha. Uma associação com Arrows não demonstra que ela eliminou uma tropa. Um resultado contrário deve permanecer publicado.

## Auditoria estrutural e pendências

A [auditoria](phase6a-audit.json) confrontou 1.254 configurações únicas com tipos e alvos primários da própria base. Não houve divergência de provedores de air ou ground, contagem de rotas simples, ausência de referência nas fichas examinadas ou forma especial sem gatilho. É uma verificação de consistência interna. A exatidão das fontes e a suficiência estratégica das rotas exigem revisão independente.

Registrar em separado para revisão cega as 257 ocorrências de suporte sem parceiro identificado, 90 configurações de custo indeterminado e 178 com várias rotas aéreas nominalmente disjuntas mas eliminadas pelo corte shared_spell. São alertas, sem erro confirmado. Conferir manualmente dependências artificiais, omissões, alcance das vulnerabilidades e alternância entre estados. Um único provedor de heavy_defense não demonstra incapacidade real das demais cartas. Congelar divergências com fonte e regra. Eventuais correções pertencem a outra versão e a uma reserva nova.

## Precisão esperada

[Simulações](phase6a-power.json) de 5.000 sorteios por cenário, semente 61. Probabilidade aproximada de detectar diferença contra zero em teste bilateral, em porcentagem. O critério Supported exige ainda ultrapassar a margem com todo o intervalo.

| Contraste | Nulo | 3 pp | 5 pp | 10 pp | 15 pp | Coortes equivalentes independentes para 80% a 5 pp |
|---|---:|---:|---:|---:|---:|---:|
| H2 | 1,9 | 2,2 | 3,5 | 9,5 | 21,8 | 36 |
| H3 | 1,6 | 2,0 | 2,6 | 6,2 | 15,1 | 50 |
| H7 | 5,1 | 6,2 | 7,6 | 16,7 | 30,9 | 34 |

A aproximação normal soma por célula 0,25 × [(1−ρ)/n + ρ/n efetivo de pilotos]. Usa ρ hipotético de 0,05. Os cenários alternativos reduzem à metade a frequência exposta ou duplicam a concentração com ρ de 0,15. Não estimamos ρ. A projeção de coortes usa o quadrado da razão entre a soma dos quantis críticos e o efeito padronizado. Repetir os mesmos jogadores não replica esse ganho. A aproximação ignora covariância entre células, adversários cruzados, famílias e dias. Não substitui a verificação de cobertura do bootstrap no desenho final. A hipótese de ensaios Bernoulli independentes do laboratório da Phase 2 seria inadequada aqui.

Para H8, sob ganho de 0,005 nat, desvios hipotéticos de diferenças pareadas de 0,05, 0,10 e 0,20 nat dão cerca de 96%, 46% e 16% de detecção em uma coorte desse tamanho. A dispersão real é desconhecida. Julgar E contra D no mesmo conjunto por ganho e intervalo pareado, confrontando também A–C, Brier, AUC, calibração e ablações. Uma vitória sobre 50% isoladamente não demonstra valor incremental.

## Condições para 6B

1. Documentar compatibilidade mecânica e datas efetivas. Preservar o registro original e selar qualquer extensão documental antes da vinculação. Se nenhum período servir ao treino, calibração e teste de H8, suspender o contraste e registrar outro desenho prospectivo.
2. Conferir amostragem, conflitos e qualidade. Liga, torre, níveis relativos ao máximo da carta, dia e experiência observada são controles possíveis. A taxa anterior suavizada é um indicador imperfeito de habilidade. Os históricos capturados são truncados. Ainda é necessário auditar proveniência de painel e intensidade prévia de coleta antes do ajuste confirmatório. Repetição de pilotos, adversários, famílias e sessões limita a precisão.
3. Verificar sobreposição por estrato, desvios de concentração, amostras inéditas e cobertura dos intervalos em simulações com agrupamentos cruzados. Os testes sintéticos recuperaram efeitos conhecidos, inclusive nulo, e removeram um contraste espúrio de 10 pp ao incluir o confundidor simulado. Isso não comprova validade da inferência real.
4. Só abrir a reserva após o prazo, com coorte e avaliações seladas. Publicar inclusive intervalos amplos e efeitos opostos. Não alongar a janela em função dos resultados. Replays são opcionais e separados.

## Reprodução

Na raiz, usar Python 3.12 com requirements-knowledge.txt e requirements-lab.txt. Os comandos abaixo consultam o selo local. O último cria outro arquivo se a população mudar.

```bash
source .venv/bin/activate
R=540e88e984cd63a9a168ed1f5faba3fb85727d382cb76f865799aa28fa5d3d2c
S=89795f6c90d4ab2b695946a9372c28e3967e2f3ce2ad10a80e915b12e81b1885
python -m clash_royale_stats validation hypotheses
python -m clash_royale_stats validation audit --snapshot "$S"
python -m clash_royale_stats validation readiness --snapshot "$S"
python -m clash_royale_stats validation simulate-power --snapshot "$S" --group development/dec-16-2026
python -m clash_royale_stats validation report --snapshot "$S"
python -m pytest -q
python -m clash_royale_stats validation blind-evaluate --registration "$R"
```

Para um novo registro, usar `python -m clash_royale_stats validation preregister`. Isso inicia outra linha temporal. Ver [contrato técnico](../clash_royale_stats/validation/README.md).
