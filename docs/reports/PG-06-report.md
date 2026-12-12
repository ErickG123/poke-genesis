# Relatório PG-06 — Isolamento científico e modos de acesso

- **Status:** PASS para contratos e infraestrutura local de isolamento.
- **Data:** 2026-12-12 (America/Sao_Paulo)
- **SPEC:** [SPEC-0006](../specifications/SPEC-0006-isolamento.md)
- **ADR:** [ADR-0005](../adr/ADR-0005-isolamento-cientifico.md)
- **Ameaças:** [threat model](../security/PG-06-threat-model.md)
- **Matriz:** [campos por modo](../security/PG-06-field-matrix.md)
- **Commit-base:** PG-05 `968d3f5eb30cbbee0790a1996cee8174cfac7096`.

## Resultado observado

PG-06 implementa contratos fechados para `VISION_ONLY`, `VISION_ORACLE_REWARD`, `HYBRID` e `ORACLE_ANALYSIS`; registra `access_control` e provenance no manifesto/sessão; separa quatro namespaces em diretórios/DBs próprios; restringe papel/operação pelo router de aplicação; usa workers subprocessos com protocolo NDJSON limitado; e invalida runs contaminadas com auditoria redigida. A autorização pós-episódio exige manifesto `COMPLETED`, modo agent/replay, elegibilidade explicitamente verdadeira e hash do manifesto inalterado.

Os workers apenas validam/recebem mensagens de fixtures sintéticas e devolvem `INPUT_ACCEPTED`. Não existe agente, policy, OCR, inferência, serviço de reward, evaluator, scoring, benchmark de jogo ou treinamento nesta fase. Nenhum resultado desses itens é alegado. O conteúdo de `.local/oracle` não foi consultado; a ROM e demais artefatos privados não foram alterados.

## Evidências e validações

Ambiente observado: Windows, PowerShell, Python 3.12.3; `jsonschema` não está instalado. Os testes usam armazenamento temporário, pixels zerados e canários sintéticos identificados nos nomes/assertions. O ID de evidência reprodutível é `PG06-UNIT-20261212`; os diretórios temporários são limpos pelo harness e não correspondem a runs de jogo.

| Comando | Resultado | Exit code | Duração observada |
|---|---|---:|---:|
| `pwsh -NoProfile -File scripts/pg.ps1 test` | PASS: 84 testes, 1 skip conhecido por symlink indisponível no Windows | 0 | 6.14 s de parede; unittest reportou 4.307 s |
| `python -m py_compile python/pokegenesis/isolation.py python/pokegenesis/sessions.py scripts/pg06_agent_worker.py scripts/pg06_evaluator_worker.py tests/test_pg06_isolation.py tests/test_sessions.py` | PASS | 0 | 0.46 s junto da checagem JSON |
| Parsing PowerShell dos quatro schemas PG-06 com `ConvertFrom-Json` | PASS: sintaxe JSON confirmada | 0 | incluso acima |
| `ruff check python/pokegenesis/isolation.py python/pokegenesis/sessions.py scripts/pg06_agent_worker.py scripts/pg06_evaluator_worker.py tests/test_pg06_isolation.py tests/test_sessions.py` | PASS: todos os checks | 0 | 0.17 s |
| `git diff --check` | PASS; apenas avisos Git de normalização LF/CRLF em arquivos existentes/modificados | 0 | incluso na validação final |
| `python -m unittest discover -s tests -v` | FAIL de descoberta: `tests/test_pg.py` não encontra módulo `pg` fora do path | 1 | 5.74 s |

O comando genérico de descoberta acima não é o runner configurado no repositório; a falha foi preservada aqui. O runner oficial em PowerShell executou a suite completa e passou. A sintaxe JSON e os contratos Python foram exercitados, mas não foi executado um validador externo de JSON Schema draft 2020-12 porque `jsonschema` está ausente; nenhuma dependência global foi instalada.

## Vetores e cobertura

- Payload fechado de agente: somente RGB8, shape fixo, histórico autorizado, reward compatível e campos HYBRID escalariais allowlisted/versionados.
- Canários sintéticos em `info`, `prompt`, `logs`, `filename`, `cache`, `embedding`, ferramenta, score de evaluator, reward e provenance de namespace são recusados ou não projetados.
- Subprocesso: teste observou argv com `-I -S`, script fixo, env limitado a quatro chaves de runtime, cwd temporário fora do workspace e mensagem stdin igual ao payload projetado.
- Evaluator: contrato separado, IDs correlacionados e capability vinculada ao hash do manifesto; teste comprova negação antes de conclusão e revogação após contaminação.
- Namespaces: quatro caminhos de DB distintos; agent/researcher não leem `reference_atlas` nem `oracle_eval`; escrita privilegiada em namespaces acessíveis ao agente é recusada.
- Cobertura de conhecimento antes/depois: `reference 0/unknown`, `observed 0/unknown`, `agent_knowledge 0/unknown`, `oracle_eval 0/unknown`. Testes sintéticos de infraestrutura não alteram cobertura do jogo.

## Limitações e riscos

- Subprocesso, env mínimo e ACL Python não são sandbox de segurança do sistema operacional. Processo comprometido na mesma conta pode acessar filesystem/processos; acesso direto ao SQLite ignora o router.
- Pixels revelam legitimamente o que é visível na tela e não oferecem garantia de cegueira semântica contra percepção.
- O worker de protocolo não é agente nem evaluator funcional. Antes de benchmark, um worker/modelo real precisará ser conectado e reavaliado em ambiente isolado próprio.
- Sem validador Draft 2020-12, os schemas foram analisados por parsing JSON e as regras operacionais testadas pelos validadores Python e assertions estruturais existentes; validação formal completa do metaschema é uma pendência explícita.
- Nenhuma observação de mapa, mecânica, entidade, campanha ou resultado científico foi criada.

## Decisões, falhas e próximo gate

ADR-0005 foi validada com fronteira de aplicação/processo e limitação de sandbox declarada. Durante a revisão, um teste identificou que o gate de avaliador podia aceitar `valid_for_benchmark` ausente; foi corrigido para exigir `true` e coberto por teste fail-closed. O log de action agora também guarda `reward_method_id`.

PG-06 PASS. Próxima fase elegível: PG-07 (atlas de referência), condicionada à revisão das dependências e ao cuidado para manter o agente cego isolado do atlas. Este relatório não afirma que PG-07 foi iniciada.
