# PG-03 — Operar gravação e replay local

Todos os comandos partem da raiz do repositório. A ROM, o frontend e os dados permanecem locais. O comando inicia apenas o listener da ponte: o usuário abre o mGBA e carrega o arquivo Lua mostrado no terminal em **Tools > Scripting**.

## Gravar uma sessão manual

```powershell
python scripts/pg03_sessions.py record
```

Quando aparecer `WAITING_FOR_SCRIPT`, carregue o caminho `.lua` indicado na janela do mGBA. Ao aparecer `RECORDING`, informe uma máscara GBA e quantidade de frames para cada ação, por exemplo:

```text
16 8
```

Máscaras usam os bits do contrato: A=1, B=2, SELECT=4, START=8, RIGHT=16, LEFT=32, UP=64, DOWN=128, R=256, L=512; combinações são somadas/OR. `0 1` avança um frame neutro. `focus` libera entrada e pausa a sessão; `resume` a retoma; `pause` pausa entre ações; `stop` neutraliza e fecha. Ctrl+C e EOF solicitam neutralização de emergência. A sessão e o savestate ficam em `.local/runs/<run-id>/session/`; não compartilhe esse diretório sem revisar os dados privados.

O `frame` é o contador do emulador. `wall_duration_ns` mede a chamada no relógio monotônico; `timestamp_utc` é horário de parede UTC. `ai_tick` é null neste controlador manual. O trace não é uma gravação de todos os frames; contém ação, índices e hash RGB do frame resultante.

## Replay

```powershell
python scripts/pg03_sessions.py replay .local/runs/<run-id>/session
```

O replay exige que o novo frontend carregue a mesma ROM runtime local e bridge indicada. Ele restaura o snapshot e agenda cada ação no `step_start_frame` registrado. O bridge usa `STEP_AT` no callback Lua para manter neutralização e início da ação alinhados ao contador de frames, sem round-trip Python entre os dois. Relatório e manifest da sessão aparecem sob `.local/runs/<run-id-do-replay>/replay/`. `PASS` significa igualdade dos hashes amostrados (frame inicial e após cada ação); igualdade visual não prova equivalência do estado interno. `DIVERGED` grava o primeiro frame diferente e hashes esperados/observados em `divergence-record.json`, sem mascarar a diferença.

## Parar e exportar

Enquanto o processo `record` estiver ativo, copie o `session_dir` da saída `RECORDING` e, em outro terminal:

```powershell
python scripts/pg03_sessions.py stop .local/runs/<run-id>/session
```

A requisição é processada entre comandos da sessão; o prompt bloqueado aguardando input pode exigir que o operador pressione Enter para o controlador observar o pedido.

Export redigido de metadados e ações:

```powershell
python scripts/pg03_sessions.py export .local/runs/<run-id>/session evidencias/sessao-export.json
```

A exportação não inclui ROM, local paths, snapshot ou pixels. O caminho de destino é explícito; evite adicionar exports privados ao Git.

## Limites no PG-03 atual

- O modo manual recebe comandos pelo terminal em bitmask e frames. Ainda não captura teclado global nem traduz automaticamente a entrada gráfica do frontend.
- Pause ocorre entre ações. O adapter não fornece interrupção cooperativa de um STEP em curso; o bridge neutraliza a tecla ao concluir STEP.
- Se mGBA estiver pausado enquanto o controlador aguarda um STEP, retome o frontend para o callback completar; o stop local só é processado entre comandos.
- Controle de perda de foco recebe o comando explícito `focus`; o mGBA frontend não fornece sinal automático ao manager.
- Os valores ROM SHA-256 e build do emulador ficam `unknown` no manifest enquanto o contrato não expuser proveniência para a sessão; o run card precisa vinculá-los por evidência privada.
- Resultados sintéticos de teste verificam só o contrato. O aceite PG-03 também exige gravação e replay real com `simulated=false`.
- Experimento real de 2026-12-12: após três tentativas divergentes que revelaram gap neutro omitido e latência entre comandos, o replay por `STEP_AT` igualou hash inicial e hashes das duas ações; artefatos de todas as tentativas permanecem privados. Ver relatório PG-03.
