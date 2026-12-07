# Homologação dos Agentes Lean Six Sigma

Atualização de 07/12/2026. A base desta rodada é o commit `c86fd0e31` do PR nº 6.

## Rodada de 07/12/2026 — casos 005 a 007

| Verificação | Antes | Depois |
|---|---|---|
| Suíte do PR nº 6 | 76 aprovados na base `c86fd0e31`. A suíte ampliada aplicada à mesma base registrou 78 aprovados e 10 falhas | 88 aprovados, inclusive os 76 originais |
| Benefício financeiro | CAPEX evitado podia passar como saving direto ou recorrente. Variação de grafia de cost avoidance escapava da regra | CAPEX evitado pontual; classificação de saving direto e recorrência indevidas bloqueadas. A aprovação financeira requer evidência |
| Decisão por fase | O registro filtrava a exibição, mas um ID de evidência futura, pendente ou inexistente podia sustentar formalmente o gate | O vínculo opcional de suporte à decisão verifica existência, fase de liberação e pendência. A interface oferece as evidências liberadas e disponíveis para seleção |
| Histórico | O parecer guardava status, bloqueios e ferramentas. Uma revisão da evidência impedia recuperar o conteúdo original consultado | Cada nova avaliação grava o retrato da evidência visível com ID, texto, classificação, fase, fonte e metadados registrados. Evidência futura aparece apenas no contador |
| Gravação e retomada | Uma falha SQLite podia deixar estado ou histórico sem a evidência correspondente | Estado, evidências e evento são gravados em uma transação. Falhas de gravação e de transição foram simuladas. A retomada conserva o gate e o encerramento é registrado uma vez |

### Execução dos casos

| Caso | Resultado | Evidência e critério de continuação |
|---|---|---|
| 005 · Denso | Definir pronto. Medir bloqueado após a reabertura, com apenas Definir concluído | Capacidade de referência reportada é um diagnóstico. Norma vigente, escopo por peça e período, custo faturado e viagens executadas são necessários para o baseline do custo. A capacidade proposta foi testada aritmeticamente fora da fase ativa. Conversão em viagens ou saving depende de evidência operacional e financeira |
| 006 · Sintético cego | Cinco fases concluídas e um único encerramento no SQLite após a reabertura | Pacotes fictícios liberados na ordem D1, M1, M2, A1, A2, I1, I2, I3, C1, C2. Cinco bloqueios previstos: denominador incompleto, ensaio principal ausente, piloto pendente, implantação pendente e série de sustentação ausente. A chave independente do avaliador foi conferida contra baseline de 10%, ensaio de 4% versus 26%, piloto de 1,5% e acompanhamento de 1,5%. A interpretação causal se limita ao ensaio. O acompanhamento comprova o critério do caso na janela de quatro semanas |
| 007 · SAGA | Definir pronto. Medir bloqueado após a reabertura, com apenas Definir concluído. Comparativo financeiro verificado em ensaio isolado | O orçamento de referência mede investimento. O baseline operacional exige dados da capacidade no pico e da continuidade do atendimento. CAPEX evitado é pontual. Aprovação HG5 foi relatada; o documento primário, a instalação e a sustentação operacional permanecem a confirmar |

Nos dois casos reais, Medir registrou `MEASURE_MISSING_DATA_SOURCE` e `MEASURE_MISSING_BASELINE`. As fases posteriores ficaram sem entradas de decisão. Os replays com dados operacionais foram executados em ambiente isolado. Os testes versionados usam dados fictícios ou anonimizados. O Coordenador avalia o que está estruturado no formulário e no payload. A procedência, a disponibilidade por data e o recorte dependem de conferência documental.

### Integração avaliada com o PR nº 5

O Git reproduziu um conflito em `app.py` no bloco de imports. Em uma cópia de integração, manter os imports do Coordenador e do importador permitiu executar **93 testes**. Dois ensaios adicionais no Streamlit aplicaram mapeamento de um XLSX renomeado e de uma tabela HTML com extensão `.xls`, e depois abriram e avaliaram o Coordenador.

