# ADR-0002 — Spike de integração do emulador mGBA Lua

- **Status:** Decisão aceita para PG-02; frontend gráfico com controle manual.
- **Data:** 2026-12-12
- **Contexto:** PG-02 compara opções reais de integração no Windows e precisa fornecer frame, input, estado e health sem expor leitura de memória ao agente.

## Opções consideradas

1. mGBA GUI instalado, usando sua API Lua oficial e um bridge host Python ↔ Lua local.
2. mGBA core via Libretro/RetroArch.
3. Binding Python de emulador GBA.

## Decisão

Selecionar mGBA Lua 0.10.5 para o adapter desta fase porque já estava instalado e sua API fornece screenshot do core, input, frame index e state. O bridge conecta apenas a `127.0.0.1`, declara protocolo v1, expõe comandos limitados e não usa funções de memória. O adapter não inicia nem supervisiona o processo; GUI, carregamento e execução continuam manuais. Smoke e lifecycle reais passaram handshake v1, stepping interno, input/release, restore, pause/resume, detach, encerramento sem processo residual e reconexão. Essa decisão fecha PG-02; gerenciamento automático/headless não faz parte do aceite desta integração.

## Consequências

- Não houve instalação de software nem mudança em PATH ou configurações globais.
- Captura RGB8 real 240×160 e mudança visual após START foram observadas em FireRed BR (game code retornado pelo mGBA: `AGB-BPRE`).
- Tentativa anterior mediu 1.072,23 ms e contadores externos divergentes; falhas continuam arquivadas. Smoke posterior aprovou range interno `[9996,10056]` para 60 frames, START 15 frames e release 2 frames; o tempo de parede de 1.022,23 ms e delta externo 68 não são benchmark nem índice de lockstep externo.
- Restore inicialmente falhou com âncora desalinhada; smoke posterior capturou no mesmo instante de save/restore e verificou pixels idênticos.
- Uma tentativa de usar `emu:runFrame()` dentro do callback bloqueou a resposta e foi revertida. A revisão final passou range no callback e handshake v1 em smoke real; lifecycle foi validado separadamente.
- Artefatos de ROM/screenshot/state e logs permanecem em `.local/`, ignorados pelo Git.
- O mGBA instalado reportou versão 0.10.5, commit `26b7884bc25a5933960f3cdcd98bac1ae14d42e2`; licença local: MPL-2.0.

## Rollback

Reverter as mudanças do adapter/bridge em commit posterior preservando os logs e relatórios privados. Não apagar ROM, saves, estados ou execuções privadas.

## Fontes verificadas

- Scripting API oficial: https://mgba.io/docs/scripting.html (documentação gerada para mGBA 0.10.2; consultada em 2026-12-12; APIs Core/CallbackManager incluem `runFrame`, `currentFrame`, `screenshot`, `setKeys`, states e callbacks).
- Código/licença mGBA: https://github.com/mgba-emu/mgba (MPL-2.0; consultado em 2026-12-12; binário local 0.10.5/commit acima).
- Documentação Libretro mGBA: https://docs.libretro.com/library/mgba/ (consultada em 2026-12-12; frontend/core não instalados neste ambiente).
