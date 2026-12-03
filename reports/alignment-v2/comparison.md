# Comparação draft-v1 → draft-v2

Comparação restrita aos casos com mesmo ID, texto normalizado e rótulo esperado.
A rubrica e as instruções mudaram; os casos foram reutilizados e não são um teste cego.
As métricas globais dos lotes de 32 e 40 casos rotulados não são uma comparação pareada.

Casos rotulados comparáveis: 32.

| Métrica nos mesmos casos | draft-v1 | draft-v2 |
|---|---:|---:|
| Acurácia | 65.6% | 53.1% |
| Macro F1 | 0.582 | 0.447 |
| Não-verde → Green | 9 | 8 |
| Red → Green | 0 | 0 |

## Classificações alteradas

| Caso | Esperado | Antes | Depois |
|---|---|---|---|
| syn-007 | green | green | red |
| syn-009 | yellow | green | red |
| syn-017 | orange | orange | red |
| syn-021 | orange | orange | red |
| syn-022 | orange | orange | red |

## Novos casos

Os novos exemplos incluem a regressão Yellow reportada pelo usuário e dois casos
Red preventivos sem pedido explícito de cancelamento. Eles fazem parte da exploração
da nova rubrica; não foram mantidos cegos durante seu desenho.

A correção alinha o contrato e os critérios; não implica melhoria da qualidade do modelo.
Todos os resultados continuam exigindo revisão humana.
