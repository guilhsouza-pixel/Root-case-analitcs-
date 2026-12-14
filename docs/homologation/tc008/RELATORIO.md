# TC008 — Conferência fictícia de ordens

O segundo caso sintético executou as cinco fases com SQLite reaberto a cada etapa. O primeiro resultado coincidiu com a chave do avaliador nos sete campos de comparação, incluindo nove decisões, indicadores, cronologia, encerramento único e preservação da fonte original.

## Protocolo

Os dados são agregados fictícios. O roteiro carrega o CSV e os pacotes operacionais em ordem e grava o retorno do Coordenador. A chave foi calculada diretamente das contagens e das regras de negócio e permaneceu fora do processo que executou o Coordenador. O código, o CSV e a chave foram congelados antes da primeira execução. A comparação foi feita depois de salvar a saída original. A autoria do ensaio e da chave foi da mesma sessão. A independência está no cálculo e na separação das entradas do Coordenador.

| Artefato | SHA-256 ou identidade Git |
|---|---|
| Árvore congelada | `4e8474ec6c1235dcaaca3935cde47ecf2a163167` |
| Commit local congelado | `3d4adecaa8640da7e14856eb02e5920eaf25a893` |
| Commit remoto com a mesma árvore | [2050792](https://github.com/guilhsouza-pixel/Root-case-analitcs-/commit/2050792ac25832db31e4a00801f22309b68b195a) |
| [Contagens fictícias](observacoes.csv) | `fd63c5d35900ebaaa969ea2f7039d8e6d91c3d307a4e5afb03a40740c1341ccc` |
| [Chave de avaliação](chave_avaliacao.json) | `024d4e69c34c20485d4e9a675e971d80a6bf8e9e9be7639c461bc68c500a9e38` |
| [Roteiro de execução](executar.py) | `8df1b80bda2ca9207b50854bfb5df6c50da3d67028f22e3e4606ac1a51e09479` |
| [Primeiro resultado, integral](primeiro_resultado.json) | `019af391ad3be784df22977af466301d598ad1ae679944438826ee1daae63fbd` |

## Comparação

| Etapa | Esperado e observado no primeiro ensaio |
|---|---|
| Definir | Avançou com o relato inicial e a definição do indicador Y |
| Medir, denominador pendente | Bloqueou em `MEASURE_MISSING_BASELINE` |
| Medir, janela fechada | Avançou com 18 de 200, taxa de 9,0% |
| Analisar, antes da data de liberação | Bloqueou com `FUTURE_INFORMATION_LEAK` e `CAUSE_WITHOUT_EVIDENCE`. O ensaio ficou fora das evidências visíveis |
| Analisar, na data de liberação | Avançou. Comparação 3/100 com checagem e 11/100 sem checagem, diferença descritiva de 8 p.p. |
| Melhorar, piloto concluído | Piloto de 2/80, taxa de 2,5%. Gate bloqueado enquanto faltava o registro de implantação |
| Melhorar, implantação registrada | Avançou com a instrução revisada e a identificação da evidência de implantação |
| Controlar, declaração indevida | Taxa de 3/200, ou 1,5%. Bloqueou a promoção da estimativa a saving direto realizado, sem evidência de realização financeira |
| Controlar, classificação ajustada no roteiro pré-definido | Encerrou uma vez. Cost avoidance estimado de R$ 300 (4 h × R$ 75/h). Saving direto realizado neste cenário de R$ 0 |

A observação causal se limita ao cenário do ensaio fictício. A sustentação se refere às três janelas do caso. Após editar a referência da evidência A1 de v1 para v2, as avaliações anteriores conservaram a referência v1. O ajuste da classificação financeira era uma etapa do roteiro congelado. Uma verificação posterior do filtro por projeto vazio foi executada em outro banco e reproduziu o primeiro JSON byte a byte.

## Reprodução

A partir da raiz do repositório, após instalar `requirements-dev.txt`, use um caminho de SQLite novo.

```bash
PYTHONPATH=. python docs/homologation/tc008/executar.py \
  docs/homologation/tc008/observacoes.csv /tmp/tc008-replay.sqlite > /tmp/tc008-replay.json
diff -u docs/homologation/tc008/primeiro_resultado.json /tmp/tc008-replay.json
```
