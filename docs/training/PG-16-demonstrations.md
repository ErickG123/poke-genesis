# PG-16 — Cards de demonstração e dados BC

## Estrutura do card

O schema demonstration-card.schema.json registra IDs de session/run/task, versão e contexto da tarefa, role de origem, operador/revisor, estado de revisão, modo, flag sintética, hashes dos arquivos PG-03, eventos de ação, hashes dos frames referenciados, evidências e blockers de treino.

Cards ficam em .local/demonstrations/cards/<role>/ e são criados sem sobrescrita. O caminho local da sessão não é serializado. A importação não copia frames/saves nem captura teclado global. manual é uma alegação de modo, não prova de identidade humana; operator_id e revisão precisam ser fornecidos pelo operador. Replay não pode virar demonstração humana.

## Separação de origem

human, agent e intervention ocupam pastas diferentes. A origem oracle é privilegiada e não entra em treino BC. Intervenção humana continua marcada e não é contada como demonstração humana sem intervenção. O importador só lê referências e ação/duração da sessão PG-03, nunca consulta atlas/oráculo.

## Limitação atual

PG-03 grava hashes de frames e eventos de ações, mas não vincula pixels RGB de cada pré-ação/pós-ação. Consequentemente training_eligible=false é obrigatório nesta versão e o card declara blockers; revisão humana ou uma sessão real não remove esse bloqueio. O próximo gate é ligar sessões a um dataset PG-09 de observações RGB correspondentes e realizar revisão de tarefa/proveniência antes de qualquer BC. Há uma implementação baseline em memória de nearest-neighbor RGB-grid, mas nenhum dado real foi ligado a ela nem qualquer modelo foi treinado/salvo.

Splits determinísticos ordenam grupos por hash do seed, mantêm o grupo inteiro em um único conjunto, miram proporção 80/10/10 e requerem pelo menos um grupo em cada split (mínimo três). READY é somente estado do particionamento; não significa dataset suficiente, equilibrado, treinável ou aprovado. A baseline atual prevê apenas o índice da ação; hold_frames fica rastreado no card, mas ainda não é aprendido pelo policy head.

Recheck 2026-12-13: a CLI `split` em um registry privado vazio retornou BLOCKED com zero grupos e sem listas de split. 9 testes focados e 343 workspace (1 skip) passaram. Não há demonstrações reais elegíveis nem treino BC; ver [relatório PG-16](../reports/PG-16-report.md).
