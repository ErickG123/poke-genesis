# Protocolo geral vinculante de engenharia e pesquisa

## 1. Decisões e escopo
Projeto PokéGenesis, FireRed como primeiro ambiente, ROM fornecida pelo usuário. Local-first, Windows inicial, sem conta ou serviços pagos obrigatórios. Tauri 2/Rust + Angular 22 preferencial (verificar versão estável), Python para pesquisa e OpenCV/PyTorch/Gymnasium/SB3 conforme compatibilidade. Validar dependências e lockfiles antes de uso; não inventar APIs. mGBA é candidato principal, não garantia de headless/stepping no ambiente real. Escolher via spike PG-02. Ollama opcional. SQLite para metadados, arquivos locais para traces/blobs. Separar control plane do streaming de frames. Tudo modular, sem microserviços desnecessários.

## 2. Estrutura alvo (ajuste por ADR, sem scaffolds vazios)
```
pokegenesis/
  AGENTS.md
  .agents/{rules,skills}/
  apps/desktop/{src,src-tauri}/
  crates/                 # Rust compartilhado se necessário
  packages/contracts/     # schemas/protocolos versionados
  python/pokegenesis/     # emulator, perception, agents, learning, knowledge, experiments, evaluation
  configs/{environments,training,experiments,benchmarks}/
  scripts/                # bootstrap e CLI auxiliares, PowerShell quando útil
  tests/{fixtures,integration,e2e}/
  docs/{specifications,adr,reports,architecture,research,game,operations}/
  .local/                 # ignorado, ROM registry, runs, saves, blobs, datasets, models, oracle
```
Angular feature-based, componentes com `.ts`, `.html`, `.scss` separados, interfaces/tipos de domínio em `.model.ts`, sem templates/styles inline; Signals, zoneless; i18n PT/EN, sem emojis na UI, ícones livres; ESLint, Prettier, Husky, Vitest, Playwright. Rust módulos por responsabilidade, structs compartilhadas em módulos próprios, erros tipados, fmt/clippy/test. Python typed, pyproject, lockfile, Ruff/Pytest (ou equivalentes justificados), type checking e tests. Conventional commits, CI lint/build/test e release semântico somente autorizado. Não instalar software globalmente ou modificar sistema sem necessidade/consentimento.

## 3. Segurança, propriedade e armazenamento
ROM original fica onde o usuário colocou; registrar hash antes/depois. `.local/` ou path configurado para conteúdo privado; gitignore defensivo para ROM/BIOS/saves/dumps/frames/datasets/modelos/checkpoints/DBs/exports privados mesmo na raiz. Não copiar assets protegidos para distribuição. Não baixar ROM. Não publicar logs com caminhos pessoais, segredos ou dumps. Não fazer uploads externos. Fixtures sintéticas próprias em CI. Modelos locais não confiáveis não são desserializados automaticamente. Limites de disco, CPU, GPU, steps, branches e wall time; kill switch; cancelamento e checkpoint; não iniciar jobs ilimitados. Backup com checksums, retenção explícita e restauração testada.

## 4. Separação epistemológica
- **reference_atlas**: fatos de referência, decompilação, fontes externas e oráculo, acessível ao pesquisador, não ao agente cego.
- **observed_atlas**: mapas/entidades percebidos por agente, com origem e incerteza.
- **agent_knowledge**: hipóteses, experimentos, regras e revisões, com evidência e escopo.
- **oracle_eval**: avaliação independente privilegiada, armazenada e acessada separadamente.
- VISION_ONLY: pixels e ações passadas, sinais de recompensa exclusivamente observáveis/intrínsecos; VISION_ORACLE_REWARD: pixels mas recompensa privilegiada declarada; HYBRID: campos privilegiados explicitamente allowlisted; ORACLE_ANALYSIS: referência/avaliação, não competição. LAB permite snapshots, JOURNEY não. Um run tem ambos os eixos de configuração. Modelos pré-treinados têm priors, não afirmar ausência de conhecimento prévio. Contaminação invalida comparação. Referência nunca vira conhecimento por import automático.

## 5. Documentação obrigatória e contínua
`docs/STATUS.md` é a fonte de estado: fase, dependências, status, última evidência, comandos, gaps. `docs/specifications/SPEC-XXXX-*.md` define intenção, requisitos, contrato, riscos, testes, critérios. `docs/adr/ADR-XXXX-*.md` registra contexto, opções, decisão, consequência, rollback. `docs/reports/PG-XX-report.md` registra diagnóstico, mudanças, testes reais/mocks, resultados, evidências, limitações, coverage, próximos passos. `docs/research/` contém protocolo, diário científico e resultados gerados/curados; `docs/game/` índices e cobertura sem binários privados. `docs/operations/` instalação, execução, troubleshooting e backup. `docs/architecture/` contratos, diagramas, fluxos. Cada alteração relevante tem decisão ou SPEC atualizada. Cada execução produz run card e eventos, inclusive abortos, falhas e resultados negativos. Não escrever manualmente números fictícios para preencher dashboards.

Documentação automática é gerada a partir do store (não usar o LLM como fonte de números). Manifests e evidências locais, relatórios com links relativos/IDs. Versionar schemas, configurações e scripts; conteúdo privado fica fora do Git. Links para evidências locais podem ser resolvidos por CLI/UI. Se export público for pedido, gerar redigido e excluir conteúdo proprietário.

## 6. Gates e metodologia
Status NOT_STARTED/IN_PROGRESS/PASS/PARTIAL/BLOCKED/FAIL. PASS apenas se critérios e testes aplicáveis comprovados; dependência crítica bloqueada impede fase dependente; trabalho independente permitido com ADR/relatório. Não confundir código implementado com treinamento executado. Dados sintéticos somente para testes/demos identificados. Experimentos com protocolo prévio, controles, seeds, orçamento, snapshots independentes, resultados negativos e avaliação holdout. Não afirmar causalidade a partir de correlação, nem que repetir snapshot determinístico gera amostras independentes. Confiança calibrada e unknown quando necessário. Comparar baselines em condições equivalentes, incluir custos de branches, compute e intervenções. Não prometer zerar jogo, velocidade ou completude.

## 7. Comandos sugeridos (implementar e documentar conforme CLI real)
`rom inspect`, `rom register`, `session record`, `session replay`, `atlas coverage`, `vision evaluate`, `train`, `train resume`, `evaluate`, `experiment run`, `knowledge export`, `benchmark run`, `reports generate`, `doctor`. Não declarar comandos existentes antes da implementação. Usar configs versionadas e caminhos locais configuráveis.
