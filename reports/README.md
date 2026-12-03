# Relatórios da PoC

`initial/` contém evidências da execução real local com fixtures exclusivamente
sintéticas: avaliação em Markdown, JSON completo, CSV e chamada HTTP. O JSON guarda
as respostas brutas, versões e hashes para auditoria. Esses arquivos podem ser versionados.

`alignment-v2/` registra a rubrica preventiva com quatro cores, 44 fixtures (40 com cor
esperada) e a comparação pareada somente nos casos cujo texto e rótulo não mudaram.
O exemplo Yellow relatado pelo usuário e dois Red sem cancelamento explícito estão nesse lote.
Swagger e avaliação usam a mesma fonte de regras e perguntas nessa versão.

`local/` é ignorado pelo Git e recebe novas execuções por padrão. Não colocar dados
reais de VIPs ou credenciais em relatórios versionados.
O relatório local anterior à migração foi preservado em `local/archive/`.

`typed-decisions/` contém a PoC 2 com o segundo checkpoint, preservando os resultados
do geral. A comparação exige igualdade dos hashes de rubrica, perguntas e dataset,
além da mesma normalização e política. As configurações de contexto nativas diferem.
Novas execuções desse perfil são gravadas em `local/typed-decisions/`.

O lote inicial é exploratório, não um teste cego. Tanto a baseline quanto as fixtures
foram criadas para este experimento. Os resultados não aprovam automação ou produção.
