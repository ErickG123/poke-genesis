# Visão e limites da arquitetura

## Visão

PokéGenesis é um laboratório desktop local para observar Pokémon FireRed por pixels e ações, formular hipóteses, executar intervenções controladas, revisar conhecimento e avaliar generalização. A fundação ainda não contém a aplicação, emulador ou agente.

## Limites planejados

- **Desktop:** Tauri 2 + Angular 22, Signals/zoneless quando validados; Rust mantém IPC e tarefas do sistema.
- **Pesquisa:** Python para emulação, visão, agentes, aprendizado, conhecimento, experimentos e avaliação.
- **Dados:** SQLite para metadados/transações e arquivos locais para eventos/blobs conforme ADR da fase pertinente; `.local/` privado.
- **Fluxos:** control plane separado do streaming de frames; schemas versionados em contratos compartilhados.
- **Epistemologia:** `reference_atlas`, `observed_atlas`, `agent_knowledge` e `oracle_eval` separados por interface e persistência.
- **Execução:** offline por padrão, modos de acesso explícitos, budgets/cancelamento e evidências verificáveis.

## Diagrama lógico pretendido

```mermaid
flowchart LR
  ROM[ROM local imutável] --> EMU[Adaptador de emulador]
  EMU --> Frames[Frames e ações]
  Frames --> Vision[Percepção visual]
  Vision --> Agent[Agente e memória observada]
  Agent --> Control[Controle e replay]
  Control --> EMU
  Control --> Store[Event store e artefatos locais]
  Ref[Atlas de referência] -. acesso restrito .-> Eval[Oráculo de avaliação]
  Store --> UI[UI desktop]
  Ref -. nunca importação automática .-> Agent
```

O diagrama é arquitetura-alvo, não evidência de componentes implementados.

## PG-02: decisão e limites

O mGBA 0.10.5 executou a cópia privada da ROM FireRed BR. Captura RGB8 240×160, stepping interno, input/release, snapshot/restore, pause/resume, detach, encerramento sem processo residual e reconexão passaram em validações reais. A implementação usa Lua e bridge loopback, sem leitura de memória no contrato do agente. A GUI continua iniciada e supervisionada manualmente; headless/process management não foram aceitos. Histórico, fontes, evidências e aceite em [SPEC-0002](../specifications/SPEC-0002-emulador.md), [ADR-0002](../adr/ADR-0002-emulador.md) e [relatório PG-02](../reports/PG-02-report.md).