Um terceiro ensaio, com SpreadsheetML 2003 genuíno em um `.xls` fictício, falhou. `detect_kind` encontra `<Table>` e escolhe HTML antes de verificar o XML do Workbook. O importador responde que nenhuma tabela HTML foi encontrada. O PR nº 5 precisa de cobertura e correção desse formato antes do aceite da importação corporativa. A combinação foi avaliada em cópia local. [PR nº 5](https://github.com/guilhsouza-pixel/Root-case-analitcs-/pull/5)

### Comandos executados

- `python -m pytest -q` com Python 3.12 e as dependências de `requirements-dev.txt`.
- `python -m pytest -q tests/test_dmaic_homologation.py tests/test_app_coordinator_ui.py` para reproduzir os caminhos públicos desta rodada.
- `python -m compileall -q core app.py tests` e `git diff --check`.

Os resultados abaixo registram a rodada anterior, de 30/11/2026, com recorte até 28/11/2026.

## Situação

Homologação parcial do Coordenador e do Validador DMAIC. O PR nº 6 segue em rascunho na branch `feat/dmaic-gate-validator`, com base em `main` (`ff25eba`). [PR nº 6](https://github.com/guilhsouza-pixel/Root-case-analitcs-/pull/6)

### Resultado executado

- O commit de corte `4a40b47` passou com **66 testes** localmente. O workflow `Tests` passou no PR e no push do commit. [Execução do PR](https://github.com/guilhsouza-pixel/Root-case-analitcs-/actions/runs/46188140209)
- A suíte desta rodada passou com **76 testes**, zero falhas. Comando `python -m pytest -q` com Python 3.12 e as dependências de `requirements-dev.txt`.
- O teste de interface usa Streamlit AppTest e SQLite isolado. Estado, evidências e histórico foram conferidos após a tentativa de avanço.

### Evolução do PR até o corte

| Commits | Mudanças revisadas |
|---|---|
| `d834c98` a `4d09478` · 10 commits | Validador por fase, casos Megatech/Bosch/Planmar, testes de referência estatística e workflow de testes |
| `35fd80f` a `d265caf` · 17 commits | Coordenador, registro de evidências por fase, roteamento, persistência, interface beta e primeiro ensaio com Megatech |
| `25cd9c4` e `5b70514` · 2 commits | Visibilidade da evidência e limpeza do formulário, bloqueios em Definir, recuperação e registro único do encerramento de Controlar |
| `321c3a8` e `4a40b47` · 2 commits | Pendências textuais tratadas como campos ausentes e dois testes do Pilkington, para antecipação em Definir e falta de fonte/baseline em Medir |

### Comparativo da validação

| Verificação | Antes, no corte de 28/11 | Após a rodada |
|---|---|---|
| Suíte original | 66 aprovados | 76 aprovados na suíte ampliada |
| Reprodução com a suíte ampliada | 65 aprovados e 11 falhas reproduzidas sobre o código de corte | As 11 verificações passaram após as correções |
| Causa, solução e resultados futuros | A confirmação podia passar em Medir. A solução selecionada podia passar em Medir ou Analisar. A marca de uso de resultado futuro só bloqueava em Definir | A confirmação de causa passa a ser elegível em Analisar, com evidência. A escolha de solução passa a ser elegível em Melhorar. A marca de resultado futuro bloqueia o gate avaliado |
| Evidências pendentes | Texto pendente satisfazia verificações de causa confirmada, realização/aprovação financeira, fonte da especificação e método CEP | Os quatro tipos de comprovação seguem a mesma regra de texto pendente dos campos obrigatórios |
| Parecer após edição | A tela retinha o parecer e os contadores anteriores após salvar dados ou evidências | Salvar invalida o parecer da sessão para que a próxima avaliação use o conteúdo atualizado |
| Projeto DMAIC existente | Itens anteriores preenchidos ou concluídos deixaram de aparecer quando o checklist mudou de rótulo | Itens gravados voltam a ser exibidos e editáveis pelo rótulo original. O salvamento da fase usa uma transação |
| Test Case 004 | Dois testes do validador e histórico da revisão 03 | Reexecução no Streamlit e novo teste do Coordenador com retomada via SQLite. Definir concluído com pendências, Medir bloqueado e fases posteriores sem dados |

## Cobertura atual

### Regras gerais / gates — 32 testes

Cobrem:
- bloqueio de uso declarado de informação futura e de causa ou solução antecipadas;
- meta numérica sem baseline;
- fonte e baseline obrigatórios em Measure;
- MSA quando necessário;
- Analyze sem ferramenta obrigatória;
- causa validada somente com evidência;
- premissas materiais conflitantes;
- indicador primário Y versus driver X;
- piloto e avaliação de risco em Improve;
- sustentação e plano de reação em Control;
- saving realizado/aprovado com evidência;
- cost avoidance não tratado como saving direto;
- dupla contagem financeira;
- classificação válida das evidências;
- Cp/Cpk somente com estabilidade verificada;
- limites de especificação com fonte válida;
- mínimo/máximo observados não tratados como especificação;
- método de carta de controle declarado e comprovações textuais pendentes rejeitadas.

### Casos reais e governança — 14 testes

#### Megatech
- Define aceita somente a oportunidade disponível no início;
- resultados posteriores são bloqueados quando vazam para Define;
- Analyze aceita validação técnica de QA sem obrigar Ishikawa/5 Porquês;
- Improve exige evidência de implementação.

#### Bosch
- conflito material de float/premissa bloqueia decisão até reconciliação;
- lead time/driver não substitui automaticamente o Y do problema;
- benefício pode permanecer estimado sem ser promovido a realizado.

#### Planmar
- inventário total pode ser evidência de contexto em Define;
- inventário total não vira automaticamente baseline da disponibilidade no preparo.

#### Pilkington
- Definir bloqueia causa confirmada e solução tratada como escolhida;
- Medir bloqueia fonte e baseline pendentes;
- o teste integrado reproduz o complemento de Definir e confirma o bloqueio e o histórico em Medir.

#### Governança
- dupla contagem de savings é bloqueada;
- melhorias de alto risco exigem análise de risco e piloto quando aplicável.

### Cálculos analíticos — 11 testes

Cobrem:
- Pareto por contagem;
- Pareto ponderado por custo e acumulado 100%;
- fórmula de Cp/Cpk contra referência;
- limites de especificação inválidos;
- variância zero;
- limites de controle exploratórios;
- série vazia;
- antes × depois;
- baseline zero sem divisão por zero;
- sugestão de mapeamento de colunas.

### Coordenador — 19 testes

Oito testes de orquestração, sete de persistência e quatro de interface. Cobrem liberação progressiva de evidências, avanço e bloqueio, reabertura, encerramento único e compatibilidade do checklist existente.

## Estado por fase

| Fase | Cobertura atual | Situação |
|---|---|---|
| Define | problema, escopo, indicador Y, meta/baseline, cronologia, benefício preliminar | boa |
| Measure | baseline, fonte, alinhamento do indicador, MSA, premissas | boa, falta MSA matemático |
| Analyze | pergunta, evidência, causa, ferramenta contextual, QA técnico | boa, faltam regressão/teste de hipótese |
| Improve | solução, piloto, risco, implementação | intermediária |
| Control | responsável, frequência, reação, sustentação, financeiro, CEP | boa, falta seleção automática de carta |
| Coordenador | orquestração, roteamento contextual, bloqueio de gate e avanço entre fases | primeira versão implementada e testada |

## Lacunas obrigatórias antes da homologação integrada

1. **Integração do Coordenador**
   - retomar um percurso real completo à medida que evidências forem liberadas;
   - rastrear a origem, o recorte e a data de disponibilidade nas decisões. O registro atual usa a fase de liberação indicada no cadastro;
   - levar à interface as verificações estruturadas de alinhamento Y/baseline, causas e benefícios. A validação automática dessas regras hoje depende dos respectivos campos no payload;
   - migrar persistência de SQLite local para armazenamento durável em nuvem antes de produção.

2. **Sistema de Medição**
   - implementar/validar MSA real quando aplicável;
   - distinguir dados administrativos de medições físicas;
   - não exigir MSA inadequadamente em toda base logística.

3. **Estatística avançada**
   - teste de hipótese;
   - regressão;
   - correlação sem causalidade;
   - seleção de carta de controle pelo tipo de dado/amostragem;
   - regras de causas especiais.

4. **Improve**
   - critérios de seleção de solução;
   - comparação de alternativas;
   - teste/piloto;
   - antes × depois com indicador de equilíbrio.

5. **Control**
   - janela mínima de sustentação definida por projeto;
   - evidência do novo padrão;
   - plano de reação;
   - distinção resultado operacional × HG5/validação financeira.

6. **Integração**
   - validar importação de arquivos reais e a interação com a correção de upload, que está em revisão no [PR nº 5](https://github.com/guilhsouza-pixel/Root-case-analitcs-/pull/5).

## Critério proposto para homologação

Um agente/fase só é considerado homologado quando:
- todos os testes críticos passam;
- nenhum teste permite dado inventado, causalidade falsa ou saving indevido;
- casos reais e casos sintéticos passam;
- saída registra fato, cálculo, estimativa, hipótese, recomendação ou A CONFIRMAR;
- cálculo quantitativo possui referência reproduzível;
- passagem de gate é rastreável.

O sistema completo só deve ser chamado de homologado após um projeto atravessar Define → Measure → Analyze → Improve → Control sem intervenção corretiva no comportamento do Coordenador.


## Atualização — Coordenador DMAIC

Componentes implementados:
- `core/dmaic_state.py`: estado estruturado do projeto e fase atual;
- `core/evidence_registry.py`: evidências com liberação por fase;
- `core/tool_router.py`: seleção contextual de ferramentas;
- `core/dmaic_coordinator.py`: avaliação de gate, avanço e histórico;
- persistência em `dmaic_projects`, `dmaic_evidence` e `dmaic_history`;
- página **Coordenador DMAIC — beta** no Streamlit.

Comportamentos comprovados:
- Megatech percorre D→M→A→I→C sem expor evidência futura;
- Bosch avança de Define e bloqueia em Measure com premissa material conflitante;
- Planmar bloqueia quando inventário total é usado como baseline de outro indicador;
- pendências não materiais podem resultar em **Pronto com pendências**;
- ferramentas são recomendadas por contexto, não por lista fixa.

Limite atual:
- em ambiente Vercel, o SQLite fica em `/tmp` e não é armazenamento persistente entre instâncias. Para produção será necessário banco durável.


## Validação da interface — Megatech

A página `Coordenador DMAIC — beta` foi validada com Streamlit AppTest.

Critérios aprovados:
- abertura sem exceções;
- projeto vazio resulta em gate Bloqueado;
- preenchimento do mínimo de Define pela interface resulta em gate Pronto;
- evidência de Define fica liberada;
- evidência cadastrada como disponível a partir de Measure permanece oculta em Define;
- contadores de evidências liberadas/bloqueadas refletem a cronologia.

Resultado automatizado desta rodada: **57 passed**.

## Test Case 004 — Pilkington

O roteiro reproduziu as três entradas de Definir da revisão 03. O primeiro relato registrou a ocorrência no ponto de uso. A solicitação de alterar o rack entrou como recomendação quando o trecho original foi recuperado. O complemento esclareceu local e atividade do evento original. O acompanhamento posterior ficou fora da entrada do caso real.

| Fase | Resultado nesta rodada | Evidência ou condição para retomar |
|---|---|---|
| Definir | Bloqueado nas duas primeiras entradas por `DEFINE_MISSING_TEAM_ROLES`. Após confirmar posto e função executora, `READY_WITH_PENDING`, com oito itens visíveis e quatro pendências. Roteamento para Charter, SIPOC e VOC/CTQs | A função que abre a embalagem delimitou o processo. Proprietário, líder e aceite formal do HG2 seguem a confirmar |
| Medir | `BLOCKED` por `MEASURE_MISSING_DATA_SOURCE` e `MEASURE_MISSING_BASELINE`. Indicador Y e definição operacional registrados, sem evidência nova | Confirmar a fonte e a cobertura do registro no recorte. Contar um evento por abertura com queda e deduplicar registros da mesma ocorrência |
| Analisar | Etapa retida pelo gate de Medir | Histórico validado e evidência observável para sustentar a análise, com ferramenta definida pela pergunta |
| Melhorar | Etapa retida | Decisão sobre a alternativa, critérios de aceitação, avaliação de risco e registros de piloto/execução quando aplicáveis |
| Controlar | Etapa retida | Novo padrão, responsável, frequência, plano de reação e dados de acompanhamento em janela definida |

O SQLite registrou `MEASURE` como fase atual, somente `DEFINE` concluído e `advance_blocked` na última tentativa. As entradas de Analisar, Melhorar e Controlar permaneceram vazias. Em um ensaio técnico independente com evidências fictícias, cada fase bloqueou diante de um requisito ausente, avançou após a entrada correspondente e liberou seu marcador na ordem prevista. O encerramento registrou cinco fases concluídas e um evento mesmo após reabrir e repetir a ação.

## Roteiros preparados na rodada de 30/11/2026

O roteiro começa em Definir para cada caso. A cada gate, registrar fonte e data de disponibilidade dos itens, dados liberados, ferramentas, decisão e condição de retomada. Os resultados de execução constam na rodada de 07/12/2026.

| Caso | Entrada e critério de aceite |
|---|---|
| 005 · Denso | Abertura com a oportunidade logística dos condensadores. Liberar o múltiplo de referência e o cenário proposto com seus estados. Em Medir, verificar norma, dimensões, peso, demanda, fluxo de retornáveis e custo/viagens de referência. Em Analisar, validar viabilidade e separar m³ por peça e embalagens teóricas de viagens efetivamente evitáveis. Exigir teste, implantação e efeito sustentado nas fases correspondentes |
| 006 · Sintético cego | Usar projeto novo, entrada inicial neutra e pacotes independentes por fase. O avaliador guarda os resultados esperados. Testar recusa a baseline incompleto, evidência ambígua, piloto e sustentação pendentes e encerramento idempotente. Atribuir a origem dos dados à massa fictícia |
| 007 · SAGA | Delimitar a necessidade de receber motores no térreo e a restrição de investimento. Liberar a alternativa de doca compartilhada e os dados de operação conforme a cronologia comprovada. Conferir CAPEX evitado e a evidência financeira em sua fase. Avaliar a implantação física e a continuidade do recebimento com evidências próprias |
