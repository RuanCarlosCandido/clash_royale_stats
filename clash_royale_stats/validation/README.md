# Operação da validação

O [registro](protocol.md) é normativo. A [execução](../../reports/phase6a.md) identifica os arquivos atuais. Execute a CLI na raiz. O diretório padrão exports/validation é privado e ignorado pelo Git. Cada arquivo é JSON canônico com nome SHA-256, criação exclusiva e permissão 0444. Guarde os identificadores fora do diretório. O sistema detecta alteração de conteúdo em relação ao digest esperado, sem assinatura nem proteção contra substituição conjunta dos identificadores. Em outra máquina copie o registro publicado para o nome R e transfira o snapshot S por canal privado autorizado se precisar reproduzir exatamente a amostra. Tags pseudonimizadas ainda são vinculáveis.

## Fronteira cega

blind.project abre a população em mode=ro com query_only e authorizer por coluna. Nenhum acesso a raw, quality, conflict, fingerprint ou variáveis de resultado. A elegibilidade da Phase 3B usa coroas, por isso a projeção reconstrói a coorte. battle_id já usa tempo, modo e tags sem orientação. A avaliação ordena os pilotos e usa a paridade do hash. O evento preserva AB e BA para comparação, apenas AB contribui no contraste associativo. As chaves das configurações incluem variantes e torre. As fichas armazenam vetores do motor, pontos únicos e mitigações aéreas. Os códigos 00 a 11 indicam presença potencial segundo o protocolo. Chave ausente significa fora do contraste. A ficha congelada é uma sonda comum nos períodos históricos.

O calendário acompanha cada registro. effective_day e next_change usam os identificadores datados de population.toml. start é o primeiro dia integral seguro, end o limite documental exclusivo. A CLI recusa deriva do calendário no mesmo registro. Uma revisão exige preservar a versão antiga, auditar a extensão e documentar uma emenda prospectiva. Não editar selos existentes.

## Camada estatística

A CLI não vincula resultados. O módulo separado link.link recebe IDs de selos e um mapa externo por battle_id com perspective (hash da tag da perspectiva original), result (win, loss ou draw) e conflict. Exclui empates, ausentes e conflitos, inverte o resultado quando necessário. O chamador futuro deverá auditar essa extração e reportar perdas antes de usar os métodos. Não há leitor de resultados da produção nesta fase.

stats.benchmark exige uma única janela confirmada com três conjuntos. Somente partidas de desenvolvimento concluídas e coletadas antes do limite treinam o modelo. A experiência é log(1+contagem) por configuração. A taxa usa suavização Beta(1,1) e interação com liga. O fim da rodada de coleta precisa preceder o evento para o histórico ser visível. Não atualizamos o histórico com rótulos de calibração ou teste. Níveis representam distância ao máximo da carta no catálogo. Vocabulário ajustado só no treino. C agrega identidade, forma, torre, tipo e custo com indicador de falta. D adiciona contagens funcionais base. E inclui indicadores categóricos de severidade e risco residual, inclusive Unknown. Cada valor de BLOCKS pode ser passado a omit, repetindo o ajuste e mantendo as linhas. Blocos correlacionados limitam a interpretação das ablações. novelty separa os três testes de generalização sem filtrar conjuntamente.

interaction recebe células, y, colunas de controle e pesos opcionais. Retorna None se faltar célula ou posto. Para interval, usar clusters nas mesmas linhas e uma função que reestime o contraste com os pesos, ou calcule a média ponderada de paired_loss. Aplicar alpha do protocolo. Verificar suficiência antes de chamar classify. Não automatizar decisão por contagem. Regressões cruzadas de sensibilidade e auditoria de cobertura por cluster ficam como condições de liberação da análise real.

## Observações opcionais

Copiar o cabeçalho de replay.csv.example para arquivo privado em exports. Um registro por interação e revisor. Preencher independentemente antes da conciliação. Usar desconhecido para informação invisível e separar ausência observada de ausência de registro. A planilha também aceita revisão de nível 1 com regra, fonte e divergência. Não há captura automática.
