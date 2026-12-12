# Relatório PG-00 — Fundação e governança

- **SPEC:** [SPEC-0000](../specifications/SPEC-0000-fundacao.md)
- **Data:** 2026-12-12
- **Status:** PASS
- **Dependências:** nenhuma.
- **Commit/config:** sem commit-base; o repositório estava sem commits e os arquivos de entrada do usuário já estavam não rastreados. Nenhum commit foi criado. Configuração executada: scripts locais sem instalar pacotes.
- **Run ID:** `run-pg00-foundation-20261212`
- **Evidência privada:** `.local/runs/run-pg00-foundation-20261212/` (run card, eventos e logs; ignorada pelo Git).

Dependências de PG-00..31 em `docs/STATUS.md` foram conferidas contra os cabeçalhos dos prompts. As dependências para fases futuras permanecem `NOT_STARTED`, não representam aprovação ou execução.

## Diagnóstico e decisão

O repositório era um Git vazio na branch `main`, sem arquivos rastreados. Existia uma única ROM `.gba` na raiz. A arquitetura local-first e os limites entre referência, observação, memória do agente e oráculo foram registrados em [ADR-0001](../adr/ADR-0001-arquitetura-inicial.md). Nenhum emulador, UI, agente ou treinamento foi executado nesta fase.

## ROM e preservação

`firered.gba`, 16.777.216 bytes. SHA-256 antes e depois: `575ba876bc795f233febadc8e1fb2f95a732ef232812a233016d4dfc75256b5d`; SHA-1: `23ef7b828ac850c248d35bedda3904c65b7bb6e2`. Header observado: título `POKEMON FIRE`, game code `BPRE`, maker `3031`, software version `0`. Idioma, revisão e compatibilidade permanecem desconhecidos. O manifesto que inclui caminho local existe apenas em `.local/rom-registry/rom-manifest.json`; os logs públicos não incluem caminho pessoal. `git check-ignore -v firered.gba` mostrou regra `.gitignore:2:*.gba`; `git ls-files -- firered.gba '*.gba' '*.sav' '*.state*' '*bios*.bin'` não retornou arquivos.

## Implementação

- Governança SDD: `AGENTS.md`, regras e skills locais em `.agents/`, SPEC, ADR, templates e status das 32 fases.
- Bootstrap, diagnóstico e inventário GBA em `scripts/pg.ps1` e `scripts/pg.py`, usando Python stdlib e sem instalação global.
- `.gitignore` protege ROMs, BIOS, saves, estados, dumps, `.local/`, runs, datasets, modelos, checkpoints, secrets e artefatos de build.
- Documentação de arquitetura, dependências, instalação, roadmap, cobertura e pesquisa.
- Estrutura alvo recebe READMEs com limites; não foram criados subprojetos executáveis vazios.

## Ambiente observado

Windows 11 Pro; Git 2.40.0.windows.1; Python 3.12.3; Node 24.18.0; npm 11.5.2; Angular CLI 21.2.6; Rust/Cargo 1.101.0-nightly; Tauri CLI ausente. CPU Intel Core i5-12400 (6 cores/12 threads), RAM 16 GiB. `uv` e executável mGBA não localizados no PATH. O Node satisfaz a faixa oficial documentada para Angular 22, mas a CLI local é 21.2.6. Rust nightly não foi usado para build; selecionar stable antes do desktop. mGBA não foi executado/testado. Duas leituras de espaço livre divergiram; a última leitura privada do doctor foi 37.248.671.744 bytes, apenas snapshot.

## Execução e evidências

| Comando | Resultado | Duração observada | Notas |
|---|---:|---:|---|
| `python -m py_compile scripts/pg.py tests/test_pg.py` | exit 0 | 134 ms | sintaxe dos módulos |
| `pwsh -NoProfile -File scripts/pg.ps1 bootstrap` | exit 0 | 1.586 ms | hash correspondeu; manifesto privado preservado |
| `pwsh -NoProfile -File scripts/pg.ps1 test` | exit 0 | 757 ms | 5 testes sintéticos passaram |
| `pwsh -NoProfile -File scripts/pg.ps1 doctor` | exit 0 | 2.092 ms | Python/Git/Node/npm/Rust/Cargo encontrados; Rust nightly; Tauri e mGBA ausentes; Angular CLI 21.2.6 |
| `git check-ignore --no-index -v firered.gba sample.sav sample.state0 firmware.bios .local/runs/synthetic/events.jsonl` | exit 0 | 34 ms | todos os padrões retornados como ignorados |
| Auditoria do índice PG-00..31 contra cabeçalhos dos prompts | PASS | 0 ms medidos pelo script | 32 fases e referências de dependência conferidas |
| SHA-256 antes/depois do conjunto final de comandos | validado | incluído na execução privada | ambos `575ba876bc795f233febadc8e1fb2f95a732ef232812a233016d4dfc75256b5d` |

Testes: header sintético, header truncado, hash/unknowns do manifesto, escrita JSON atômica e caminhos privados ignorados no Git. Todos passaram. São testes unitários sintéticos; não validam emulador nem jogo real.

## Aceite por requisito

| Requisito | Status | Evidência |
|---|---|---|
| FND-01 ROM preservada | PASS | SHA-256 antes/depois idêntico |
| FND-02 Manifesto privado | PASS | `.local/rom-registry/rom-manifest.json`; unknown explícito |
| FND-03 Proteção Git | PASS | testes sintéticos + `git check-ignore`; nenhum binário privado rastreado |
| FND-04 Bootstrap reproduzível | PASS | bootstrap e reexecução exit 0, preservando manifesto |
| FND-05 Diagnóstico de pré-requisitos | PASS | `doctor` exit 0 lista presentes, ausência opcional e nightly |
| FND-06 SDD e evidências | PASS | SPEC, ADR, índice, status, templates, run card/eventos, inventário e este relatório |
| FND-07 Testes aplicáveis | PASS | 5 testes sintéticos passaram |

## Cobertura, segurança e limitações

Cobertura inicial/depois: `reference`, `observed`, `agent_knowledge` e `oracle_eval` continuam com zero unidades e denominador unknown; nenhum conteúdo do jogo foi mapeado. Nenhum dado foi enviado externamente, nenhuma dependência instalada e nenhum arquivo ROM foi rastreado. O manifesto privado contém caminho local e permanece fora do Git.

Riscos abertos: CLI Angular 21.2.6 difere do alvo 22; Rust é nightly; Tauri CLI e executável mGBA não estão disponíveis no PATH; identidade completa e compatibilidade da ROM ainda não verificadas; leitura de disco oscilou. Esses itens bloqueiam ou condicionam suas fases correspondentes, não o bootstrap PG-00.

## Próxima fase e rollback

Próximo gate é PG-01 (registro/identidade da ROM), mediante solicitação/autorização do usuário, conforme o prompt mestre. Não iniciar PG-02 automaticamente. Rollback de código por reversão normal; não apagar `.local/` ou dados privados. Nenhum treinamento foi iniciado e nenhum resultado de treinamento é alegado.
