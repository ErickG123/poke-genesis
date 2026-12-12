# SPEC-0002 — Spike e adaptador do emulador

- **Fase:** PG-02
- **Status:** PASS
- **Data:** 2026-12-12
- **Dependências:** PG-01 (PASS).
- **Escopo:** validar uma integração real de emulador GBA, fechar contrato de frames/input/estado e construir o adaptador com testes sintéticos e evidências reproduzíveis.

## Diagnóstico antes da implementação

PG-01 terminou PASS; a ROM privada presente na raiz tem 16 MiB, header candidato BPRE/version 0 e fingerprint não correspondente às assinaturas Rev 0/Rev 1 consultadas. Seu conteúdo não será alterado. O ambiente é Windows. mGBA 0.10.5 está registrado em `C:\Program Files\mGBA\mGBA.exe`, fora do PATH; `--version` responde `0.10.5 (26b7884bc25a5933960f3cdcd98bac1ae14d42e2)`. Os executáveis mGBA/RetroArch não estão no PATH; não foram encontrados bindings Python `mgba`, `pyboy` ou `libretro`, nem processo do emulador ativo. Instalação mGBA do usuário será usada sem alteração do sistema.

Documentação oficial atual do mGBA declara scripting Lua desde 0.10 e expõe `runFrame`, `currentFrame`, `setKeys`, `screenshot`, `saveStateBuffer` e `loadStateBuffer`; a documentação instrui iniciar scripting pelo menu Tools. Isso sustenta avanço/entrada/estado, mas ainda não comprova captura RGB por memória, acionamento headless ou canal de controle externo automatizável. A API contém leituras de memória; elas ficarão fora do contrato público do agente. Libretro documenta suporte a saves/states/input, mas RetroArch/core não estão instalados neste ambiente. Não se assumirá determinismo bit-a-bit nem disponibilidade de chamadas síncronas até medir no spike.

## Comparação de candidatos

| Candidato | Evidência local | Vantagens | Limites para este projeto | Situação |
|---|---|---|---|---|
| mGBA Lua (frontend instalado) | mGBA 0.10.5, API oficial | versão identificada; API explícita para quadro, teclas, estado e screenshot; sem instalar dependência | caminho documentado inicia script pelo menu; canal host↔Lua, captura sem screenshot de janela, estado/headless, FPS/latência e operações de ciclo de vida ainda precisam ser medidos | candidato do spike |
| mGBA core via Libretro/RetroArch | documentação oficial | callbacks de vídeo/input e states no contrato libretro | RetroArch e core ausentes; instalação/build adicional; requer frontend que exponha API externa | não selecionado neste ambiente |
| bindings Python de mGBA | nenhum módulo encontrado | integração Python direta potencial | nenhum binding instalado/documentado como suportado; versão/estabilidade/captura não comprovadas | descartado por evidência local |

## Plano

1. Consultar interface de inicialização do binário instalado e confirmar Lua, constantes de input, callback de frame, formato e caminho de screenshot/estado.
2. Construir spike isolado, sem alterações no executável, ROM, PATH global ou configuração do usuário; se o canal automatizável não for comprovado, marcar a integração real BLOCKED e deixar instruções precisas para retomar.
3. Implementar contrato `EmulatorAdapter` independente do backend: capabilities, open/reset/step(mask,n_frames)/get_frame/snapshot/restore/close/health e áudio opcional. Cada frame informa índice, RGB uint8 160×240×3 e status; input é bitmask GBA tipado, liberação é explícita e repetição é determinística no nível do contrato.
4. Manter adaptador fake apenas em testes, identificado como `simulated`; nunca reportar seus resultados como observação de jogo. Não expor leitura/escrita de memória ao agente.
5. Medir boot, input/tela, captura, pause-resume, save/restore, FPS/latência, encerramento e recuperação de erro/processo. Preservar logs/falhas e identificar ROM/configuração por hash local pseudonimizado, sem publicar caminhos pessoais ou a ROM.
6. Rodar testes pertinentes, preencher ADR, cobertura, SPEC, run card/eventos, relatório e matriz de status antes de concluir PG-02.

