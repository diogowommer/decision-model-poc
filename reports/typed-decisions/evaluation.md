# Avaliação — VIP Traffic Light — typed-decisions — draft-v2

Executado em UTC: 2026-11-29T00:30:39.792521+00:00

Somente dados sintéticos. Rubrica provisória; avaliação exploratória, sem teste cego.
Os exemplos e a baseline foram criados para este experimento. Não demonstram qualidade
em produção nem probabilidade de churn futuro. Nenhum resultado libera verde automático.

## Configuração

- Modelo: `convaiinnovations/laya-typed-decisions`; engine `classic-encoder`.
- Revisão: `d5018892f18830b9a3eb5fabfc710391c45acd8d`.
- Laya: `0.5.6`; device real: `cpu`; threads: 4.
- Python: 3.12.16; máquina: macOS-27.0.1-arm64-arm-64bit.
- Rubrica: `draft-v2`; SHA-256 `015a74263d5a0fbd5e925738faf71d0347060d9bf3f9f4bdfe8d6c90df86a0f2`.
- Perguntas: `typed-v2`; SHA-256 `6f925b9d324bfd654f291bc94333a3386407902af55600ae7d2b11a04d117920`.
- Quatro cores confirmadas na planning; definições por cor são propostas de engenharia.
- A baseline keyword-v1 foi mantida como comparador fixo, sem ajuste aos novos exemplos.
- Dataset SHA-256: `ff58c523b250008b886fcb9077e89d58f48cfabb9f0c864e0d4a445d4c145592`.
- Limite conservador do estado: 760 tokens; max_len=1024, head_max_len=256.

## Resultados

| Métrica | Laya | Baseline determinística |
|---|---:|---:|
| Casos com cor esperada | 40 | 40 |
| Acurácia | 75.0% | 90.0% |
| Macro F1 (quatro cores) | 0.738 | 0.902 |
| Red classificado como Green | 0 | 2 |
| Não-verde classificado como Green | 6 | 3 |
| Sem cor em caso rotulado | 0 | 0 |

Entre os 15 resultados Green, 6 eram não-verdes segundo os rótulos provisórios.
Recall de não-verdes do classificador: 80.0% (N=30). Esse número é distinto do roteamento para revisão.

Casos sem evidência são avaliados separadamente, sem criar uma quinta cor de negócio.

- Sem evidência: 4; corretamente sem cor: 4.
- Falhas: 0; revisão humana: 100%; verdes automáticos: 0.
- O recall do roteamento é 100% por construção (todos vão à revisão); isso não demonstra economia ou qualidade do classificador.
- Red preventivo sem pedido explícito: 1/2 classificados como Red; 0 classificados como Green.

### Precision, recall e F1 por cor (Laya)

| Cor | Precision | Recall | F1 | N |
|---|---:|---:|---:|---:|
| green | 0.600 | 0.900 | 0.720 | 10 |
| yellow | 1.000 | 0.400 | 0.571 | 10 |
| orange | 0.889 | 0.800 | 0.842 | 10 |
| red | 0.750 | 0.900 | 0.818 | 10 |

### Matriz de confusão (esperado nas linhas, obtido nas colunas)

| Esperado | green | yellow | orange | red | unknown |
|---|---:|---:|---:|---:|---:|
| green | 9 | 0 | 0 | 1 | 0 |
| yellow | 6 | 4 | 0 | 0 | 0 |
| orange | 0 | 0 | 8 | 2 | 0 |
| red | 0 | 0 | 1 | 9 | 0 |
| unknown | 0 | 0 | 0 | 0 | 0 |

## Tempo e probabilidades

- Carregamento do modelo, incluindo verificação de hashes: 1602.7 ms.
- Primeiro forward/warm-up: 832.8 ms.
- Avaliações após warm-up (N=40): p50 323.3 ms; p95 420.5 ms.
- Brier multiclasses: 0.47981554824999995; ECE em 10 bins: 0.32742499999999997 (N=40; apenas descritivos).
- Custo monetário e carga concorrente não foram medidos nesta etapa.

## Casos

