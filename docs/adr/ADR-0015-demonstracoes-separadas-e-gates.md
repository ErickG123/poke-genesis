# ADR-0015 — Registro separado de demonstrações e gates do curriculum

- **Status/data:** Aceito / 2026-12-12
- **Contexto:** PG-16 precisa usar ações humanas sem confundi-las com decisões do agente, intervenção ou dados do oráculo. PG-03 registra sessões, mas não atesta quem originou uma entrada manual. Não há demonstração real nem tarefa/reward FireRed validada.

## Opções

1. Tratar qualquer sessão `manual` como demonstração humana e exportar eventos diretamente para treino.
2. Exigir declaração/revisão explícita da origem, importar apenas sessões locais PG-03 e guardar cards no namespace privado; separar intervenção/oráculo/agente e bloquear treinamento quando faltarem evidências.
3. Criar captura global de teclado ou monitorar input do sistema operacional.

## Decisão

Adotar a opção 2. O registro de demonstrações é privado, append-only e baseado em referências a sessões PG-03. A sessão `manual` é necessária, mas não suficiente para alegar autoria humana: card exige `source_role` declarado e estado de revisão. Frames permanecem fora dos cards; hashes e referências de eventos são preservados. O preflight de treino aceita apenas demonstração humana revisada, sem intervenção/oráculo, dados reais e tarefa aprovada. Splits agrupam por sessão e tarefa. Curriculum só pode promover por evidência de avaliação independente e orçamento explícito. Cards de skill distinguem `scripted`, `learned` e `human`.

## Consequências

- Nenhuma captura de teclado global ou coleta fora do jogo.
- Eventos de agente/oráculo/intervenção não entram silenciosamente em BC; avaliação privilegiada continua fora do canal do agente.
- Importar a trilha não comprova a identidade do operador, a qualidade da política nem o conteúdo dos frames referenciados.
- Não existe treino BC/RL executável nesta fase; ausência de demos/tarefa mantém o preflight BLOCKED.

## Rollback

Manter os eventos de sessão originais intactos. Descontinuar apenas a versão do schema/CLI; cards já escritos permanecem privados e auditáveis, sem reescrita ou exclusão automática.

## Fontes verificadas

Nenhuma API externa nova é utilizada. Contratos internos verificados no código PG-03 `python/pokegenesis/sessions.py` e PG-15 `python/pokegenesis/model_registry.py` da base `1f3f2da`; fixtures e testes locais determinarão o comportamento implementado.
