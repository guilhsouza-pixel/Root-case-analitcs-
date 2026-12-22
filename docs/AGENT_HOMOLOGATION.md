# Homologação dos Agentes Lean Six Sigma

## Rodada de 22/12/2026 · Persistência e CEP logístico

**Parecer.** Liberar para homologação isolada com massas fictícias. Manter pendente o aceite corporativo e de produção. Nenhum merge ou corte de banco. A base foi conferida pelo conteúdo de todos os arquivos no commit [494d0ba6](https://github.com/guilhsouza-pixel/Root-case-analitcs-/commit/494d0ba6bba0e67bcdd0888e20799e74c2889a3f) da branch integrada. Os [comandos, versões e logs](homologation/execucao-2026-12-22.txt) separam resultados locais e remotos.

| Recorte | Antes | Depois |
|---|---|---|
| Suíte | 117 aprovados localmente antes da edição | [181 aprovados no Actions](https://github.com/guilhsouza-pixel/Root-case-analitcs-/actions/runs/51087057716), incluindo os 117 originais sem editar seus testes. Localmente 178 aprovados e 3 PostgreSQL pulados por restrição de socket |
| Persistência | SQLite no aplicativo e proposta para PostgreSQL | [Prova isolada](DMAIC_PERSISTENCIA_DURAVEL.md) com 3 cenários em cada banco, incluindo migração completa de TC008. Aplicativo sem troca de banco |
| CEP | Gráfico de média e três desvios da amostra e recomendação genérica | [TC009 e catálogo](homologation/tc009/RELATORIO.md) com I-MR e p, alertas e tabela de limites por ponto. Outras cinco cartas somente recomendadas |
| Capacidade | Tela sugeria mínimo e máximo observados como especificações | Campos em branco, fonte obrigatória, estabilidade declarada, triagem de sinais em I e MR, sigma intraprocesso. Mudança de série exige nova confirmação |
| Controle | Recomendação dependia da declaração de uso | Se o responsável optar por CEP, o roteador leva em conta o plano de amostragem. Plano de controle continua independente |
| Interface | Página Capabilidade e gráfico exploratório existentes | Mesma navegação. AppTest cobre o fluxo das cartas e o formulário do Coordenador. Avaliação manual em dispositivo e leitor de tela pendente |

### Parecer dos três PRs

Todos estavam abertos em rascunho com destino a `main` em `ff25eba56e24b5c870775105be6c99bda32e94ad`. A nova branch é `feat/cep-tc009-persistence`.

| Referência | Verificação e decisão |
|---|---|
| [#4](https://github.com/guilhsouza-pixel/Root-case-analitcs-/pull/4) · `ceed9c44` | O único hunk troca a lista fixa de ferramentas de Analyze por nove campos contextuais. A versão integrada já cobre os nove e exige justificativa em “Ferramentas utilizadas e justificativa”. Preserva registros de rótulos anteriores. Sobreposição funcional, sem reaplicar o patch |
| [#5](https://github.com/guilhsouza-pixel/Root-case-analitcs-/pull/5) · `d20ea7e0` | Ancestral da integração, 39 commits à frente na integrada e zero exclusivos no PR. 18 testes do importador passaram. Manter correção posterior do SpreadsheetML |
| [#6](https://github.com/guilhsouza-pixel/Root-case-analitcs-/pull/6) · `90be407b` | Ancestral da integração, 10 commits à frente na integrada e zero exclusivos no PR. Coordenador, regras de evidência, persistência e interface passaram na regressão. Nenhum PR foi fechado ou alterado |

### Evidências dos ensaios

- **Importador.** XLS binário BIFF8, XLSX, XLSX renomeado, CSV, HTML com extensão XLS e SpreadsheetML 2003 aprovados no recorte sintético. Inclui abas, índices esparsos, tipos, codificações, erros e mapeamento. O AppTest de SpreadsheetML confirma a soma 32 na massa de teste. Não foi identificada amostra real explicitamente destinada a este ensaio.
- **TC001–004.** Megatech, Bosch, Planmar e Pilkington mantêm os testes de cronologia, premissas e bloqueios de medição. **TC005–007.** Denso bloqueia ausência e divergência do baseline, o sintético percorre as fases e SAGA preserva a distinção entre CAPEX e benefício recorrente. Os testes de bloqueio não encerram os projetos reais.
- **TC008.** Comparação byte a byte com o [resultado original](homologation/tc008/primeiro_resultado.json) sem diferenças. Na migração, estado, 7 evidências, 31 eventos e único encerramento preservados em ambos os destinos.
- **TC009.** Os sinais previstos em I e p no ponto 17 e em MR nos pontos 17 e 18 coincidiram. Os testes incluem uma série com alerta exclusivo de MR, falhas de denominador e troca de dados. A ausência de sinal não valida estabilidade por si só.

### Entrega e pendências

1. [45d41b04](https://github.com/guilhsouza-pixel/Root-case-analitcs-/commit/45d41b0423ab2301a67eff90bd93649d87a02680) introduziu o armazenamento isolado e [passou em 121 testes](https://github.com/guilhsouza-pixel/Root-case-analitcs-/actions/runs/51085947776). [8e0f19ab](https://github.com/guilhsouza-pixel/Root-case-analitcs-/commit/8e0f19ab98b97af09305a388e603df3a715c5724) acrescentou o agente, a interface e a migração de TC008.
2. Antes de uso real, validar uma exportação corporativa autorizada com totais de controle, confirmar perfis de acesso e ensaiar restauração de backup. Os testes exercitam o isolamento por chave de projeto. Não demonstram autorização entre usuários.
3. Usar o [roteiro prospectivo Bosch–Kautex](ROTEIRO_BOSCH_KAUTEX.md) somente após confirmar a fase e as fontes. Nenhum dado real foi importado ou resultado financeiro atribuído.
4. Manter X̄-R, X̄-S, np, c, u e regras extras em planejamento até testes independentes. Para reverter a avaliação basta usar a branch de referência. A prova de conceito usa bases descartáveis e não migra o banco do aplicativo automaticamente.

## Rodada integrada de 14/12/2026

**Parecer técnico: apto para homologação integrada em ambiente de teste.** A branch `feat/dmaic-integrated-homologation` reúne o Coordenador DMAIC e o importador, com 117 testes locais aprovados. Foram preservados os 88 testes originais. O aceite de uso corporativo requer um arquivo real autorizado ou anonimizado que mantenha a estrutura do exportador, a continuidade de um percurso real completo com evidências primárias e a homologação de armazenamento durável antes de produção.

| Referência | Estado verificado no início |
|---|---|
| [PR nº 6 · Coordenador DMAIC](https://github.com/guilhsouza-pixel/Root-case-analitcs-/pull/6) | Aberto em rascunho. Head `90be407b47390d94afeec1a5ebb7d26c640f600b`. 88 testes locais e [88 no Actions](https://github.com/guilhsouza-pixel/Root-case-analitcs-/actions/runs/47860228627) |
| [PR nº 5 · Importador](https://github.com/guilhsouza-pixel/Root-case-analitcs-/pull/5) | Aberto em rascunho. Head `d20ea7e073b12c8edf1379e0f46df24f3473b442`. Sem run de PR localizado no head consultado |
| Base comum | `main` em `ff25eba56e24b5c870775105be6c99bda32e94ad` |
| Integração antes da correção | 93 testes. O conflito em `app.py` foi resolvido preservando os imports do Coordenador, do registro de evidências e do importador. [Merge na branch experimental](https://github.com/guilhsouza-pixel/Root-case-analitcs-/commit/7e6ced2d03ae5d42668e9250b2f0be14df209260) |

### Antes e depois

| Verificação | Antes | Depois |
|---|---|---|
| SpreadsheetML 2003 em `.xls` | Reproduziu `detect_kind: html` e erro de ausência de tabela HTML | Raiz `Workbook` no namespace SpreadsheetML reconhecida antes de HTML. Leitura de abas, células tipadas, lacunas e índices. Mesmo arquivo de reprodução devolveu `Quantidade = 28`. [Correção](https://github.com/guilhsouza-pixel/Root-case-analitcs-/commit/d018a633f18fe73a61f0945aed89412032892de1) |
| Evidências | A fase controlava a liberação. Fonte e metadados já podiam acompanhar o snapshot. Faltavam campos estruturados para período e disponibilidade | A fase e a data de corte controlam a disponibilidade. O parecer mantém origem, período, disponibilidade, classificação, IDs e vínculos estruturados com gate, causa ou benefício |
| Edição e recuperação | O checkpoint já era transacional, com snapshot para evidências visíveis | O esquema SQLite anterior é atualizado preservando registros e histórico. Um snapshot conserva o que o gate consultou mesmo após edição ou reabertura do projeto |
| Formulários | Y, baseline e notas de evidência disponíveis. Alinhamento, causa e classificação financeira dependiam do payload | Streamlit registra o papel de Y/X, alinhamento do baseline, causa e vínculo probatório, tipo, valor e status financeiro, recorrência e referência de dupla contagem |
| Suíte e cronologia | 88 testes no Coordenador e 93 na integração inicial | 117 testes locais. O TC008 foi congelado e executado à parte, com primeira saída preservada e quatro bloqueios esperados observados |

### Matriz de importação

| Formato | Entrada fictícia verificada | Verificações |
|---|---|---|
| XLS binário | Fixture BIFF8 de duas abas | Assinatura OLE, abas, leitura por nome e quantidade numérica |
| XLSX | Workbook OOXML de duas abas | Assinatura ZIP, listagem de abas, seleção e soma |
| XLSX renomeado | Mesmo conteúdo com extensão `.xls` | Detecção por conteúdo e mapeamento real no Streamlit |
| CSV | CSV Windows-1252 e cabeçalhos duplicados | Acentuação, delimitador, valores e unicidade de cabeçalho |
| HTML | Tabela com extensão `.xls` e HTML com declaração XML | Preservação do leitor HTML e mapeamento real no Streamlit |
| SpreadsheetML 2003 | Workbook no namespace Excel 2003 com extensão `.xls`, incluindo UTF-8, BOM e UTF-16 | Detecção, seleção por nome/índice, tipos, células mescladas, colunas/linhas com lacunas, cabeçalhos e mapeamento real no Streamlit |
| Erros | Arquivo vazio, XLSX inválido, aba ausente ou vazia | Mensagens tratadas na interface, com origem da falha preservada |

### Regressão dos sete casos e segundo caso cego

| Caso | Resultado da regressão versionada |
|---|---|
| 001 · Megatech | Liberação progressiva, validação técnica com ferramenta por contexto, evidência de implantação e percurso DMAIC |
| 002 · Bosch | Bloqueio de premissa material conflitante e de X como Y. Estimativa preservada como estimativa |
| 003 · Planmar | Inventário aceito como contexto. Gate rejeita seu uso como baseline de outro indicador |
| 004 · Pilkington | Bloqueio de causa/solução antecipadas e de baseline/fonte pendentes após recuperação |
| 005 · Denso | Driver de capacidade rejeitado como baseline do custo de transporte |
| 006 · Sintético cego | Reexecução das cinco fases, pacotes progressivos e encerramento único no SQLite |
| 007 · SAGA | Classificação de CAPEX evitado como pontual, com bloqueio de saving direto ou recorrência indevidos |

O TC008 passou pelas cinco fases no primeiro ensaio e comparou nove decisões com a chave independente do código do Coordenador. A regressão dos casos históricos refere-se às evidências e testes versionados. [Relatório do TC008 e primeiro resultado](homologation/tc008/RELATORIO.md)

### Catálogo de ferramentas e critérios verificados

Nesta rodada, **homologada no recorte** indica cobertura reproduzível da regra ou cálculo indicado. **Recomendada** indica o roteamento contextual do Coordenador. Algumas ferramentas possuem formulários na aplicação e ainda precisam de validação metodológica de ponta a ponta.

| Etapa | Implementado | Recomendado pelo Coordenador | Homologado no recorte |
|---|---|---|---|
| Definir | Formulário de problema, escopo, papéis e indicador. Checklist legado | Project Charter, SIPOC e VOC/CTQ conforme sinais do caso | Campos obrigatórios, meta sem baseline, cronologia de solução e causa. SIPOC e VOC/CTQ sem execução automatizada pelo Coordenador |
| Medir | Importação, mapeamento, definição de Y/baseline, Pareto, estratificação e tendências | MSA, estratificação e Pareto quando aplicáveis | Formatos da matriz, Pareto por contagem/custo, alinhamento declarado, bloqueio de baseline ou fonte ausente e exigência de MSA quando aplicável. MSA quantitativo pendente |
| Analisar | Registro de evidências, vínculo com causa, páginas de Ishikawa, 5 Porquês e matriz causa e efeito | Revisão de evidência, validação técnica, exploração causal, teste de hipótese e regressão conforme a pergunta | Causa estruturada com prova acessível e uso enxuto de QA. Inferência, regressão e execução automatizada das ferramentas causais pendentes |
| Melhorar | Formulário de piloto, risco e implantação, FMEA, esforço × impacto, 5W2H e antes × depois | Matriz de decisão, avaliação de risco e piloto por contexto | Gate de piloto, risco e implantação conforme critérios. Cálculo descritivo antes × depois. Comparação estruturada de alternativas ainda pendente no Coordenador |
| Controlar | Plano de controle, evidência de sustentação, benefício, Cp/Cpk e limites exploratórios | Plano de controle e CEP quando aplicável | Sustentação e reação conforme gate, governança de CEP/Cp-Cpk, classificação financeira, dupla contagem e encerramento único. Seleção automática de cartas e regras de causas especiais pendentes |
| Transversal | Coordenador, SQLite transacional, disponibilidade por fase e data e histórico de snapshots | Conforme os gatilhos da fase | Sete regressões, TC008, retomada e migração local. [Proposta de persistência durável](DMAIC_PERSISTENCIA_DURAVEL.md) |

A checagem metodológica depende da estrutura preenchida pelo responsável. Um vínculo com registro classificado como fato ou cálculo prova que a evidência foi apresentada ao gate dentro da fase e data permitidas. A equipe ainda precisa verificar a procedência, o recorte, a relação causal e os documentos financeiros originais. Projetos legados preservam dados textuais e evidências sem data. Esses registros continuam usando a regra de disponibilidade por fase.

### Execuções e versão

- A suíte local foi executada em Python 3.12.16, pytest 8.4.2, Streamlit 1.68.0, pandas 2.3.3, NumPy 2.5.5, openpyxl 3.1.5, xlrd 2.0.2, lxml 6.2.1 e Plotly 6.9.0. [Comandos e extrato de execução](homologation/execucao-2026-12-14.txt)
- O congelamento do TC008 passou com 116 testes em Python 3.11.18. A revisão posterior acrescentou o isolamento da consulta de histórico em caso de projeto vazio e seu teste. [Actions do congelamento](https://github.com/guilhsouza-pixel/Root-case-analitcs-/actions/runs/49324892330) · [Actions da branch experimental](https://github.com/guilhsouza-pixel/Root-case-analitcs-/actions?query=branch%3Afeat%2Fdmaic-integrated-homologation)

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
