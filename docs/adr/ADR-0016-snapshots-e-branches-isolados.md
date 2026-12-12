# ADR-0016 — Snapshots de emulador e branches privados isolados

- **Status/data:** Aceito para PG-17 / 2026-12-12
- **Contexto:** PG-02/03 fazem snapshot/restore no mGBA, PG-04 fornece blob store transacional e PG-06 define modos de acesso. O mGBA adapter atual só conversa com GUI externa, não cria um processo separado nem atesta runtime/save copy; snapshots não podem ser ramificados no mesmo processo sem garantir isolamento.

## Opções

1. Restaurar snapshots sequencialmente no adapter da sessão primária.
2. Armazenar snapshots via EventStore e exigir uma nova instância de adapter/runtime por branch; rejeitar adapters reais sem atestação explícita de ROM/save/runtime privado e bloquear fork em JOURNEY.
3. Copiar state files diretamente para diretórios variados e considerar qualquer hash suficiente.

## Decisão

Adotar opção 2. SnapshotStore escreve bytes de estado como blob content-addressed no EventStore, um record artifact append-only e um manifest privado. snapshot_type=emulator_snapshot distingue estado do core de game save e neural checkpoint. BranchManager nunca aceita o adapter principal nem reusa adapter ativo; cada factory precisa retornar instância própria. Runtime real deve estar no diretório privado exclusivo do branch e comprovar ROM/save isolados. Restore compara frame/hash e exige callback de reset para tracking, histórico e fila de ações.

LAB permite fork/rewind/restaurar. JOURNEY pode registrar sessões contínuas, porém a API bloqueia fork, rewind, discard/commit de branch e restore. Branches são executados em budgets finitos. O commit da branch arquiva o resultado sob a árvore de branch e nunca grava no save nem no processo principal. Discard preserva o snapshot/eventos como trilha de auditoria.

## Consequências

- O contrato atual de mGBA não satisfaz a atestação de isolamento; código sintético valida apenas software.
- EventStore exige registro de run antes de artefatos/eventos e mantém blobs órfãos em falha para auditoria, sem exclusão automática.
- Resultado de snapshot repetido não é amostra independente; report inclui hashes e distinct snapshot count.
- Salvar/restaurar external observation state depende de callback do cliente; ausência ou erro bloqueia a operação.

## Rollback

Descontinuar versões dos schemas/CLI mantendo blobs, DBs, manifests e branches. Não apagar dados nem alterar saves. Migrations só por ADR posterior.

## Fontes verificadas

Códigos locais da base f8b1df9: python/pokegenesis/emulator.py, sessions.py, mgba_adapter.py, event_store.py, event_contracts.py e isolation.py; nenhuma API externa ou dependência nova.
