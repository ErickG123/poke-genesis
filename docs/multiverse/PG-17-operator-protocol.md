# PG-17 — Protocolo operacional do multiverso

## Escopo e privacidade

`SnapshotStore` trata bytes opacos fornecidos por `EmulatorAdapter.snapshot()` como estado privado do emulador. O blob fica no EventStore local; o manifest versionado não contém bytes do snapshot. São tipos distintos: `emulator_snapshot`, save do jogo e checkpoint neural. Esta implementação só lê/escreve o primeiro. Snapshot, manifest privado, EventStore e branches ficam em `.local/` por padrão e não devem ser adicionados ao Git.

Cada manifest registra ROM (hash ausente somente em fixture synthetic), build, ambiente/configuração, frame/hash RGB8, run/origem, parent, modos, simulação, tamanho, blob e artifact. `load()` verifica o blob, manifest, evento append-only e artifact associado. O `SnapshotHandle` expõe ID opaco, digest, artifact ID e caminho privado ao chamador; não deve ser incluído em prompt do agente.

## Ciclo de branch

1. Criar `BranchManager(mode="LAB", ...)` com limites positivos finitos para branches ativos/totais, steps, frames totais/por branch e wall time.
2. `fork()` carrega snapshot LAB, cria diretório único de runtime, pede adapter novo à factory e restaura o estado. Em adapter real exige `branch_isolation` (`private_runtime`, `save_isolated`, hash ROM igual) e `runtime_dir` exclusivo. Falha fecha a instância criada, registra evento e preserva dados parciais para auditoria.
3. Fornecer callback obrigatório que zera tracking, histórico de observações e fila de ações. A biblioteca não consegue inspecionar esses componentes externos; responsabilidade e evidência de reset são do cliente.
4. `step()` registra máscara, frames, duração, hashes anterior/posterior e verifica drift externo e orçamento. Erro torna a branch FAILED e fecha o adapter.
5. `snapshot()` ancora novo estado. `restore()` só aceita snapshot compatível dentro da linhagem, compara índice/frame/hash e chama novamente o callback externo.
6. `commit()` captura snapshot final e fecha a branch; não muda sessão principal nem save. `discard()` fecha e marca a branch sem excluir artefatos. Fechar o manager interrompe branches ainda ativas; falhas de fechamento são registradas e deixam a run PARTIAL.
7. `branch_tree(persist=True)` materializa uma árvore privada. Branches de runs distintos podem aparecer no mesmo diretório de árvore; cada nó inclui o `run_id`. Falhas no fork são representadas como nós FAILED.

`JOURNEY` rejeita operações LAB de fork, step, restore, commit e discard; os testes garantem a rejeição de fork. Não use este manager como controlador de jornada contínua.

## Execução A/B pareada

`run_paired_ab()` exige duas condições com o mesmo número de frames. Para cada snapshot inicia os dois braços e um controle no-op, em ordem aleatória registrada por seed. Cada braço tem runtime novo. Resultados carregam hashes/frame final e ação por ação; divergência visual não é interpretada como sucesso de jogo ou causalidade. `emulator_rng_seed` e `rtc_controlled` são `null` porque não há API verificada para controlar esses fatores. Snapshots com hashes repetidos são dependentes e não aumentam a contagem de pares independentes.

## Gate real e limites desta entrega

Os testes usam `SyntheticEmulatorAdapter` e cada artefato indica `simulated=true`. Eles verificam contratos e isolamento de objetos Python, não isolamento do sistema operacional nem mecânicas FireRed. O adapter mGBA existente depende de GUI/bridge externa e não atesta cópias privadas distintas de ROM/save por branch. Não foi iniciado o experimento real de movimento bloqueado versus permitido. O gate REAL-01 permanece BLOCKED. Para retomá-lo, disponibilizar um worker que inicie um processo mGBA por branch usando cópia privada do runtime ROM e save isolado, forneça a atestação de runtime/process ID exigida, e preparar estado inicial e ações de movimento revisados sem tocar nos originais.
