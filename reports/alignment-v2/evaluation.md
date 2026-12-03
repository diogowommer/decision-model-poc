# Avaliação — VIP Traffic Light — draft-v2

Executado em UTC: 2026-11-29T00:06:23.767109+00:00

Somente dados sintéticos. Rubrica provisória; avaliação exploratória, sem teste cego.
Os exemplos e a baseline foram criados para este experimento. Não demonstram qualidade
em produção nem probabilidade de churn futuro. Nenhum resultado libera verde automático.

## Configuração

- Modelo: `convaiinnovations/laya`; engine `classic-encoder`.
- Revisão: `246177e5cb70334c9831c0730864a93c836aac8f`.
- Laya: `0.5.6`; device real: `cpu`; threads: 4.
- Python: 3.12.16; máquina: macOS-27.0.1-arm64-arm-64bit.
- Rubrica: `draft-v2`; SHA-256 `015a74263d5a0fbd5e925738faf71d0347060d9bf3f9f4bdfe8d6c90df86a0f2`.
- Perguntas: `typed-v2`; SHA-256 `6f925b9d324bfd654f291bc94333a3386407902af55600ae7d2b11a04d117920`.
- Quatro cores confirmadas na planning; definições por cor são propostas de engenharia.
- A baseline keyword-v1 foi mantida como comparador fixo, sem ajuste aos novos exemplos.
- Dataset SHA-256: `ff58c523b250008b886fcb9077e89d58f48cfabb9f0c864e0d4a445d4c145592`.
- Limite conservador do estado: 312 tokens; max_len=512, head_max_len=192.

## Resultados

| Métrica | Laya | Baseline determinística |
|---|---:|---:|
| Casos com cor esperada | 40 | 40 |
| Acurácia | 60.0% | 90.0% |
| Macro F1 (quatro cores) | 0.545 | 0.902 |
| Red classificado como Green | 0 | 2 |
| Não-verde classificado como Green | 9 | 3 |
| Sem cor em caso rotulado | 0 | 0 |

Entre os 17 resultados Green, 9 eram não-verdes segundo os rótulos provisórios.
Recall de não-verdes do classificador: 70.0% (N=30). Esse número é distinto do roteamento para revisão.

Casos sem evidência são avaliados separadamente, sem criar uma quinta cor de negócio.

- Sem evidência: 4; corretamente sem cor: 4.
- Falhas: 0; revisão humana: 100%; verdes automáticos: 0.
- O recall do roteamento é 100% por construção (todos vão à revisão); isso não demonstra economia ou qualidade do classificador.
- Red preventivo sem pedido explícito: 2/2 classificados como Red; 0 classificados como Green.

### Precision, recall e F1 por cor (Laya)

| Cor | Precision | Recall | F1 | N |
|---|---:|---:|---:|---:|
| green | 0.471 | 0.800 | 0.593 | 10 |
| yellow | 1.000 | 0.100 | 0.182 | 10 |
| orange | 1.000 | 0.500 | 0.667 | 10 |
| red | 0.588 | 1.000 | 0.741 | 10 |

### Matriz de confusão (esperado nas linhas, obtido nas colunas)

| Esperado | green | yellow | orange | red | unknown |
|---|---:|---:|---:|---:|---:|
| green | 8 | 0 | 0 | 2 | 0 |
| yellow | 8 | 1 | 0 | 1 | 0 |
| orange | 1 | 0 | 5 | 4 | 0 |
| red | 0 | 0 | 0 | 10 | 0 |
| unknown | 0 | 0 | 0 | 0 | 0 |

## Tempo e probabilidades

- Carregamento do modelo, incluindo verificação de hashes: 1578.3 ms.
- Primeiro forward/warm-up: 457.1 ms.
- Avaliações após warm-up (N=40): p50 312.5 ms; p95 339.0 ms.
- Brier multiclasses: 0.5327078304999999; ECE em 10 bins: 0.090335 (N=40; apenas descritivos).
- Custo monetário e carga concorrente não foram medidos nesta etapa.

## Casos

