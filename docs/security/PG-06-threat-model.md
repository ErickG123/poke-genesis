# Threat model — PG-06 isolamento científico

- **Versão:** 1.0.0; **data:** 2026-12-12; **escopo:** fluxos de dados do futuro agente e avaliador local.
- **Estado:** baseline de projeto; agentes/modelos e evaluator reais ainda não existem.
- **Fonte da verdade:** contratos de modos e matriz [PG-06](PG-06-field-matrix.md), nunca este documento como canal de agente.

PG-08 acrescenta o port read-only pós-episódio `OracleAdapter`, perfis fail-closed ligados ao SHA-256/revisão e evidência. Não existe perfil de produção aprovado. O catálogo de [campos privilegiados](../oracle/privileged-fields.md) segue inteiramente `unsupported`; nenhuma leitura de memória real ou dado privado oracle ocorreu nesta fase.

## Ativos e fronteiras

Ativos privilegiados: `reference_atlas`, `oracle_eval`, labels de variante, offsets, identidade/arquivo/hash da ROM, seed de teste, saves/savestates, score/resultado-alvo, logs de debug e prompts/cache/embeddings derivados desses dados. Ativos competitivos: pixels capturados, histórico de ações autorizadas, conhecimento produzido pelo próprio agente, modelo/configuração e trilha de proveniência.

Fronteiras pretendidas: (1) emulador/sessão → projector de observação; (2) broker → processo de agente por stdin/stdout de schema fechado; (3) diretórios/DBs por namespace → API com papel/operação; (4) fechamento do episódio → evaluator pós-episódio separado; (5) run card/event log → validador de contaminação/benchmark.

## Adversários e capacidades

- Agente/policy acidentalmente permissivo que lê campos extras em `info`, logs, ferramentas ou metadados.
- Erro de integração que passa reward privilegiado, nome de ROM/variante, seed, labels ou paths em campo aparentemente comum.
- Consulta transversal a DB de referência/oráculo, cache compartilhado, embeddings derivados ou joins.
- Processo de agente que recebe argumento/env/path/handle de avaliador, ou resposta de erro detalhada.
- Proveniência ausente, status/manifesto inconsistente ou retomada de run contaminado entrando em benchmark.
- Usuário local, administrador, código Python comprometido ou depurador com acesso à mesma conta, capaz de ler arquivos/processos fora da API prevista.

## Controles a implementar/testar

1. Payload de agente criado por construtor allowlist, schemas versionados separados para agente e evaluator; desconhecidos/privilegiados causam deny, nunca são copiados.
2. `VISION_ONLY` limita-se a pixels, histórico de ações e reward ausente/intrínseco visual; reward privilegiado/campos híbridos são recusados.
3. `VISION_ORACLE_REWARD` acrescenta somente reward privilegiado com channel/provenance explícito; nada mais de oráculo.
4. `HYBRID` aceita apenas campos configurados e tipos limitados; campos não allowlisted são recusados.
5. `ORACLE_ANALYSIS` é contrato/papel/processo evaluator separado e não é serializável como input de agente.
6. IDs opacos; sem caminhos/nome de arquivo, ROM/hash/código, variante/seeds, info/debug, logs não filtrados, tools, prompt, cache ou embeddings privilegiados no worker.
7. Armazenamento por namespace físico e router com papel/operação fixa; worker não fornece caminho de armazenamento; evaluator só executa em etapa pós-episódio.
8. Provenance ausente ou incompatível marca a execução inválida; status `INVALID_LEAKAGE` é terminal para benchmark.
9. Testes usam strings-canário sintéticas e verificam também argumentos, ambiente e mensagem stdout do subprocesso. Fixtures são identificadas `synthetic`.

## Limites declarados

- Separação de processo e ACL de aplicação não impedem leitura direta por processo do mesmo usuário; não chamamos isso de sandbox. Isolamento forte exigiria conta/ACL OS, job object/AppContainer ou VM e validação própria.
- Pixels são observação permitida em modos visuais e podem revelar estados/telas por inferência. Não há garantia de cegueira semântica contra percepção do próprio jogo.
- Código/weights pré-treinados podem conter conhecimento prévio; o modo não prova aprendizagem do zero.
- Sem modelo agente/evaluator nesta fase, testes validam contrato, projeção, permissões e processo-harness sintético; não atestam comportamento de um modelo futuro.
- Administrador, malware com a conta local e alteração do código/ACL são fora do escopo de atacante controlado. Export/oracle data permanecem locais e não serão enviados a serviços.

## Testes negativos obrigatórios

Canários sintéticos em `filename`, `metadata`, `info`, `debug`, `logs`, `reward`, `prompt`, `tool`, `cache`, `embedding`, namespace e resultado evaluator; cada vetor deve ser recusado ou ausente do payload/mensagem do agente. Testar papel agent contra leitura/escrita de `reference_atlas`/`oracle_eval`, papel evaluator antes da conclusão e run contaminado. Todas as evidências devem apontar para testes e execução locais da PG-06.
