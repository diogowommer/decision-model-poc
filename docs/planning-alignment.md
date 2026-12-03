# Alinhamento com a Planning Sprint 15

Fonte: `Planning Sprint 15_otter_ai_transcript.txt`, fornecida pelo usuário. A transcrição
completa não foi copiada para o repositório. As referências abaixo são timestamps da reunião.

## Confirmado na planning

- **Quatro cores:** em 24:33, Marcelo diz que os casos que “caírem em vermelho laranja ou
  amarelo” devem passar pela LLM. No mesmo trecho, Green fica fora dessa análise profunda.
- **Triagem rápida seguida de LLM:** em 22:50–26:40, Marcelo descreve avaliação periódica
  dos VIPs, incluindo respostas de e-mail, com um modelo de decisão e depois uma LLM para
  explicar as evidências preocupantes. O modelo aberto citado como “Laia” na transcrição
  corresponde ao caminho Laya/Hugging Face já discutido com o usuário.
- **Revisão humana:** em 9:52, Marcelo pede validação das indicações antes de automatizar ações.
- **Regras em Markdown:** em 12:56–15:32, pede consolidar materiais em um framework Markdown,
  usando Consultation Intelligence → Evaluation Framework como referência.

## Proposta de engenharia, ainda não aprovada pelo negócio

A planning não estabelece definições exatas, thresholds, probabilidades de cancelamento
ou precedência completa para cada cor. A rubrica `draft-v2` propõe:

| Cor | Critério provisório |
|---|---|
| Green | Sem preocupação atual não resolvida; satisfação e continuidade estáveis. |
| Yellow | Frustração inicial, dificuldade leve ou desengajamento; ainda busca ajuda para continuar. |
| Orange | Insatisfação significativa, barreira financeira ou dúvida sobre renovação, sem saída iminente clara. |
| Red | Cancelamento explícito ou combinação de falhas repetidas de resolução e rejeição do valor do plano que indique saída iminente. |

Essa proposta incorpora a explicação do usuário de que o Traffic Light deve antecipar
cancelamentos a partir de insatisfação/frustração. Não transforma toda reclamação em Red,
nem exige que o VIP peça cancelamento para sinalizar alto risco. A disposição de continuar
não apaga uma preocupação atual; uma resolução posterior explícita pode superar o histórico.

## Correção aplicada na PoC

- Rubrica ativa: `rules/traffic-light-v2.md`; dataset ativo: `datasets/synthetic-v2.jsonl`.
- O Swagger gera exemplos de quatro cores com as mesmas perguntas e mensagens normalizadas
  usadas na avaliação CLI. Nenhuma descrição de cor é mantida separadamente no Swagger.
- Os critérios vêm das seções Green/Yellow/Orange/Red, e as instruções da seção Assessment.
- As 36 fixtures originais foram preservadas em v1. A versão v2 reutiliza esses casos e
  acrescenta oito exemplos: dois por cor, incluindo a regressão relatada e dois Red preventivos.
- A baseline keyword-v1 permanece fixa como comparação; não foi ajustada aos casos novos.
- A política continua sendo revisão humana para todos os resultados. A LLM da segunda etapa
  permanece no próximo marco; não foi implementada ou chamada nesta correção.

O alinhamento da implementação não comprova a qualidade do classificador. Os relatórios
mantêm os erros observados; os novos exemplos não constituem teste independente ou cego.
