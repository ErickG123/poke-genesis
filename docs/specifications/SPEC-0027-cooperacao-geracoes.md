# SPEC-0027 — Cooperação, crítica e gerações

- **Status/data:** PARTIAL / 2026-12-13.
- **Dependências:** PG-18, PG-20 e PG-26 estão PARTIAL. PG-18 tem uma regra inconclusiva real de tela-título; PG-20 ainda não executa workers; PG-26 tem missões visuais curtas, sem skill de gameplay aceita nem política RL elegível. Não atribuir descoberta nem transmissão de conhecimento de jogo a uma chamada LLM isolada.
- **Diagnóstico inicial:** não havia módulos, schemas, UI nem relatório PG-27. Ollama local 0.34.2 listava `qwen2.5:3b` e `llama3:latest`; não havia evidência de inferência PG-27. Python usa `scripts/pg.py test` e Ruff; não há `pyproject.toml` na raiz. Dados PG-18 são acessíveis como knowledge records, mas nenhuma policy executava experimento de jogo.
- **Cobertura inicial:** `agent_knowledge` contém uma cadeia PG-18 de 7 nós/7 arestas com resultado inconclusivo sobre Return/Start no título; `observed=0/unknown`; nenhuma geração ou mensagem PG-27.

## Escopo e plano

1. Implementar contratos validados para papéis explorer/scientist/critic/teacher/strategist, mensagens com IDs de claim/evidência e direitos explícitos por modo. Critic só emite testes falsificáveis; não modifica histórico.
2. Implementar `GenerationManifest` imutável com lineage, herança allowlisted (`none`, `text`, `structured`, `weights`, `skills`, `episodes`, combinações), budgets computáveis, isolamento de environment/variant e provenance por claim herdada. Herança de weights/skills/episodes exige artefato local resolvido; referências não verificadas são rejeitadas.
3. Implementar recepção/revisão/replicação de knowledge claims, rejeições justificadas e conflitos por contexto sem elevar status/confiança automaticamente.
4. Criar teste controlado de protocolo local no Ollama, se a API local responder: scratch, textual e estruturado com o mesmo modelo, seed, tarefa e teto de tokens. Usar apenas um registro inconclusivo PG-18 sem imagem/oráculo; medir conformidade do schema, citação exata de provenance, overclaim contra status de origem, tokens e duração. Este ensaio mede transmissão de metadados/protocolo, não aprendizagem nem validade de mecânica.
5. Criar uma página Angular local para lineage, papéis/mensagens, revisões/replicações e alegações rejeitadas, com indicação de provenance.
6. Adicionar testes de segurança, integridade referencial, budgets iguais, conflito, repetibilidade determinística do serializador e UI. Executar validação completa e o microensaio real quando Ollama aceitar requisições; preservar falhas.

## Critérios de aceite

| Gate | Critério verificável |
|---|---|
| GEN-01 | Manifest reproduzível, lineage sem ciclos/órfãos, budget agregado explicitado e herança com proveniência individual |
| MSG-01 | Mensagens por papel são schema-valid e não permitem ao critic alterar records ou conceder autoridade privilegiada |
| CRIT-01 | Propostas têm hipótese nula/alternativa, intervenção, controle, resultado que refutaria e limite; não são fatos |
| REP-01 | Recebimento/replicação/rejeição/conflicto são append-only, versionados por contexto e mantêm status/confiança de origem |
| ISO-01 | VISION_ONLY exclui oracle/reference; conteúdo herdado fica marcado como conhecimento prévio, não descoberta independente |
| EXP-01 | Ensaio local real com configurações/orçamento pareados quando runtime disponível; resultado pode ser inconclusivo |
| UI-01 | Grafo/listas visíveis, provenance e alegações não aceitas distinguíveis; componentes PT/EN e testes/build aplicáveis |

## Execução e estado dos gates