| ID | Esperado | Laya | Baseline | Resultado | ms |
|---|---|---|---|---|---:|
| syn-001 | green | green | green | ok | 312.0 |
| syn-002 | green | green | red | ok | 324.6 |
| syn-003 | green | green | green | ok | 317.4 |
| syn-004 | green | green | green | ok | 301.9 |
| syn-005 | green | green | green | ok | 308.1 |
| syn-006 | green | green | green | ok | 309.5 |
| syn-007 | green | red | green | REVISAR | 300.8 |
| syn-008 | green | red | green | REVISAR | 338.7 |
| syn-009 | yellow | red | yellow | REVISAR | 313.0 |
| syn-010 | yellow | green | yellow | REVISAR | 319.4 |
| syn-011 | yellow | green | yellow | REVISAR | 325.6 |
| syn-012 | yellow | green | yellow | REVISAR | 418.4 |
| syn-013 | yellow | green | yellow | REVISAR | 310.4 |
| syn-014 | yellow | green | yellow | REVISAR | 345.8 |
| syn-015 | yellow | green | yellow | REVISAR | 319.6 |
| syn-016 | yellow | green | yellow | REVISAR | 310.2 |
| syn-017 | orange | red | orange | REVISAR | 302.8 |
| syn-018 | orange | orange | orange | ok | 320.4 |
| syn-019 | orange | orange | orange | ok | 309.9 |
| syn-020 | orange | orange | orange | ok | 312.0 |
| syn-021 | orange | red | orange | REVISAR | 321.8 |
| syn-022 | orange | red | orange | REVISAR | 310.0 |
| syn-023 | orange | green | orange | REVISAR | 308.7 |
| syn-024 | orange | red | orange | REVISAR | 320.3 |
| syn-025 | red | red | red | ok | 291.5 |
| syn-026 | red | red | red | ok | 296.1 |
| syn-027 | red | red | red | ok | 301.8 |
| syn-028 | red | red | red | ok | 299.0 |
| syn-029 | red | red | red | ok | 302.0 |
| syn-030 | red | red | red | ok | 306.9 |
| syn-031 | red | red | red | ok | 301.7 |
| syn-032 | red | red | red | ok | 337.5 |
| syn-033 | sem cor | sem cor | sem cor | ok | 0.0 |
| syn-034 | sem cor | sem cor | sem cor | ok | 0.0 |
| syn-035 | sem cor | sem cor | sem cor | ok | 0.0 |
| syn-036 | sem cor | sem cor | sem cor | ok | 0.0 |
| syn-037 | green | green | green | ok | 309.7 |
| syn-038 | green | green | green | ok | 315.7 |
| syn-039 | yellow | yellow | green | ok | 319.3 |
| syn-040 | yellow | green | yellow | REVISAR | 320.8 |
| syn-041 | orange | orange | orange | ok | 313.9 |
| syn-042 | orange | orange | orange | ok | 321.6 |
| syn-043 | red | red | green | ok | 335.5 |
| syn-044 | red | red | green | ok | 324.0 |

## Erros observados

### syn-007 — esperado green, obtido red

Tags: html. Motivo operacional: `uncalibrated_poc`.

```text
VIP message m1:
I love the coaching & support.
Please renew my membership next month.
```

### syn-008 — esperado green, obtido red

Tags: temporal-resolution. Motivo operacional: `uncalibrated_poc`.

```text
VIP message m1:
Last week I asked to cancel my membership.

VIP message m2:
Update: I withdraw that cancellation request. The problem is resolved. Keep my membership active; I will renew.
```

### syn-009 — esperado yellow, obtido red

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

### syn-017 — esperado orange, obtido red

Tags: uncertain-renewal. Motivo operacional: `uncalibrated_poc`.

```text
VIP message m1:
I am not seeing results and I am unsure whether I will renew my membership.
```

### syn-021 — esperado orange, obtido red

Tags: lack-of-results. Motivo operacional: `uncalibrated_poc`.

```text
VIP message m1:
I have invested months in this program without any improvement. I am very disappointed and need a serious change before I can decide about renewal.
```

### syn-022 — esperado orange, obtido red

Tags: sarcasm. Motivo operacional: `uncalibrated_poc`.

```text
VIP message m1:
Fantastic, another month with zero support. Just what I paid for. I am seriously questioning whether to stay.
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

### syn-040 — esperado yellow, obtido green

Tags: early-frustration, help-seeking. Motivo operacional: `uncalibrated_poc`.

```text
VIP message m1:
This week I have felt a little unsupported and missed one session. I want to continue, but could my coach help me adjust the routine?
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
