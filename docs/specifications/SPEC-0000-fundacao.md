# SPEC-0000 — Fundação e governança

- **Fase:** PG-00
- **Status:** PASS
- **Data:** 2026-12-12
- **Escopo:** diagnóstico, proteção da ROM e dados privados, documentação SDD, bootstrap local sem dependências cloud e validação reproduzível do ambiente.
- **Dependências:** nenhuma.

## Diagnóstico inicial

Repositório Git em `main`, sem commits e sem arquivos rastreados. Windows 11 Pro. `firered.gba` é o único `.gba` na raiz, 16.777.216 bytes; SHA-256 `575ba876bc795f233febadc8e1fb2f95a732ef232812a233016d4dfc75256b5d`; SHA-1 `23ef7b828ac850c248d35bedda3904c65b7bb6e2`. Header: título `POKEMON FIRE`, game code `BPRE`, maker bytes `3031`, software version `0`. Idioma/revisão e compatibilidade permanecem desconhecidos. O original não será movido nem alterado.

Ambiente observado: Windows 11 Pro; Git 2.40.0.windows.1; Python 3.12.3; Node 24.18.0; npm 11.5.2; Rust/Cargo 1.101.0-nightly. Não foram localizados `uv` ou CLI `tauri`. Angular 22 requer Node `^22.22.3 || ^24.15.0 || ^26.0.0`; o Node observado satisfaz a faixa documentada. Não há lockfiles ou dependências instaladas. Disco C: reportou 28.044.869.632 bytes livres. Consulta WMI não retornou contagem de processadores/memória, portanto hardware permanece não medido. Nenhum arquivo estava rastreado antes da fase.

## Plano e limites

1. Criar governança SDD, templates e mapa de fases/cobertura sem alegar funcionalidades futuras.
2. Criar bootstrap/check/test apenas com Python stdlib e PowerShell, sem instalar ferramentas ou iniciar treinamento.
3. Registrar a ROM local com hash/header e caminho somente em `.local/`; excluir ROMs e outros dados privados do Git.
4. Validar ignore, pré-requisitos e testes unitários com fixtures sintéticas; testar hash antes/depois.
5. Gerar relatório com comandos, códigos de saída, artefatos, resultados, gaps e próximos passos.

Não fazem parte desta fase: aplicação Tauri/Angular, emulação, alteração de ROM, extração de assets, IA, treino, atlas de referência ou descobertas do agente. Essas entregas pertencem às fases seguintes.

## Requisitos e aceite

| ID | Requisito | Critério de aceite |
|---|---|---|
| FND-01 | ROM original preservada | SHA-256 antes e depois idênticos; nenhuma cópia no Git |
| FND-02 | Registro privado da ROM | Manifest local com hash, tamanho, campos do header e campos desconhecidos explícitos; path não sai em logs públicos |
| FND-03 | Proteção Git | ROM/save/state/BIOS/dados locais ignorados; teste com `git check-ignore`; sem remoção de histórico |
| FND-04 | Bootstrap reproduzível | Script PowerShell documentado, Python stdlib, operações locais idempotentes |
| FND-05 | Diagnóstico verificável | Comando reporta dependências encontradas/ausentes sem instalá-las |
| FND-06 | SDD e evidências | ADR, inventário, status de PG-00..31, templates, run card/evento e relatório |
| FND-07 | Testes aplicáveis | Testes automatizados de parser/manifest/política de paths; identificados como sintéticos quando aplicável |

## Decisões, riscos e rollback

ADR-0001 define monorepo modular com núcleo local em Python nesta fundação e reserva Angular/Tauri/Rust para validação de dependências e spikes dedicados. Risco principal: ferramentas Rust são nightly e a dependência de desktop (WebView2/compiladores) não foi validada. Rollback de artefatos versionados é remoção/reversão convencional; dados privados `.local/` nunca são removidos automaticamente.

## Plano de testes

- `python scripts/pg.py test`: testes unitários com ROMs sintéticas em diretório temporário, sem dados do usuário.
- `python scripts/pg.py doctor`: checagem local de Python, Node, npm, Rust/Cargo, Git e ferramentas opcionais.
- `git check-ignore -v firered.gba` e paths sintéticos de save/state/BIOS/local.
- Comparar SHA-256 original antes/depois da execução da fase.

## Resultado e histórico

- **Aceite:** PASS nos sete requisitos FND-01..FND-07. O diagnóstico de ambiente passou; indisponibilidades futuras (toolchain Rust stable, Angular CLI 22 e mGBA) são gates explicitamente registrados para as fases dependentes.
- **Validações:** `pwsh -NoProfile -File scripts/pg.ps1 test` exit 0 (5 testes); `doctor` exit 0; `bootstrap` exit 0 e segunda execução preservou manifesto existente; `git check-ignore` confirmou ROM e padrões privados; SHA-256 antes/depois igual.
- **Evidência privada:** `.local/runs/run-pg00-foundation-20261212/`.
- 2026-12-12: diagnóstico, implementação, validações e relatório concluídos.
