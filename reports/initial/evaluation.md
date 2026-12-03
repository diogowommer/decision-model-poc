# Avaliação inicial — VIP Traffic Light

Executado em UTC: 2026-11-28T23:30:19.984747+00:00

Somente dados sintéticos. Rubrica provisória; avaliação exploratória, sem teste cego.
Os exemplos e a baseline foram criados para este experimento. Não demonstram qualidade
em produção nem probabilidade de churn futuro. Nenhum resultado libera verde automático.

## Configuração

- Modelo: `convaiinnovations/laya`; engine `classic-encoder`.
- Revisão: `246177e5cb70334c9831c0730864a93c836aac8f`.
- Laya: `0.5.6`; device real: `cpu`; threads: 4.
- Python: 3.12.16; máquina: macOS-27.0.1-arm64-arm-64bit.
- Rubrica: `draft-v1`; SHA-256 `0d59c05c4e2cd23a57eb483b512a81f15899b6fc9e86ef037c7f97a679368d6d`.
- Dataset SHA-256: `50fd3667187795d66b7ef407087615b9c9eea015da988dc176a275a8e34b4f7e`.
- Limite conservador do estado: 312 tokens; max_len=512, head_max_len=192.

## Resultados

| Métrica | Laya | Baseline determinística |
|---|---:|---:|
| Casos com cor esperada | 32 | 32 |
| Acurácia | 65.6% | 96.9% |
| Macro F1 (quatro cores) | 0.582 | 0.969 |
| Red classificado como Green | 0 | 0 |
| Não-verde classificado como Green | 9 | 0 |
| Sem cor em caso rotulado | 0 | 0 |

Casos sem evidência são avaliados separadamente, sem criar uma quinta cor de negócio.
- Sem evidência: 4; corretamente sem cor: 4.
- Falhas: 0; revisão humana: 100%; verdes automáticos: 0.
- O recall do roteamento é 100% por construção (todos vão à revisão); isso não demonstra economia ou qualidade do classificador.

### Precision, recall e F1 por cor (Laya)

| Cor | Precision | Recall | F1 | N |
|---|---:|---:|---:|---:|
| green | 0.438 | 0.875 | 0.583 | 8 |
| yellow | 0.000 | 0.000 | 0.000 | 8 |
| orange | 1.000 | 0.750 | 0.857 | 8 |
| red | 0.800 | 1.000 | 0.889 | 8 |

### Matriz de confusão (esperado nas linhas, obtido nas colunas)

| Esperado | green | yellow | orange | red | unknown |
|---|---:|---:|---:|---:|---:|
| green | 7 | 0 | 0 | 1 | 0 |
| yellow | 8 | 0 | 0 | 0 | 0 |
| orange | 1 | 0 | 6 | 1 | 0 |
| red | 0 | 0 | 0 | 8 | 0 |
| unknown | 0 | 0 | 0 | 0 | 0 |

## Tempo e probabilidades

- Carregamento do modelo, incluindo verificação de hashes: 2011.7 ms.
- Primeiro forward/warm-up: 594.2 ms.
- Avaliações após warm-up (N=32): p50 273.9 ms; p95 303.9 ms.
- Brier multiclasses: 0.471994709375; ECE em 10 bins: 0.15589374999999997 (N=32; apenas descritivos).
- Custo monetário e carga concorrente não foram medidos nesta etapa.

## Casos

| ID | Esperado | Laya | Baseline | Resultado | ms |
|---|---|---|---|---|---:|
| syn-001 | green | green | green | ok | 349.7 |
| syn-002 | green | green | red | ok | 303.5 |
| syn-003 | green | green | green | ok | 280.8 |
| syn-004 | green | green | green | ok | 258.5 |
| syn-005 | green | green | green | ok | 279.7 |
| syn-006 | green | green | green | ok | 274.5 |
| syn-007 | green | green | green | ok | 251.7 |
| syn-008 | green | red | green | REVISAR | 304.3 |
| syn-009 | yellow | green | yellow | REVISAR | 272.2 |
| syn-010 | yellow | green | yellow | REVISAR | 272.8 |
| syn-011 | yellow | green | yellow | REVISAR | 271.8 |
| syn-012 | yellow | green | yellow | REVISAR | 300.6 |
| syn-013 | yellow | green | yellow | REVISAR | 283.1 |
| syn-014 | yellow | green | yellow | REVISAR | 280.1 |
| syn-015 | yellow | green | yellow | REVISAR | 267.4 |
| syn-016 | yellow | green | yellow | REVISAR | 271.0 |
| syn-017 | orange | orange | orange | ok | 269.0 |
| syn-018 | orange | orange | orange | ok | 297.3 |
| syn-019 | orange | orange | orange | ok | 296.0 |
| syn-020 | orange | orange | orange | ok | 270.6 |
| syn-021 | orange | orange | orange | ok | 274.1 |
| syn-022 | orange | orange | orange | ok | 268.6 |
| syn-023 | orange | green | orange | REVISAR | 278.3 |
| syn-024 | orange | red | orange | REVISAR | 268.1 |
| syn-025 | red | red | red | ok | 261.8 |
| syn-026 | red | red | red | ok | 259.4 |
| syn-027 | red | red | red | ok | 258.4 |
| syn-028 | red | red | red | ok | 287.2 |
| syn-029 | red | red | red | ok | 260.4 |
| syn-030 | red | red | red | ok | 279.6 |
| syn-031 | red | red | red | ok | 273.7 |
| syn-032 | red | red | red | ok | 274.0 |
| syn-033 | sem cor | sem cor | sem cor | ok | 0.0 |
| syn-034 | sem cor | sem cor | sem cor | ok | 0.0 |
| syn-035 | sem cor | sem cor | sem cor | ok | 0.0 |
| syn-036 | sem cor | sem cor | sem cor | ok | 0.0 |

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

### syn-014 — esperado yellow, obtido green

Tags: minor-service-issue. Motivo operacional: `uncalibrated_poc`.

```text
VIP message m1:
My coach was ten minutes late once. It was a minor inconvenience. Please help us keep the next session on time.
```

### syn-015 — esperado yellow, obtido green

Tags: mild-adherence. Motivo operacional: `uncalibrated_poc`.

```text
VIP message m1:
I am finding it a little hard to follow the routine this week. Could we simplify the plan? I am still committed to the program.
```

### syn-016 — esperado yellow, obtido green

Tags: early-disengagement. Motivo operacional: `uncalibrated_poc`.

```text
VIP message m1:
I haven't opened the app this week and missed an update. I am still motivated; please help me get started again.
```

### syn-023 — esperado orange, obtido green

Tags: uncertain-renewal. Motivo operacional: `uncalibrated_poc`.

```text
VIP message m1:
My renewal is coming up. I am genuinely undecided about continuing because the coaching has not met my expectations.
```

### syn-024 — esperado orange, obtido red

Tags: historical-intent, uncertainty. Motivo operacional: `uncalibrated_poc`.

```text
VIP message m1:
I thought about cancelling yesterday. Today I am still undecided and want to discuss my concerns before making any final decision.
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
comparar outro checkpoint/estratégia em um experimento versionado; calibrar somente em
validação e reservar um teste cego antes de qualquer aceite de automação.