## Requisitos e aceite

| ID | Requisito | Critério |
|---|---|---|
| EMU-01 | Candidatos | Comparação Lua/libretro/bindings com versões/licenças/fontes e adequação Windows documentadas |
| EMU-02 | Backend real | Smoke com ROM local; versão/configuração e boot/frame observados registrados, ou BLOCKED com causa e retomada reproduzível |
| EMU-03 | Lockstep | Avanço por N frames, quadro observado e índices medidos; qualquer fallback e desvio explicitados, sem alegação de determinismo não medida |
| EMU-04 | Imagem | Captura vem do core/API/arquivo de screenshot, nunca screenshot da janela como fonte principal; normalização RGB uint8 160×240 verificada |
| EMU-05 | Input | NOOP, botões GBA, press/release sem tecla presa e hold/repeat verificados |
| EMU-06 | Estado | snapshot/restore real repetível e evidenciado, ou requisito marcado BLOCKED |
| EMU-07 | Resiliência | boot, pause-resume, close, erro/crash recovery e ausência de processo órfão exercitados/documentados |
| EMU-08 | Contrato/isolamento | API sem leitura de memória; capabilities explícitas; fake marcado `simulated`; ROM imutável e caminho privado |
| EMU-09 | Evidência | comparação/ADR, testes aplicáveis, hash de artefatos, run card, event log, relatório e status atualizados |

Critérios de evidência real são independentes dos testes unitários sintéticos. Um fake PASS não satisfaz EMU-02/03/06/07. PG-02 só será PASS se todos os critérios obrigatórios medidos passarem; limitações devem manter a fase IN_PROGRESS ou BLOCKED conforme o protocolo.

## Limites e proteção

Não instalar globalmente ou substituir mGBA, não editar ROM/save do usuário, não habilitar leitura de memória no contrato do agente e não inferir mecânicas/identidade da ROM a partir de seu nome. Capturas, saves e savestates ficam em `.local/` ignorado. Rollback remove apenas artefatos gerados da fase após inventário; preserva ROM, saves preexistentes e evidências.

## Fontes verificadas

- mGBA 0.10.5 local, caminho `C:\Program Files\mGBA\mGBA.exe`, hash/commit de versão reportado pelo próprio binário: `26b7884bc25a5933960f3cdcd98bac1ae14d42e2`; licença da distribuição local em `C:\Program Files\mGBA\LICENSE.txt`.
- Scripting API oficial mGBA (documentação gerada para 0.10.2; consultada em 2026-12-12): https://mgba.io/docs/scripting.html
- Repositório e licença mGBA (MPL-2.0; consultado em 2026-12-12): https://github.com/mgba-emu/mgba
- Documentação Libretro mGBA (MPL-2.0; states/input e settings; consultada em 2026-12-12): https://docs.libretro.com/library/mgba/

## Histórico

- 2026-12-12: fase iniciada; diagnóstico e comparação documentados antes do código. Falhas iniciais de timing, restore, callback e handshake foram preservadas nos logs privados e resolvidas/qualificadas nas revisões posteriores.
- 2026-12-12 15:30 UTC: smoke real protocolo v1 aprovado; captura RGB8, STEP interno 60, START 15, release 2 e restore com pixels iguais ao snapshot.
- 2026-12-12 15:42–15:45 UTC: lifecycle real aprovado (`attempt_id=pg02-1797090156455933800`): capture permaneceu pendente durante pausa, retornou após retomada, frontend encerrou com zero processos residuais, desconexão foi detectada e um processo novo reconectou.
- 2026-12-12: testes, documentação, hashes e relatório final conferidos; PG-02 PASS.

## Resultado do spike (2026-12-12)

O frontend iniciou a cópia privada `.local/pg02/firered-runtime.gba`; a GUI exibiu Pokémon FireRed BR e `emu:getGameCode()` retornou `AGB-BPRE`. A cópia e o original mediram 16.777.216 bytes e o mesmo SHA-256, sem escrita do código sobre o arquivo original. A captura via `emu:screenshot(path)` gerou PNG real 240×160 e o decoder entregou RGB8 (boot capture medido: 80,37 ms). START e liberação alteraram pixels observados. A janela do mGBA exibiu aproximadamente 59,8–62,3 fps durante as tentativas; leitura indicativa, não benchmark estável.

