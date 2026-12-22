# TC009 · CEP logístico

O objetivo é detectar períodos que merecem investigação em duas medições fictícias. As séries têm 25 períodos ordenados. Uma mede o tempo de parada em minutos, a outra conta unidades não conformes entre as inspecionadas. Cada unidade entra no numerador no máximo uma vez. O período 17 tem variantes com perturbação. As séries de referência são controles sintéticos sem sinais pela regra testada.

## Resultados esperados e observados

As linhas centrais, todos os pares LIC/LSC e os pontos sinalizados coincidiram com a chave. Os limites de p na tabela são para n = 100. Na execução cada lote recebeu seus próprios limites, com n entre 80 e 200. As proporções aparecem em escala de zero a um.

| Série | LC | LIC | LSC | Posições esperadas | Posições obtidas |
|---|---:|---:|---:|---|---|
| I · referência | 30,040000 | 25,939823 | 34,140177 | nenhuma | nenhuma |
| MR · referência | 1,541667 | 0 | 5,036625 | nenhuma | nenhuma |
| I · pico | 31,040000 | 22,063936 | 40,016064 | 17 | 17 |
| MR · pico | 3,375000 | 0 | 11,026125 | 17 e 18 | 17 e 18 |
| p · referência | 0,101538 | 0,010926 | 0,192151 | nenhuma | nenhuma |
| p · pico | 0,112308 | 0,017584 | 0,207031 | 17 | 17 |

A amplitude móvel é identificada pelo segundo ponto de cada par. O salto no período 17 e a volta no 18 justificam os dois sinais de MR. Um sinal pede investigação da coleta e da operação. Ele não identifica a causa. O ensaio de fase I recalcula os limites em cada cenário. Não há monitoramento de fase II com limites congelados nesta versão.

## Reprodução

- [Massa sintética](observacoes.csv) e [chave congelada](chave.json). A [referência Decimal](referencia.py) foi executada antes da implementação do motor. Usa apenas a biblioteca padrão. A independência é computacional, com mesma autoria e convenções matemáticas.
- [Testes matemáticos e entradas inválidas](../../../tests/test_cep.py) com tolerância absoluta de 1e-12 nos limites e centros. O teste exige posição exata dos sinais. [AppTest](../../../tests/test_cep_ui.py) cobre upload, navegação, seleção, bloqueios e troca de série.
- Na raiz do repositório, execute os comandos abaixo em Linux. O segundo comando termina sem diferenças quando a chave é reproduzida.

```bash
python docs/homologation/tc009/referencia.py > /tmp/tc009-chave.json
cmp docs/homologation/tc009/chave.json /tmp/tc009-chave.json
python -m pytest -q tests/test_cep.py tests/test_cep_ui.py
```

Para reproduzir na interface, importe o CSV e confira o mapeamento de tempo de parada, unidades não conformes e inspecionadas. Em **Capabilidade**, escolha **Medida individual** para o tempo ou **Unidades não conformes com amostra variável** para a fração. Confirme a sequência. Para o cenário com pico, repita a importação selecionando a coluna correspondente com sufixo `_com_pico` no lugar da referência. A numeração indica a posição após filtros e ordenação.

## Catálogo e critérios

| Carta | Entrada e decisão do seletor | Cálculo |
|---|---|---|
| I-MR | Uma medida contínua por instante, intervalos comparáveis, ordem conhecida | Disponível. MR é o módulo da diferença consecutiva. I usa média ± 3 MR médio / 1,128. MR usa limites 0 e 3,267 × MR médio |
| p | Contagens inteiras d e n por lote, n positivo, 0 ≤ d ≤ n, probabilidade comum e unidades independentes | Disponível. p médio = soma de d / soma de n. Limites p médio ± 3 √(p médio × (1 − p médio) / n), truncados em [0,1] |
| X̄-R | Medidas contínuas em subgrupos racionais constantes, n de 2 a 10 | Recomendação. Planejar médias e amplitudes por subgrupo |
| X̄-S | Mesmo desenho, n acima de 10 | Recomendação. Planejar médias e desvios por subgrupo |
| np | Número de unidades não conformes, n fixo, interesse na contagem | Recomendação. Se n variar, preferir p |
| c | Defeitos, inclusive múltiplos por unidade, oportunidade constante | Recomendação. Exigir exposições equivalentes |
| u | Defeitos por exposição variável | Recomendação. Exigir exposição positiva por período |

O corte de 20 períodos para triagem e a divisão de subgrupos em 10 são escolhas desta versão. A adequação do plano, a estabilidade e o volume para uma decisão de capacidade exigem revisão técnica própria. O painel pede confirmação explícita da sequência e usa ordem estável por data, ou ordem do arquivo sem data. Não descarta lacunas de medição no CEP. Rejeita séries curtas, variação nula, valores ausentes, infinitos, frações de unidade, denominadores inválidos e pares incompletos. Na carta p, frequência esperada abaixo de 5 em alguma classe gera ressalva sobre aproximação normal. Investigar dependência, mudança de composição e sobredispersão antes de concluir.

O gráfico exploratório legado mantém média ± 3 desvios amostrais. O painel de capacidade usa a função `assessed_capability` com sigma intraprocesso de MR médio / 1,128 e reaproveita a fórmula legada em `analytics.capability`. Essa função matemática isolada não verifica o processo. A tela exige confirmação de estabilidade e modelo normal, ausência de sinais em ambas as cartas, fonte declarada e dois limites externos finitos e ordenados. O responsável deve verificar a autenticidade da fonte. Nenhum resultado é promovido automaticamente a evidência do gate.

**Regra ativa.** Somente pontos estritamente fora de LIC/LSC. Igualdade não gera sinal. **Proposta para outra rodada.** Avaliar nove pontos consecutivos do mesmo lado da LC e seis estritamente crescentes ou decrescentes, sinalizando o último ponto. Igualdade com a LC interrompe a primeira sequência e empates interrompem a tendência. Restringir o ensaio inicial à carta I, verificar falsos alarmes e manter as regras desligadas até validação.

Referências metodológicas do NIST para [individuais](https://www.itl.nist.gov/div898/handbook/pmc/section3/pmc322.htm), [fatores de amplitude](https://www.itl.nist.gov/div898/handbook/pmc/section3/pmc321.htm), [proporções](https://www.itl.nist.gov/div898/handbook/pmc/section3/pmc332.htm) e [capacidade](https://www.itl.nist.gov/div898/handbook/pmc/section1/pmc16.htm).
