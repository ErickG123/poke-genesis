# ADR-0001 — Arquitetura inicial do PokéGenesis

- **Status:** Aceita para PG-00; decisões específicas de runtime são provisórias até seus spikes.
- **Data:** 2026-12-12
- **Contexto:** projeto local-first de pesquisa em Pokémon FireRed, Windows inicialmente, com requisitos de rastreabilidade, separação epistemológica e dados privados.

## Opções consideradas

1. Aplicação monolítica com lógica e UI misturadas.
2. Monorepo modular, núcleo de experimento em Python, UI desktop Tauri 2 + Angular e componentes Rust somente quando os contratos justificarem.
3. Microserviços e serviços remotos desde o início.

## Decisão

Adotar opção 2. Nesta fundação, a infraestrutura executável será Python stdlib + scripts PowerShell, sem instalação global e sem dependência cloud. Áreas de desktop, contratos e pesquisa terão limites documentados e só ganharão código quando suas fases definirem contratos testáveis. SQLite/arquivos locais, formato de eventos e transporte de frames serão decididos antes das fases que os implementam. O `.local/` será privado e ignorado pelo Git.

Separar `reference_atlas`, `observed_atlas`, `agent_knowledge` e `oracle_eval`; manter trilhas VISION_ONLY, VISION_ORACLE_REWARD, HYBRID e ORACLE_ANALYSIS explicitamente declaradas por execução. Nenhum conhecimento de referência será importado automaticamente para o agente.

## Consequências

- Bootstrap/testes iniciais não precisam de rede nem pacotes Python externos.
- Angular 22 é tecnicamente compatível com Node 24.18 observado segundo a matriz oficial consultada em 2026-12-12; Angular CLI 21.2.6 está instalada e não foi usada para gerar um app.
- Rust nightly observado não será tratado como toolchain estável para builds reproduzíveis. Tauri não está instalado e nenhum spike de emulador foi feito.
- Cada runtime e dependência terá versão, licença e compatibilidade confirmadas na fase de adoção.

## Rollback

Reverter a decisão em ADR posterior, preservando o histórico. Não remover `.local/`, manifests, runs ou ROMs como parte do rollback.

## Fontes verificadas

- Angular releases e suporte: https://angular.dev/reference/releases (consultado em 2026-12-12; Angular 22 active; projeto Angular sob MIT, https://github.com/angular/angular/blob/main/LICENSE).
- Compatibilidade Angular/Node: https://angular.dev/reference/versions (consultado em 2026-12-12; Angular 22 aceita Node `^24.15.0`).
- Tauri releases: https://github.com/tauri-apps/tauri/releases (consultado em 2026-12-12; v2.13.0 publicada em 2026-11-28; licença MIT OR Apache-2.0, ver https://github.com/tauri-apps/tauri/blob/dev/Cargo.toml). Versões e licenças de dependências serão revalidadas ao introduzi-las.