Em uma rodada completa, o trecho de 60 frames levou 1.072,23 ms e o índice externo avançou 66; START avançou 5 e neutralização avançou 5. O state file teve 53.683 bytes; restore não reproduziu os pixels da captura inicial e o índice restaurado não coincidiu. Esses resultados não aceitam EMU-03/05/06. `emu:runFrame()` dentro do callback bloqueou o host após snapshot e foi revertido. O protocolo-fonte atual responde com índice inicial/final e o adapter valida a diferença, mas essa revisão não foi reexecutada ao vivo. Ver [PG-02-report.md](../reports/PG-02-report.md) e artefatos privados em `.local/runs/run-pg02-mgba-smoke/`.

Uma execução posterior da revisão do bridge teve aceite dos critérios centrais do smoke: captura RGB8 240×160, STEP sem entrada de 60 frames com range interno de 60, START por 15 frames com mudança real de pixels, liberação por 2 frames e restore reproduzindo os pixels capturados no mesmo instante do snapshot. A última execução compartilhada pelo usuário também validou handshake versão 1 e registrou `accepted=true`, `simulated=false`, em `smoke-report.json`. O tempo de parede foi 1.067,49 ms para 60 frames e o índice externo avançou 67, portanto esse resultado comprova o número de frames aceito pelo callback Lua, mas não um benchmark de sincronização de parede.

Foi adicionado handshake de protocolo versão 1 e validado ao vivo na execução seguinte do usuário. Uma execução anterior em que o script Lua foi iniciado depois que o host terminou não conectou (`PokéGenesis bridge could not connect`): o listener já estava fechado após o smoke. Essa tentativa tardia não altera o resultado aprovado; relatório e log registram a conexão v1 bem-sucedida e a tentativa tardia separadamente.

No lifecycle smoke, o frame inicial foi 3342; a captura permaneceu pendente por 2 segundos com a GUI pausada e concluiu após retomar no frame 4802. O mGBA encerrou com contagem de processos igual a 0; o adapter reportou desconexão/detach. Um novo mGBA abriu a ROM runtime privada e reconectou no frame 1117 usando bridge v1. Relatório privado: `.local/runs/run-pg02-lifecycle/lifecycle-report.json`; eventos UTC em `events.jsonl` e `reconnect/events.jsonl`, tentativa `pg02-1797090156455933800`. O teste cobre encerramento limpo, erro de transporte e recuperação por reconexão; não simulou término forçado do processo.

| Requisito | Resultado final |
|---|---|
| EMU-01 candidatos, plataformas, fontes e licenças disponíveis | PASS; candidatos instalados/ausentes, versão local, licenças aplicáveis e limites estão comparados neste SPEC/ADR |
| EMU-02 boot/backend real | PASS; mGBA 0.10.5, cópia privada, game code e captura observados |
| EMU-03 stepping N | PASS; 60 frames aceitos pelo callback; wall time e contador externo registrados como distintos |
| EMU-04 captura RGB | PASS; screenshot do core normalizado RGB8 240×160 |
| EMU-05 input/release | PASS; START hold e release com ranges exatos e alteração real de pixels |
| EMU-06 snapshot/restore | PASS; pixels no mesmo instante do snapshot e restore idênticos |
| EMU-07 lifecycle | PASS; pausa/retomada, close/detach, zero processos residuais e reconexão exercitados |
| EMU-08 isolamento e ROM imutável | PASS; sem API de memória no contrato, fake `simulated`, hash original/cópia igual |
| EMU-09 documentação e rastreabilidade | PASS; testes, run cards, event logs, tentativas negativas, ADR, SPEC, cobertura e relatório atualizados |

O processo GUI permanece manualmente iniciado/supervisionado; esse limite está no ADR e não foi tratado como headless ou controle pelo adapter. Nenhum dado de jogo ou treinamento foi inferido. PG-02 PASS; próxima fase elegível PG-03.
