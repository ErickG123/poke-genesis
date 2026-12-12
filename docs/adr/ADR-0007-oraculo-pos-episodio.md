# ADR-0007 — Oráculo read-only, pós-episódio e ligado a hash exato

- **Status:** Aceita para implementação e validação em PG-08.
- **Data:** 2026-12-12.
- **Contexto:** PG-06 já separa o namespace `oracle_eval` e fornece `ClosedEpisode`. A ROM registrada continua unknown/unmatched, sem offset profile; a API Lua mGBA documenta operações read e write, logo o adaptador não pode reutilizar o caminho de gameplay nem expor o objeto Lua inteiro.

## Decisão

1. Só um perfil de fonte controlada com status verificado, ROM SHA-256, game code e revisão exatos pode ser resolvido. Não inferir revisão pelo título/header nem aplicar offsets de outra revisão.
2. O adaptador recebe um protocolo mínimo de leitura `(address, length) -> bytes`, valida endereços/width contra domínio e perfil e lê duas vezes; divergência descarta a captura inteira. Não há método de escrita no contrato.
3. Captura requer capability `ClosedEpisode` validada antes e depois da leitura. Armazenamento/consulta permanecem no namespace `oracle_eval`; agente, reward VISION_ONLY e UI de gameplay não recebem esses dados.
4. O catálogo versionado desta fase tem zero perfis de produção e nenhum campo de jogo suportado, pois não há combinação de revisão/endereço/validação cruzada comprovada. Testes usam perfis e bytes inteiramente sintéticos e não podem habilitar perfis de produção.
5. Não iniciar o backend mGBA de memória nem ler `.local/oracle`. Um backend real somente poderá ser adicionado quando houver perfil exato aprovado e canal de memória evaluator read-only comprovado para a ROM identificada.

## Consequências

Infraestrutura permite implementação futura com bloqueio fail-closed. A integração real fica BLOCKED e nenhuma métrica sobre o jogo é produzida. O processo de avaliação continua distinto do agente, mas ACL/worker na mesma conta Windows não é sandbox de sistema operacional (ADR-0005).

## Fontes

- API oficial mGBA scripting, documentação gerada para 0.10.2 e acessada em 2026-12-12: https://mgba.io/docs/scripting.html. Documenta `Core.read8/read16/read32/readRange` e operações `write*`; ela não documenta endereços de Pokémon FireRed. mGBA é MPL-2.0: https://github.com/mgba-emu/mgba/blob/master/LICENSE.
- Identidade não confirmada da ROM e assinaturas de referência: `docs/game/rom-identity.md`, originadas em PG-01. Não usadas para inferir perfil.
