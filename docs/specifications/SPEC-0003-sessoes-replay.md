# SPEC-0003 — Sessões, controle e replay

- **Fase:** PG-03
- **Status:** PASS
- **Data:** 2026-12-12
- **Dependências:** PG-02 (PASS; commit `772b2251e97a571988db81f0432ed0061d8eca61`).
- **Escopo:** orquestração de sessão sobre `EmulatorAdapter`, gravação local de ações/eventos em JSONL, manifestos e snapshots privados, replay por sequência de inputs e detecção da primeira divergência por hash RGB.

## Diagnóstico anterior à implementação

Python 3.12.3 está disponível. A implementação do emulador é Python puro e não introduz dependências externas: `EmulatorAdapter` oferece `step(mask, n_frames)`, `get_frame`, `snapshot`, `restore`, `health` e `close`; os frames são RGB8 240×160. `MGBALuaAdapter` conecta-se ao mGBA GUI 0.10.5 pelo bridge Lua/TCP loopback, valida o cabeçalho BPRE e fornece snapshot/restore. O frontend é de propriedade do usuário e inicia manualmente; o protocolo expõe liberação de input por `emu:setKeys(0)` após cada STEP. O adaptador sintético é determinístico para contrato, mas declara `simulated=true` e não demonstra comportamento do jogo.

Não existe `SessionManager`, CLI de sessão, armazenamento de sessões nem formato de replay anterior. Testes usam `unittest` e o comando local `pwsh -NoProfile -File scripts/pg.ps1 test`. O diretório `.local/` é privado/ignorado pelo Git, apropriado para ROM, snapshot, logs e capturas. Nenhuma dependência foi instalada.

### Limites conhecidos

- A interface atual do adaptador faz stepping síncrono e não oferece pause ou single-step independente do `step`; pause local será estado do gerenciador e encerrará a chamada entre ações. Pausa manual da janela pode bloquear uma chamada até a retomada/timeout do backend.
- `step` aceita um bitmask durante N frames e o bridge força neutralização ao concluir. Portanto cada evento registra os frames pedidos como pressionados e liberação de input ao retorno; não há observabilidade de transições físicas de teclado do frontend.
- O contrato `EmulatorAdapter` não publica hash da ROM, revisão/configuração do emulador ou versão do jogo. Esses campos serão explícitos `unknown`/provenance ausente no manifest, sem inferência nem acesso à memória.
- O formato de savestate é opaco e pode depender da versão do mGBA/estado externo RNG/RTC; replay usa snapshot inicial e compara hashes amostrais, sem prometer determinismo.
- Sessão real e replay real precisam do usuário iniciando/carregando o script no mGBA. Testes sintéticos não substituirão esse gate.

## Decisões e plano

1. Criar módulo Python `sessions.py` independente de UI, sem dependências adicionais. Um gerenciador possui uma única autoridade (`manual`, `agent` ou `replay`) por vez; transições de estado são validadas e cada comando tem `action_id` único.
2. Usar manifest JSON versionado e append-only `events.jsonl` em diretório privado fornecido explicitamente. Gravar `session_id`, timestamps UTC, `perf_counter_ns`, modo, estado, índice de frame antes/depois, máscara, hold/release observados/pedidos, hashes de pixels e snapshot inicial; não registrar pixels em JSONL.
3. Hashes SHA-256 do frame inicial/final e por ação permitem comparar trace e reportar a primeira divergência, índices de frame e causas candidatas (RNG, RTC, versão/configuração de emulador); a divergência não é mascarada. O intervalo de frames neutros entre a última observação e cada STEP é parte da linha do tempo gravada e deve ser reaplicado durante o replay.
4. Ao perder foco/interromper ou executar emergency stop, enviar máscara neutra através de STEP para o backend aberto, registrar resultado e estado. Garantia limita-se à capacidade do adapter; erros de release marcam sessão FAILED.
5. Implementar CLI `record` e `replay` nesta entrega vertical; completar `play`, `stop` e `export` apenas se houver interface/supervisão consistente com o backend manual. Export é metadados redigidos, sem ROM, snapshot ou pixels. Não iniciar processos de emulador nem interceptar teclado global.
6. Testar máquina de estados, autoridade única, comando duplicado, timeout/erro, interrupção/foco, release, recuperação de trace incompleto, replay compatível e divergência usando apenas fixtures sintéticas claramente identificadas. Testar o bridge com smoke real curto e replay real assistido pelo usuário antes de declarar PASS.

## Critérios de aceite

| ID | Requisito | Evidência exigida |
|---|---|---|
| SES-01 | Estados e autoridade única | Testes de transições, concorrência/duplo comando e rejeição de autoridade não autorizada |
| SES-02 | Traço rastreável | Manifest e JSONL com IDs, UTC, monotonic_ns, modo, ação, máscaras, frames, hashes e origem; parser valida sequência e recuperação parcial |
| SES-03 | Liberação segura | Neutralização em fim de ação, foco perdido, interrupção, erro e emergency stop; falha é reportada |
| SES-04 | Replay/divergência | Snapshot inicial + inputs reproduzem trace; primeira divergência é registrada com frame e hashes |
| SES-05 | CLI | `record`, `replay`, `stop`, `export` e modo manual `play` suportados/documentados sem entrada global implícita |
| SES-06 | Testes automatizados | Testes sintéticos identificados como simulated; suite relevante passa |
| SES-07 | Execução real | Sessão curta real gravada e reproduzida no mGBA, resultado e limitações comparados |
| SES-08 | Documentação/evidência | Manifest de sessão, replay report, registro de divergência, cobertura, status e relatório de fase |

PG-03 só será PASS quando SES-01–08 passarem. A decisão de aceite está registrada no [relatório da fase](../reports/PG-03-report.md); resultados reais e sintéticos permanecem diferenciados.

## Privacidade, rollback e limitações

Todos os artefatos de sessão, traces, frames e snapshots são escritos somente em `.local/` (ou outro diretório explicitamente local), ignorado pelo Git. O original da ROM permanece intocado. Export não inclui ROM, save, savestate, screenshot, endereço local nem eventos de conteúdo de jogo. Rollback remove apenas código/documentação adicionados em PG-03 após inventário; não remove experimento nem dado do usuário.

Não se promete sincronização entre frame emulado, ticks de IA, tempo de parede e UTC; os campos são separados. Não há UI manual, observabilidade de foco da janela ou pausa verdadeiramente cooperativa no adapter atual; o controlador precisa receber eventos explícitos de foco/interrupção. Hash de frame igual não prova estado interno igual.

## Histórico

- 2026-12-12: diagnóstico, limites e critérios registrados antes da primeira implementação. PG-03 IN_PROGRESS.
- 2026-12-12: camada de sessão/replay, CLI e agendamento absoluto Lua STEP_AT implementados; suite 41 passed/1 skipped. A gravação e o replay reais coincidiram nos hashes inicial e pós-ação (2/2); play/stop externo e exportação redigida também foram verificados. As divergências intermediárias que orientaram a correção estão preservadas em `.local/runs/`; PG-03 PASS, relatório da fase registra limitações e evidências.