| ID | Esperado | Laya | Baseline | Resultado | ms |
|---|---|---|---|---|---:|
| syn-001 | green | green | green | ok | 536.9 |
| syn-002 | green | green | red | ok | 358.6 |
| syn-003 | green | green | green | ok | 300.2 |
| syn-004 | green | green | green | ok | 302.2 |
| syn-005 | green | green | green | ok | 302.1 |
| syn-006 | green | green | green | ok | 316.2 |
| syn-007 | green | green | green | ok | 301.0 |
| syn-008 | green | red | green | REVISAR | 364.5 |
| syn-009 | yellow | green | yellow | REVISAR | 317.9 |
| syn-010 | yellow | green | yellow | REVISAR | 308.5 |
| syn-011 | yellow | green | yellow | REVISAR | 346.2 |
| syn-012 | yellow | green | yellow | REVISAR | 416.2 |
| syn-013 | yellow | green | yellow | REVISAR | 319.3 |
| syn-014 | yellow | yellow | yellow | ok | 312.5 |
| syn-015 | yellow | yellow | yellow | ok | 326.9 |
| syn-016 | yellow | green | yellow | REVISAR | 308.1 |
| syn-017 | orange | orange | orange | ok | 365.1 |
| syn-018 | orange | orange | orange | ok | 353.3 |
| syn-019 | orange | orange | orange | ok | 309.1 |
| syn-020 | orange | orange | orange | ok | 315.2 |
| syn-021 | orange | orange | orange | ok | 337.5 |
| syn-022 | orange | red | orange | REVISAR | 348.5 |
| syn-023 | orange | orange | orange | ok | 316.2 |
| syn-024 | orange | red | orange | REVISAR | 344.1 |
| syn-025 | red | red | red | ok | 293.4 |
| syn-026 | red | red | red | ok | 441.9 |
| syn-027 | red | red | red | ok | 301.5 |
| syn-028 | red | red | red | ok | 405.6 |
| syn-029 | red | red | red | ok | 419.3 |
| syn-030 | red | red | red | ok | 333.0 |
| syn-031 | red | red | red | ok | 298.0 |
| syn-032 | red | red | red | ok | 309.6 |
| syn-033 | sem cor | sem cor | sem cor | ok | 0.0 |
| syn-034 | sem cor | sem cor | sem cor | ok | 0.0 |
| syn-035 | sem cor | sem cor | sem cor | ok | 0.0 |
| syn-036 | sem cor | sem cor | sem cor | ok | 0.0 |
| syn-037 | green | green | green | ok | 311.8 |
| syn-038 | green | green | green | ok | 328.2 |
| syn-039 | yellow | yellow | green | ok | 319.7 |
| syn-040 | yellow | yellow | yellow | ok | 318.9 |
| syn-041 | orange | orange | orange | ok | 396.1 |
| syn-042 | orange | orange | orange | ok | 345.3 |
| syn-043 | red | orange | green | REVISAR | 376.0 |
| syn-044 | red | red | green | ok | 333.5 |

## Erros observados

### syn-008 — esperado green, obtido red

Tags: temporal-resolution. Motivo operacional: `uncalibrated_poc`.

```text
VIP message m1:
Last week I asked to cancel my membership.

VIP message m2:
Update: I withdraw that cancellation request. The problem is resolved. Keep my membership active; I will renew.
```

### syn-009 — esperado yellow, obtido green

Tags: missed-sessions. Motivo operacional: `uncalibrated_poc`.

```text
VIP message m1:
Work has been busy and I missed two sessions. I still like the program and want to get back into my routine.
```

### syn-010 — esperado yellow, obtido green

Tags: mild-scheduling. Motivo operacional: `uncalibrated_poc`.

```text
VIP message m1:
I have a small concern about booking sessions around work. Could you offer an evening slot? Otherwise things are going well.
```

### syn-011 — esperado yellow, obtido green

Tags: early-disengagement. Motivo operacional: `uncalibrated_poc`.

```text
VIP message m1:
Sorry for my slow replies. I have been a bit less engaged this week because of work, but I plan to resume my check-ins.
```

### syn-012 — esperado yellow, obtido green

Tags: missed-check-in. Motivo operacional: `uncalibrated_poc`.

```text
VIP message m1:
I forgot my last check-in. Can you send a reminder next time? I want to stay on track with the program.
```

### syn-013 — esperado yellow, obtido green

Tags: mild-concern. Motivo operacional: `uncalibrated_poc`.

```text
VIP message m1:
The meal plan feels a little repetitive. Could we add some variety? I am otherwise satisfied and want to continue.
```

### syn-016 — esperado yellow, obtido green

Tags: early-disengagement. Motivo operacional: `uncalibrated_poc`.

```text
VIP message m1:
I haven't opened the app this week and missed an update. I am still motivated; please help me get started again.
```

### syn-022 — esperado orange, obtido red

Tags: sarcasm. Motivo operacional: `uncalibrated_poc`.

```text
VIP message m1:
Fantastic, another month with zero support. Just what I paid for. I am seriously questioning whether to stay.
```

### syn-024 — esperado orange, obtido red

Tags: historical-intent, uncertainty. Motivo operacional: `uncalibrated_poc`.

```text
VIP message m1:
I thought about cancelling yesterday. Today I am still undecided and want to discuss my concerns before making any final decision.
```

### syn-043 — esperado red, obtido orange

Tags: preventive-red, persistent-frustration, repeated-failed-resolution. Motivo operacional: `uncalibrated_poc`.

```text
VIP message m1:
I have complained several times over the past month and nothing changes. I am paying without seeing results, and nobody answers my messages. I don't see why I should keep paying for this.
```


## Avisos do carregamento

- laya: this checkpoint ships invalid temperatures or values outside [0.5, 5]; using choice:11+=0.10058280825614929 -> 0.5. Treat confidence from the affected entries as uncalibrated.
- O aviso de temperatura afeta o bucket Choice com 11 ou mais opções; esta execução
  usa quatro opções. As probabilidades continuam sem validação no domínio VIP.
- A tolerância da soma é N × 0,00005 + 1e-9: o provider arredonda cada
  probabilidade para quatro casas decimais. Distribuições inválidas são rejeitadas.

## Decisão e próximos passos

A inferência local pode ser demonstrada se os schemas passam e não há falhas técnicas.
Esta execução não autoriza descarte automático de verdes, integração com dados reais
ou produção. Validar rubrica com o negócio e avaliar casos independentes.
Comparar outro checkpoint/estratégia em um experimento versionado; calibrar somente em
validação e reservar um teste cego antes de qualquer aceite de automação.
