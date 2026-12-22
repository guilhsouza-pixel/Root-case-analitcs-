# Proposta de persistência durável do DMAIC

O aplicativo grava o estado, as evidências e as avaliações em SQLite. Em ambientes efêmeros, o uso de `/tmp` permite a gravação durante a vida da instância. A recuperação em outra instância requer um banco compartilhado. A proposta mantém o SQLite para uso local e introduz um adaptador PostgreSQL atrás das operações de persistência existentes. A adoção depende de autorização para um ambiente de homologação e da política de dados da organização.

## Modelo de dados

| Entidade | Chave e conteúdo |
|---|---|
| `projects` | UUID, nome, organização, fase ativa, versão de concorrência, datas de criação e atualização. Na migração, guardar o identificador original do projeto |
| `project_members` | Projeto, usuário autenticado e papel. Chave por projeto e usuário, com índice adicional por usuário e projeto |
| `project_phase_state` | Projeto e fase. JSONB versionado para o payload existente, estado de conclusão e sequência da versão |
| `evidence` e `evidence_versions` | Uma identidade de evidência por projeto e código de origem. Cada revisão mantém fonte, período, data de disponibilidade, fase de liberação, classificação e texto. Revisões anteriores somente para leitura pela aplicação |
| `decision_events` | Evento append-only por projeto com fase, data de corte, autor, status, bloqueios, ferramentas, snapshot e horário UTC. Índice por projeto e sequência, com índice único parcial para encerramento |
| `decision_evidence_links` | Evento, finalidade do vínculo (gate, causa, benefício) e revisão da evidência. Usar chaves estrangeiras compostas com ID do projeto para impedir referências entre projetos |

Conservar os metadados legados em JSONB e usar datas SQL para datas estruturadas. Manter datas, autoria e referências ausentes como nulas. A procedência migrada deve incluir a chave local, a sequência e o formato original do evento. Entradas históricas que possuem apenas um snapshot JSON devem preservá-lo integralmente. Um vínculo relacional só deve ser criado quando for possível determinar a revisão original.

## Transações e acesso

- Executar a gravação de estado, revisões e eventos na mesma transação. Adotar versão otimista no projeto e idempotência por comando. Em edição concorrente, reler a revisão atual e devolver o conflito ao usuário. Gravar no evento as revisões efetivamente consultadas pelo gate.
- Associar autenticação a UUID de usuário e projetos por vínculo de acesso. Ativar RLS nas tabelas expostas e testar leitura e escrita para membro, usuário de outro projeto e usuário anônimo. O aplicativo deve operar com privilégios limitados. Reservar credenciais administrativas às rotinas autorizadas de migração e manutenção. [Row Level Security](https://supabase.com/docs/guides/database/postgres/row-level-security)
- Para o backend Streamlit, validar ligação TLS e escolher conexão direta ou Supavisor em modo sessão conforme rede e duração das conexões. Medir carga antes de ajustar o pool. [Conexões PostgreSQL e Supavisor](https://supabase.com/docs/guides/database/connecting-to-postgres)
- Se o uso compartilhado incluir mapeamentos, checklist e formulários legados, incluir essas tabelas no inventário e preservar o escopo original. Confirmar a associação dos nomes locais às identidades autorizadas antes do corte.

## Migração e validação

1. Exportar uma cópia consistente do SQLite para um ambiente aprovado, com manifesto de contagem por projeto e tabela, versão de esquema e hashes dos eventos. Verificar o backup por restauração.
2. Importar um lote fictício com migrações versionadas e operação repetível por chave de origem. Comparar eventos, fase ativa, impactos financeiros, evidências, períodos, disponibilidade e estado de encerramento. Simular uma falha no meio do checkpoint e uma edição simultânea.
3. Repetir os casos homologados com o adaptador PostgreSQL. Testar isolamento por projeto, retomada a partir de outra instância, idempotência e recuperação após falha. Confirmar equivalência dos snapshots mediante edição de uma evidência.
4. Em corte autorizado, suspender gravações locais durante a exportação final e validar o manifesto antes de redirecionar a aplicação. Manter o backup SQLite sob controle de acesso. Em reversão, congelar novas gravações e exportar os eventos PostgreSQL criados após o corte para conciliação antes de restaurar a operação.
5. Definir com o responsável de dados o prazo de retenção, a frequência de backup e os objetivos de perda de dados e tempo de recuperação. Registrar o exercício de restauração com tempos medidos.

## Prova de conceito isolada de 22/12/2026

O [adaptador Checkpoints](../core/checkpoint_store.py) implementa a gravação do Coordenador com SQLite e PostgreSQL. A tela continua usando o banco original. A prova de conceito usa tabelas próprias de revisões imutáveis e eventos ordenados, com gravação em uma transação, chave de versão para rejeitar sessão desatualizada e índice parcial de encerramento único por projeto. O modelo relacional completo acima continua como proposta.

A migração é por projeto e aceita o esquema SQLite da versão integrada. A origem abre em modo somente leitura. Um snapshot consistente guarda fase, dados das fases, conclusões, evidências com metadados e datas, além do histórico original com IDs, horários e detalhes. A comparação integral ocorre antes do commit. Repetir o mesmo lote não duplica eventos nem substitui revisões posteriores. Um lote diferente para a mesma origem falha. Abra uma sessão por projeto e por editor. Após migrar, use `restore(project)` na mesma sessão que fará a próxima gravação.

Os [testes de contrato](../tests/test_checkpoint_store.py) exercitam os dois bancos com as mesmas asserções. Os dois primeiros cenários usam projetos sintéticos distintos com o mesmo código de evidência. O terceiro executa TC008, migra e abre o destino em outra conexão. Resultado nos dois bancos, confirmado pelo [job de homologação](https://github.com/guilhsouza-pixel/Root-case-analitcs-/actions/runs/51087057716/job/157746937870) com 181 testes aprovados e nenhum teste pulado.

| Ensaio | Resultado |
|---|---|
| Origem TC008 e destino | 7 evidências, 31 eventos, 1 encerramento. Estado, evidências e histórico equivalentes |
| Repetição e retomada | Reimportação idempotente, snapshot v1 preservado depois da revisão v2. Nova sessão recupera o projeto |
| Isolamento lógico | Atualização em A não alterou B. Projeto ausente recusado |
| Conflito e falha transacional | Escrita obsoleta rejeitada. Segunda tentativa de encerramento falhou após inserir a revisão e a transação reverteu a mudança de estado e evidências |

Reprodução em Linux x86-64 com Python 3.11 ou 3.12, em ambiente de desenvolvimento que aceite sockets Unix. O teste cria seu próprio PostgreSQL descartável via pgserver. Não usa DSN corporativo.

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q tests/test_checkpoint_store.py -k sqlite
TEST_LOCAL_PG=1 python -m pytest -q tests/test_checkpoint_store.py -k postgresql
```

O CI ativa a segunda matriz automaticamente. Fora do CI os testes PostgreSQL são opcionais para preservar o teste local sem servidor. O ensaio demonstra persistência entre conexões, não restauração operacional de backup após desastre. Permanecem fora do escopo desta prova a migração de formulários legados, autorização por identidade e RLS, dimensionamento do histórico, retenção, backup restaurado em outra infraestrutura e corte de produção.
