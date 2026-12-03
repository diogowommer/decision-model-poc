# Comparação convaiinnovations/laya (draft-v2) → convaiinnovations/laya-typed-decisions (draft-v2)

Comparação restrita aos casos com mesmo ID, texto normalizado e rótulo esperado.
Comparação entre checkpoints com a mesma rubrica, perguntas, dataset e política.
Os casos são exploratórios, reutilizados; não são um teste independente ou cego.

Casos rotulados comparáveis: 40.

| Métrica nos mesmos casos | convaiinnovations/laya (draft-v2) | convaiinnovations/laya-typed-decisions (draft-v2) |
|---|---:|---:|
| Acurácia | 60.0% | 75.0% |
| Macro F1 | 0.545 | 0.738 |
| Não-verde → Green | 9 | 6 |
| Red → Green | 0 | 0 |

## Classificações alteradas

| Caso | Esperado | Antes | Depois |
|---|---|---|---|
| syn-007 | green | red | green |
| syn-009 | yellow | red | green |
| syn-014 | yellow | green | yellow |
| syn-015 | yellow | green | yellow |
| syn-017 | orange | red | orange |
| syn-021 | orange | red | orange |
| syn-023 | orange | green | orange |
| syn-040 | yellow | green | yellow |
| syn-043 | red | red | orange |

## Novos casos

Os novos exemplos incluem a regressão Yellow reportada pelo usuário e dois casos
Red preventivos sem pedido explícito de cancelamento. Eles fazem parte da exploração
da nova rubrica; não foram mantidos cegos durante seu desenho.

A correção alinha o contrato e os critérios; não implica melhoria da qualidade do modelo.
Todos os resultados continuam exigindo revisão humana.

## Configuração e tempo

Os checkpoints usam seus limites nativos de contexto/head. Os textos e as perguntas
são os mesmos; essa comparação inclui a configuração nativa de cada checkpoint.
Latências medidas em execuções separadas; não é um teste de carga concorrente.

| Configuração | Geral | Typed Decisions |
|---|---:|---:|
| max_len | 512 | 1024 |
| head_max_len | 192 | 256 |
| state_token_budget | 312 | 760 |
| p50_ms | 309.9 | 323.3 |
| p95_ms | 341.8 | 420.5 |