| Gate | Estado | Evidência |
|---|---|---|
| GEN-01 | PASS (contrato/software) | `tests/test_pg27_generations.py`; manifests privados no run `run-pg27-transfer-qwen-final-20261213` |
| MSG-01 | PASS (contrato/software) | 15 testes PG-27; mensagens reais exportadas preservam `VISION_ONLY`, direitos e refs |
| CRIT-01 | PASS (contrato/software) | validator de critic exige hipótese, intervenção, controle, resultado refutável e budget |
| REP-01 | PARTIAL | ledger testado; experimento real não produziu evidência independente para replicar nem conflito real |
| ISO-01 | PASS (protocolo observado) | 3 respostas mantiveram status epistemológico e refs; agente sem herança recebeu apenas tarefa/record vazio |
| EXP-01 | PARTIAL | três braços reais no modelo local, um seed, sem gameplay e sem julgamento humano independente |
| UI-01 | PASS (software) | 8 testes Angular e build concluídos; import local com limites e projeção de lineage |

- **Run real:** `run-pg27-transfer-qwen-final-20261213`, Ollama 0.34.2, `qwen2.5:3b`, digest `357c53fb659c5076de1d65ccb0b397446227b71a42be9d1603d46168015c9e4b`, seed 27013. Três chamadas serializadas (`no_inheritance`, `text`, `structured`), temperatura 0 e teto de 256 tokens por braço; 1.163 tokens de prompt, 580 de saída e 18.342,336 ms total. Os três resultados passaram as verificações mecânicas de schema, refs, status e estrutura do teste; `epistemic_status=unknown`, sem overclaim. Artefatos privados: `.local/runs/run-pg27-transfer-qwen-final-20261213/` (prompts, respostas brutas, run card, event journal, manifests, ledger e export com hashes).
- **Limite do teste:** os três braços usaram o mesmo modelo pré-treinado, cuja exposição anterior a Pokémon é desconhecida. `no_inheritance` significa somente ausência da claim PG-18 no prompt. Um único seed, ordem fixa, sem imagem, input de jogo, holdout ou avaliação cega não demonstram transferência causal nem aprendizagem. O controle do braço estruturado foi formulado como “não pressionar Start ou pressionar qualquer outra tecla”, misturando controle neutro e tecla alternativa; a validação estrutural não detecta essa confusão.
- **Status final:** PARTIAL. Contratos, ledger, UI e microensaio de protocolo estão implementados e executados; a transferência cultural/comportamental no jogo não foi testada. Não alterar o status da claim de origem, `observed` ou cobertura do jogo.

## Limitações conhecidas e retomada

- Sem agents PG-20 e tarefas elegíveis, o experimento local de texto não comprova transferência comportamental no FireRed nem comparação causal generalizável.
- Não há checkpoint elegível para herança de pesos. Skills e episódios de gameplay continuam sem artefatos aprovados; metadados não os substituem.
- Uma amostra e um modelo não suportam estimativa estatística ou afirmação de ganho cultural. Não use exemplos sintéticos na análise do ensaio real.
- Para validar transmissão comportamental, avançar as dependências PG-18/20/26, definir tarefa e holdout independente, medir custo agregado por geração e replicar em seeds/sessões distintas com avaliador cego. Aumentar amostras e corrigir o contraste intervenção/controle antes de interpretar efeito.

## Validação executada

- `$env:PYTHONPATH='python'; python -m unittest discover -s tests -p 'test_pg27_generations.py' -v`
- `python scripts/pg.py test`
- `ruff check` nos módulos e testes PG-27
- `py_compile` dos módulos e CLIs Python
- `npm test -- --watch=false` / `npm run build` do workspace desktop, conforme scripts locais documentados
- `python scripts/pg27_run_transfer.py --run-id run-pg27-transfer-qwen-final-20261213` (exit 0; 18.342,336 ms; três chamadas locais, sem endpoint externo)
- `npm test -- --watch=false` (8 testes / exit 0) e `npm run build` (exit 0), em `apps/desktop/`.
- `ruff check ...` (exit 0), `py_compile` (exit 0); 15 testes focados PG-27 (exit 0). A invocação inicial sem `PYTHONPATH=python` falhou com `ModuleNotFoundError`; rerun corrigido passou.
- Execuções Ollama anteriores e falhas estão preservadas nos diretórios `.local/runs/run-pg27-transfer-qwen-20261213/`, `...retry1.../` e `...retry2.../`; os novos artefatos não sobrescrevem essas tentativas.
