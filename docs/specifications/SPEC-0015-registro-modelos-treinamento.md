# SPEC-0015 — Treinamento RL e registro de modelos

- **Fase:** PG-15
- **Status:** PARTIAL
- **Data:** 2026-12-12
- **Base:** PG-14 `3b8fdc7`, `main` sincronizada e limpa.
- **Dependência:** PG-14 PARTIAL. `PokegenesisEnv`/Gymnasium 1.4.0 existe, mas não possui tarefa/reward FireRed revisada, dataset de treino real ou success detector de jogo.

## Diagnóstico

Python de projeto `.venv`: 3.12.3, Gymnasium 1.4.0, NumPy 2.5.5. PyTorch e Stable-Baselines3 não estão instalados. `requirements-pg14.lock` cobre somente Gymnasium. Não há dataset ou modelo; nenhum treinamento pode produzir evidência válida hoje. `VisualTask` aceita template terminal genérico, mas nenhuma template real FireRed foi aprovada. A reward visual é apenas heurística potencialmente explorável, e reward neutro não fornece sinal útil. Sem esses gates, integração PPO/DQN não habilita treino de jogo.

Nenhuma ROM, save, atlas, oracle, checkpoint ou dataset foi consultado nesta fase inicial. Nenhum artefato privado foi listado. O trabalho inicial fica restrito a manifest/schema/model registry seguro, validação fail-closed de elegibilidade e teste de serialização sem importar pickle.

## Plano

1. Definir versão de `TrainingManifest`, ModelCard e episode metrics com commit/dirty hash, config/environment/reward/perception versions, seeds, origem/license/access, modo, orçamento/recursos, status, checkpoint hashes e limitações.
2. Validar antes de qualquer treino: tarefa/protocolo aprovados, dataset disponível e separado, reward autorizada, modo explícito, orçamento limitado, backend/library versions e paths privados.
3. Criar registry append-only em raiz `.local/models` ou path privado explícito, hashes de artefatos, sem carregar `pickle`/`torch.load` e sem sobrescrever modelo/run.
4. Implementar agregação de métricas de episódios e validação de seeds/splits. Não sintetizar losses ou métricas quando não houve train/eval.
5. Usar state format seguro/documentado somente quando biblioteca suportada for instalada, com allowlist/checksum e confiança de origem; distinguir resume exato, warm-start e re-init.
6. Não instalar PyTorch/SB3 nem iniciar treino até validação humana do dataset/reward/task e decisão explícita de dependências. Fase termina PARTIAL com `TRAIN-REAL BLOCKED` se os gates não aparecerem.
7. Testar contratos sintéticos, path safety, append-only, hashing, gate negativo e relatórios; atualizar status, SPEC, coverage e report.

## Critérios

| ID | Critério | Evidência |
|---|---|---|
| MAN-01 | training run card com parâmetros/proveniência/splits/seed/resources/status | schema e validador |
| MOD-01 | ModelCard/hash/lineage, registro privado append-only | API/CLI/schema e testes |
| SAFE-01 | sem pickle/untrusted load; eligibility gate fail-closed | teste adversarial e path/hash validation |
| MET-01 | métricas agregadas somente de episódios/run registrados | teste sintético rotulado; missing/unknown preservados |
| RES-01 | resume e warm-start separados, limitações serializadas | contrato; execução BLOCKED sem backend/checkpoint próprio |
| TRAIN-REAL | treino pequeno PPO/DQN e eval independente com ≥ seeds viáveis | BLOCKED sem dataset/tarefa/reward e dependências aprovadas |

## Limites

Um manifest/model registry não é treinamento. Testes de JSON/registry não medem política, convergência, fps de GPU ou sucesso. Torch/SB3 ausentes não serão instalados globalmente. Nenhum checkpoint será baixado, carregado ou exportado a um serviço.

## Histórico

- 2026-12-12: diagnóstico de dependências e gates; Torch/SB3 ausentes; escopo de registry e preflight definido antes de implementação.
- 2026-12-12: fail-closed preflight, run/model registries privados, hashing/verificação sem loader, agregação de métricas e CLI preflight/append/verify implementados; TRAIN-REAL continua bloqueado.
- 2026-12-12: preflight repetido com manifest incompleto retornou `BLOCKED`, `eligible=false`, `training_started=false`, exit 3; 8 testes PG-15 e suíte de 190 testes (1 skip) passaram.
- 2026-12-13: `.venv` confirmou framework Gymnasium, sem Torch/SB3; dois schemas JSON parseados. Preflight em manifest mínimo permaneceu BLOCKED, sem iniciar treino. 8 testes PG-15 e suíte 343/1 skip passaram; registry/model registry sem mudança. Run privado `run-pg15-followup-20261213`.

## Execução e aceite

| Critério | Estado |
|---|---|
| MAN-01 | PASS do schema/manifest e gates; run cards produzidos agora ficam apenas PLANNED/BLOCKED |
| MOD-01 | PASS de contrato sintético; card privado versionado/hashing, sem modelo real registrado |
| SAFE-01 | PASS de gates, paths e formatos permitidos; nunca desserializa; hash alterado é detectado |
| MET-01 | PASS agregador sobre episode fixtures simuladas, com null/unknown/provenance mantidos |
| RES-01 | PARTIAL: formatos não são carregados; resume/warm-start não implementados por ausência de backend/checkpoint próprio |
| TRAIN-REAL | BLOCKED: PyTorch/SB3 ausentes, PG-14 sem tarefa FireRed/reward/dataset real; nenhum treino/eval foi iniciado |

Os testes positivos do gate são manifests hipotéticos em memória para verificar campos; não representam dataset, tarefa ou run real. A única CLI executada nesta fase registra status BLOCKED em `.local/`; métricas do código são fixtures `simulated=true`.
