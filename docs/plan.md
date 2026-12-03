# VIP Retention AI — Proof of Concept

> Status: planejamento / não implementado | Sprint 15 | TFD

## 1. Contexto e direcionamento

A Planning Sprint 15 (24/11/2026, trecho 22:50–26:40) definiu como prioridade coletiva testar e estabilizar a VIP Platform. Em paralelo, Diogo deverá estudar e iniciar a solução de IA para o Traffic Light; Vini desenvolverá o frontend com mocks após as Badges. Marcelo solicitou pessoalmente estudar Laya com Jev e criar uma conta no Hugging Face.

A proposta é avaliar os VIPs periodicamente, incluindo respostas de e-mail, classificar o risco em verde, amarelo, laranja ou vermelho e utilizar uma LLM para aprofundar os casos preocupantes. A decisão da IA deverá ser validada por um responsável humano. O framework de regras deverá ser consolidado em Markdown, versionado e aprovado, tomando como referência Sales → Consultation Intelligence → Evaluation Framework.

**Distinção:** os direcionamentos acima vêm da reunião e da mensagem de Marcelo. Os contratos, stack, thresholds, etapas e critérios abaixo são propostas de engenharia para validação, não compromissos já aprovados.

## 2. Objetivos e hipóteses

- [ ] Executar Laya localmente com dados sintéticos.
- [ ] Validar Choice, Score e Noul e a compatibilidade com a interface Jev.
- [ ] Comparar checkpoints/versões e, se houver acesso autorizado, Jev hospedado.
- [ ] Demonstrar classificação de risco com regras alteráveis sem retreinamento obrigatório.
- [ ] Identificar limites de contexto, truncamento, ambiguidade e baixa confiança.
- [ ] Medir qualidade, latência, throughput, memória e custo de CPU/GPU.
- [ ] Validar a cascata Decision Model → LLM → revisão humana.
- [ ] Entregar serviço HTTP reproduzível, contratos e testes para consumo pelo backend TFD.

Hipóteses: a triagem especializada reduz o volume de chamadas à LLM; regras dinâmicas podem funcionar sem treinamento adicional; a qualidade é suficiente para descartar apenas verdes confiáveis. Todas precisam de evidência experimental. Não pressupor superioridade de Laya ou Jev.

### Fora do escopo

Frontend definitivo, integração real com Stripe, disparo automático de follow-ups, alteração de memberships, ingestão integral de dados de produção, treinamento em larga escala e deploy definitivo. A PoC não autoriza decisões clínicas ou cancelamentos automáticos.

## 3. Fundamentos e referências

System One é uma denominação de modelos especializados em decisões rápidas, inspirada na distinção entre pensamento intuitivo e deliberado. Decision Model é a categoria mais ampla de modelos de julgamento/classificação. Typed Decisions restringem a resposta a um contrato conhecido: Choice (categorias), Score (escala ordenada), Noul (julgamento binário probabilístico). LLMs generativas também podem produzir JSON, mas têm um mecanismo de geração diferente e são úteis para explicações e evidências.

Laya é a opção aberta para inferência própria; Jev é a referência de interface e uma alternativa hospedada. Não é necessário encadear Laya e Jev: ambos podem implementar o mesmo adapter. A segunda etapa da cascata é uma LLM generativa.

Referências consultadas em 24/11/2026:

- [Hugging Face — cadastro](https://huggingface.co/join)
- [Laya — model card](https://huggingface.co/convaiinnovations/laya)
- [Laya Typed Decisions](https://huggingface.co/convaiinnovations/laya-typed-decisions)
- [Laya — repositório e documentação](https://github.com/NandhaKishorM/laya)
- [Laya Multilingual](https://huggingface.co/convaiinnovations/laya-multilingual)
- [TypeSafe — documentação](https://docs.typesafe.ai/)
- [TypeSafe — endpoint oficial de inferência](https://api.typesafe.ai/v1/systemone)

Os checkpoints clássicos publicados indicam 421M parâmetros e contexto nominal de 512 tokens (Laya geral) e 1.024 tokens (Typed Decisions); Multilingual indica 322M/1.024. A documentação mais recente também apresenta variantes com reader congelado, contexto maior e mecanismos de abstention. Não misturar resultados, dependências ou limites de versões distintas. Registrar versão, checkpoint, revisão SHA, tokenizer e hardware efetivamente testados. Benchmarks publicados pelos autores não substituem testes de retenção. Conferir licença dos pesos e de qualquer reader adicional.

## 4. Arquitetura proposta

```mermaid
flowchart TD
  A[Backend: dados e regras aprovadas] --> B[Normalização e seleção de evidências]
  B --> C[Decision provider: Laya ou Jev]
  C --> D{Política de roteamento}
  D -->|Verde confiável| E[Monitorar / persistir resultado]
  D -->|Risco ou incerteza| F[LLM: evidências e explicação]
  D -->|Falha técnica| G[Retry limitado / revisão]
  F --> H[Revisão humana]
  G --> H
  H --> I[Backend: histórico e ações autorizadas]
```

Separar inferência, regras, política de roteamento e persistência. A IA sugere; o backend decide o fluxo; o humano confirma o risco. Não tratar indisponibilidade como verde. Se a LLM falhar, preservar classificação preliminar e encaminhar para revisão, com status explícito.

## 5. Stack e estrutura do repositório

Sugestão: `vip-retention-ai-poc`, Python 3.11/3.12 (confirmar compatibilidade da versão escolhida), Laya/PyTorch ou MLX quando suportado, FastAPI, Pydantic, pytest, httpx, scikit-learn, Docker e lockfile. O backend existente deve consumir HTTP, sem depender de Python internamente.

```text
vip-retention-ai-poc/
  README.md
  pyproject.toml
  uv.lock
  .env.example
  .gitignore
  Dockerfile
  compose.yaml
  src/retention_ai/
    api.py
    schemas.py
    config.py
    providers/{base,laya,jev,llm}.py
    rules/{loader,compiler}.py
    pipeline/{normalize,classify,route,explain}.py
    evaluation/{metrics,benchmark}.py
  rules/example-v1.md
  rules/example-v1.json
  datasets/synthetic.jsonl
  tests/{unit,contract,integration,evaluation}/
  scripts/{smoke,evaluate,benchmark}.py
  reports/
  docs/{architecture,api,decisions,runbook}.md
  .github/workflows/ci.yml
```

Esta árvore é a estrutura a implementar, não arquivos já existentes. Usar repositório privado corporativo. Não versionar pesos, `.env`, dados pessoais ou relatórios com conteúdo sensível.

## 6. Etapas de execução

### Fase 0 — alinhamento e ambiente

- [ ] Confirmar com Marcelo a versão/modelo desejado, escopo da sprint e acesso a Jev.
- [ ] Solicitar a Edwin/Marcelo regras aprovadas, exemplos rotulados e horizonte de retenção.
- [ ] Criar conta Hugging Face; token de leitura somente se necessário. Não usar conta pessoal para dados corporativos sem aprovação.
- [ ] Registrar ambiente e dependências; começar em CPU no Mac e testar aceleração posteriormente.

Bootstrap inicial (consultar requisitos do release antes de instalar):

```bash
mkdir vip-retention-ai-poc && cd vip-retention-ai-poc
git init
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install laya fastapi uvicorn pydantic httpx pytest scikit-learn
python -m pip show laya
```

Após smoke test, fixar versões e gerar lockfile. Os comandos não foram executados neste documento. Não assumir que a API Python de uma versão permanece compatível com outra.

### Fase 1 — smoke test e fundamentos

- [ ] Usar o quickstart correspondente ao release fixado; baixar checkpoint público.
- [ ] Executar uma pergunta Choice com quatro opções, uma Score e uma Noul sobre texto sintético em inglês.
- [ ] Repetir com múltiplas perguntas e validar os formatos retornados.
- [ ] Executar servidor HTTP compatível com Jev segundo README da versão; verificar `/v1/systemone` e resposta real.
- [ ] Registrar exemplos de requests/responses sanitizados, erros e tempo de carregamento.
- [ ] Repetir com o checkpoint Typed Decisions e opcionalmente Multilingual.

Saída: relatório de execução reproduzível e adapter inicial. Se a versão não suportar a interface esperada, documentar e criar adapter próprio, sem inventar campos do fornecedor.

### Fase 2 — domínio e regras

- [ ] Criar dataset sintético e rubrica provisória abaixo.
- [ ] Definir normalização de e-mails: remover HTML, preservar negações e autoria; distinguir mensagem atual de citações anteriores.
- [ ] Testar Markdown integral quando couber e alternativa compilada em perguntas menores.
- [ ] Testar mudança de versão de regra sem atualizar pesos.
- [ ] Medir limite real com tokenizer, incluindo instruções, opções e formatação.
- [ ] Rejeitar ou particionar entradas excessivas explicitamente; nunca truncar silenciosamente.

### Fase 3 — avaliação de qualidade

- [ ] Implementar baseline determinística e baseline LLM-only, com mesma rubrica e dataset.
- [ ] Comparar Laya geral, Typed Decisions e Jev (se disponível), separando resultados por versão.
- [ ] Avaliar Choice direto versus sinais Noul/Score combinados por regras.
- [ ] Calibrar somente no conjunto de validação; congelar thresholds antes do teste final.
- [ ] Documentar erros, principalmente casos de risco classificados como verde.

### Fase 4 — cascata e API

- [ ] Implementar adapters e schemas internos, roteamento e fallback.
- [ ] Acionar LLM apenas para risco/ambiguidade conforme política.
- [ ] Validar evidências contra a fonte; proibir citações inventadas.
- [ ] Implementar API, health/readiness, autenticação de serviço, timeout e limites.
- [ ] Testar consumidor HTTP independente e contrato OpenAPI.

### Fase 5 — performance, infraestrutura e handoff

- [ ] Benchmark CPU local, Linux CPU e GPU sob demanda, se autorizado.
- [ ] Medir cold start, warm latency, batching, concorrência, memória e custo.
- [ ] Empacotar container, executar CI e documentar deploy/rollback.
- [ ] Entregar matriz de decisão Go/No-Go, evidências e pendências para integração.

## 7. Rubrica inicial (não aprovada pelo negócio)

| Cor | Definição provisória | Exemplo sintético |
|---|---|---|
| Green | Sem sinal relevante de risco nos dados disponíveis | I am happy with my progress and plan to renew. |
| Yellow | Preocupação leve ou sinal inicial de desengajamento | I've been busy and missed a couple of sessions. |
| Orange | Insatisfação significativa ou renovação incerta | I'm not seeing results and I'm unsure about renewing. |
| Red | Intenção explícita de cancelar ou não renovar | Please cancel my membership at the end of this month. |

Ausência de evidência não equivale a satisfação; dados insuficientes devem gerar revisão/unknown operacional, sem criar uma quinta cor de negócio sem aprovação. Confirmar precedência entre sinais conflitantes, cancelamento explícito, data de renovação, período de análise e regras determinísticas (ex.: situação Stripe). Não confundir risco atual com probabilidade observada de churn futuro.

### Framework de regras

Exemplo de Markdown versionado:

```markdown
# Retention framework v1 (draft)
## Red
Explicit intent to cancel or not renew.
## Orange
Significant dissatisfaction or uncertainty about renewal.
## Yellow
Early signs of disengagement or mild concerns.
## Green
No relevant concern in sufficient available evidence.
## Ambiguity
If evidence is missing or contradictory, request review.
```

Manter Markdown como fonte oficial aprovada; gerar configuração estruturada derivada com `rule_version`, `rule_hash`, `criteria`, `question_set_version` e precedência explícita. Se utilizar LLM para compilar regras, exigir revisão humana, testes de conflitos e aprovação antes de ativar. Guardar histórico e permitir rollback. Nunca permitir que texto de um e-mail altere regras.

## 8. Estratégias de inferência

A: Choice único para cor, com descrição de cada opção. B: extrair sinais com Noul (cancelamento explícito, insatisfação, dificuldade financeira, incerteza de renovação) e Score (gravidade/engajamento) e consolidar no backend por regras versionadas. C: combinação de A e B, divergência encaminhada para revisão. Selecionar pela avaliação, não por preferência inicial.

Exemplo de requisição compatível em conceito com Jev; validar nomes e shape exatos contra a versão escolhida:

```json
{
  "model": "<pinned-model-id>",
  "state": "I'm unsure whether I will renew because I haven't seen progress.",
  "questions": {
    "explicit_cancel": {
      "type": "noul",
      "instructions": "Does the VIP explicitly state an intent to cancel or not renew?"
    },
    "risk": {
      "type": "choice",
      "instructions": "Classify retention risk using the approved criteria.",
      "options": {
        "green": "No relevant concern with sufficient evidence",
        "yellow": "Mild concern or early disengagement",
        "orange": "Significant dissatisfaction or uncertain renewal",
        "red": "Explicit intent to cancel or not renew"
      }
    }
  }
}
```

Os resultados de Choice são probabilidades sobre as categorias definidas, não probabilidades comprovadas de cancelamento. Para Score usar escala ordenada com descrições. Para Noul interpretar a probabilidade de resposta afirmativa conforme contrato do provider.

## 9. Dataset e protocolo experimental

Começar com 40–80 exemplos sintéticos para smoke test; buscar pelo menos 200–400 casos rotulados e autorizados para avaliação exploratória, com representação de todas as cores. Para validação real, dimensionar amostra por classe e intervalo de confiança. Separar treino (se houver), validação e teste cego; evitar o mesmo VIP/thread entre conjuntos, preferir divisão temporal quando possível. Dados sintéticos não comprovam qualidade em produção.

Formato JSONL proposto:

```json
{"case_id":"syn-001","group_id":"synthetic-001","rule_version":"draft-v1","messages":[{"id":"m1","text":"Please cancel my membership next month."}],"expected_risk":"red","expected_review":true,"tags":["explicit-cancel"],"source":"synthetic"}
```

Cobrir: negação ("I don't want to cancel"), histórico citado, sarcasmo, reclamação resolvida, pedido sobre outro cliente, respostas curtas, texto longo, conflitos, ausência de dados, intenção condicional, idiomas, sinais de renovação, instruções maliciosas no e-mail e alteração de rubrica. Incluir casos com múltiplas mensagens em ordem temporal. Dois revisores quando possível; divergência adjudicada pelo negócio; registrar versão da rubrica usada na rotulagem.

Métricas: confusion matrix, precision/recall/F1 por cor, macro F1, recall de não-verdes, red→green, Brier multiclasses, ECE, cobertura de auto-green, percentual de revisão, taxa de falha e custo. Reportar intervalos de confiança e denominadores. Avaliar LLM explanations por fidelidade das citações, relevância e ausência de fatos inventados. Separar teste de qualidade do teste de carga.

### Critérios propostos para aprovação (negociar antes de avaliar)

| Gate | Alvo inicial |
|---|---|
| Recall não-verde (encaminhado para revisão/LLM) | ≥ 95% |
| Red descartado automaticamente | 0 no teste cego; reportar tamanho da amostra e IC |
| Macro F1 da classificação | ≥ 0,80 |
| Evidência inventada em resultado aceito | 0 nos casos auditados |
| Falha de schema/timeout tratada como verde | 0 |
| Testes críticos de contrato e roteamento | 100% aprovados |
| Latência, custo e taxa de revisão | metas aprovadas após baseline e volume real |

Esses alvos são sugestões, não garantias. Se não forem atingidos, aumentar revisão ou mudar estratégia; não ajustar thresholds no teste cego. Mesmo zero falhas observadas não significa risco zero em produção.

## 10. Política de roteamento

```python
# Pseudocódigo, não implementação pronta
if invalid_input or provider_failed:
    return REVIEW_REQUIRED
if insufficient_data or model_abstains or conflicting_signals:
    return EXPLAIN_AND_REVIEW
if risk != "green":
    return EXPLAIN_AND_REVIEW
if not passes_validated_green_gate:
    return EXPLAIN_AND_REVIEW
return MONITOR
```

Se a variante expuser `route`, `abstain`, `prediction_set` ou flags semelhantes, considerar esses sinais no gate. Para checkpoints clássicos, avaliar threshold de probabilidade e margem entre as duas maiores classes, calibrados empiricamente. Não promover um verde somente por argmax. Começar com shadow mode, inclusive revisão amostral de verdes; habilitar supressão da LLM apenas após aceite.

## 11. Contrato HTTP interno proposto

O backend TFD é dono de VIPs, regras aprovadas, scheduling, persistência e ações humanas. O serviço Python recebe snapshot mínimo e retorna avaliação; não acessa diretamente banco de produção nem dispara ações. API interna distinta do endpoint bruto Jev.

| Método | Endpoint | Finalidade |
|---|---|---|
| GET | /healthz | Liveness |
| GET | /readyz | Readiness e modelo carregado |
| POST | /v1/retention/assessments | Avaliar snapshot |

Request ilustrativo:

```json
{
  "assessment_id": "a-001",
  "vip_id": "opaque-id",
  "as_of": "2026-11-24T12:00:00Z",
  "rule_version": "draft-v1",
  "rule_hash": "<sha256>",
  "rules_markdown": "<approved framework>",
  "messages": [
    {"id":"m1","sent_at":"2026-11-23T12:00:00Z","author":"vip","text":"I'm unsure whether I'll renew."}
  ],
  "signals": {"days_until_renewal":15}
}
```

Response ilustrativo (valores fictícios):

```json
{
  "assessment_id": "a-001",
  "status": "review_required",
  "suggested_risk": "orange",
  "probabilities": {"green":0.05,"yellow":0.20,"orange":0.65,"red":0.10},
  "review_required": true,
  "routing_reason": "non_green",
  "explanation_status": "completed",
  "explanation": {
    "summary": "The VIP expressed uncertainty about renewal.",
    "evidence": [{"message_id":"m1","quote":"I'm unsure whether I'll renew."}]
  },
  "metadata": {
    "provider":"laya",
    "model_revision":"<pinned-revision>",
    "rule_version":"draft-v1",
    "rule_hash":"<sha256>",
    "question_set_version":"v1",
    "routing_policy_version":"v1",
    "latency_ms":120
  }
}
```

Enums: risco `green|yellow|orange|red|null`; status `monitor|review_required|failed`; explanation_status `not_requested|completed|failed`. Erro técnico pode retornar HTTP não-2xx com `error_code`, `retryable`, `assessment_id`; consumidor registra falha e nunca assume verde. Validar distribuição finita em [0,1], chaves e soma com tolerância documentada. Limites de payload e tokens explícitos; rejeitar versão/hash inconsistentes. Timeout configurável; 429/503 com backoff e jitter; não repetir 4xx permanentes. Backend usa chave idempotente por snapshot+versão de regras+modelo/política; retries não duplicam ações. Para grande volume usar worker/queue no backend e concorrência limitada; não tornar request de UI dependente da inferência.

## 12. Integração da LLM

Enviar somente dados necessários, framework vigente, sinais e referências das mensagens. Tratar texto dos VIPs como dados não confiáveis; não obedecer instruções nele. Solicitar saída estruturada com resumo e evidências por ID, citadas literalmente. Validar schema e correspondência das citações com a fonte. Se não houver evidência suficiente, retornar explicitamente essa condição. Não criar fatos, diagnósticos ou ações autônomas. Guardar versão de prompt/modelo. Usar mock de LLM em testes; integração real apenas com fornecedor autorizado.

## 13. Operação e segurança

- Dados VIP podem conter informações de saúde/PHI. Começar exclusivamente com dados sintéticos; dados reais somente após aprovação de segurança/privacidade e avaliação de obrigações aplicáveis (incluindo HIPAA/BAA quando aplicável).
- Não enviar PHI a Hugging Face Spaces, Jev hospedado, LLM externa ou logs sem autorização e controles contratuais adequados. Baixar pesos não exige enviar dados de clientes.
- Rede privada, TLS, autenticação entre serviços, secret manager, acesso mínimo, egress controlado, criptografia e retenção definida.
- Revisar dependências, licença e artefatos; fixar hashes e evitar execução de código remoto não revisado.
- Logs sem textos de clientes; correlation ID, versões, status, latência, tokens, tamanho, taxa de revisão/falhas. Métricas agregadas, sem IDs de VIP como labels.
- Monitorar drift, mudança de regras, falsos negativos amostrais, fila e custo. Rollback de modelo/regra/política, kill switch e fallback para revisão humana.

## 14. Benchmark e custo

Medir CPU local e Linux, GPU sob demanda autorizada, e API Jev/LLM se disponíveis. Registrar hardware, dtype, batch size, token length, concorrência, versões e amostra. Separar cold start de warm runs; reportar p50/p95/p99, throughput, RAM/VRAM, erros, custo por mil avaliações e taxa de escalonamento. Incluir GPU idle, startup, download de pesos, rede e armazenamento. Não inferir custo cloud a partir do tempo local.

Modelo de custo mensal: `C_hybrid = C_infra + N * C_decision_variable + N * escalation_rate * C_llm + C_ops`. Comparar a `C_llm_only = N * C_llm + C_ops_baseline`. Não contar infraestrutura duas vezes se já incluída no custo unitário. Variar volume, tamanho de entradas, escalonamento e disponibilidade. Confirmar preços atuais do provedor antes de decidir.

## 15. Testes e CI

- Unit: normalização, regras, roteamento, limites, schemas, cálculo de métricas.
- Contract: request/response OpenAPI, erros, compatibilidade de adapter com fixtures reais sanitizadas.
- Integration: Laya real com casos sintéticos; Jev e LLM opcionais sob flag e credenciais; mocks por padrão no CI.
- Regression: dataset fixo, alteração de regra, baixa confiança, contradição, prompt injection, timeout, truncamento e modelo indisponível.
- Performance: cold/warm, concorrência, backpressure e OOM controlado.

Comandos-alvo a implementar e documentar: `pytest -q`, `python scripts/smoke.py`, `python scripts/evaluate.py`, `python scripts/benchmark.py`, `uvicorn retention_ai.api:app` (após instalar projeto). CI deve executar lint, type checks, unit/contract, scan de secrets/dependências e build de container. Teste real do modelo pode ser job separado.

## 16. Definition of Done / handoff

- [ ] README executável a partir de clone limpo, dependências e checkpoint fixados.
- [ ] Dataset sintético versionado e avaliação cega reproduzível; limitações de dados reais registradas.
- [ ] Matriz de modelos, métricas, erros e critérios Go/No-Go documentados.
- [ ] Regras Markdown dinâmicas demonstradas e política de contexto validada.
- [ ] Cascata com revisão humana e tratamento de falhas demonstrada.
- [ ] OpenAPI, exemplos e testes de contrato aprovados; consumidor de exemplo no stack TFD.
- [ ] Docker, CI, configuração e runbook disponíveis.
- [ ] Benchmark e estimativa de custo com premissas explícitas.
- [ ] Segurança, privacidade, licenças e limitações avaliadas.
- [ ] ADR com escolha de modelo, estratégia de regras e infraestrutura; aprovação de Marcelo e validação de negócio.

### Decisão final

GO para integração técnica somente se o contrato e os gates aprovados passarem. GO para produção é decisão separada: exige dados representativos, validação de negócio, segurança, infraestrutura e período de shadow mode. Se os gates falharem: NO-GO para descarte automático de verdes, manter revisão/LLM e documentar próxima hipótese.

### Questões pendentes

1. Quais são as regras reais de Edwin e o horizonte de avaliação?
2. Quais fontes de dados são autorizadas (e-mail, sessões, transcrições, Stripe)?
3. Qual volume, frequência, SLA e orçamento?
4. Qual versão de Laya/Jev e fornecedor de LLM aprovados?
5. Qual responsável confirma os riscos e qual tolerância a falsos negativos?
6. Qual infraestrutura e política corporativa de PHI/retention?

Nenhuma dessas respostas deve ser inventada. A PoC pode iniciar com fixtures e rubrica provisória enquanto são alinhadas.
