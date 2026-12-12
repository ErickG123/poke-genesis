# ADR-0005 — Fronteiras científicas e modos de acesso

- **Status:** Aceita e validada em PG-06.
- **Data:** 2026-12-12
- **Contexto:** o agente precisa aprender de pixels e ações sem consultar atlas técnico/oráculo; PG-04 mantém EventStore genérico e PG-03 admite metadata livre. Não há modelo agente, evaluator, Gymnasium ou namespace preenchido ainda.

## Decisão

1. `SessionMode` (manual/agent/replay) permanece separado de `AccessMode` (`VISION_ONLY`, `VISION_ORACLE_REWARD`, `HYBRID`, `ORACLE_ANALYSIS`). Run card registra os dois e a provenance do reward; modo de agente tem default fail-closed `VISION_ONLY`.
2. Mensagem para agente tem schema versionado próprio e projector strict allowlist. Inputs de filename/ROM/seed/variant, debug/info, referência, oracle, prompt/log/tool/cache/embedding não são extensões aceitas. Reward só é incluído com provenance compatível com o modo; campos HYBRID exigem allowlist versionada e escalares tipados.
3. `ORACLE_ANALYSIS` usa schema/papel separado e só pode ser aberto pelo evaluator com episódio fechado. Não é serializável no canal de agente.
4. `reference_atlas`, `observed_atlas`, `agent_knowledge` e `oracle_eval` recebem diretórios/DB independentes. API de aplicação autoriza namespace e operação por papel e fixa paths internamente. O processo worker recebe apenas um payload projetado por stdio limitado; argv/env não carregam path/endpoint privileged.
5. Contaminação de run é terminal: reason `leakage_detected`, status `INVALID_LEAKAGE`, evento auditável e bloqueio no seletor de benchmark. Provenance privilegiada nunca é gravada em `agent_knowledge` pelo API de namespace.
6. A fronteira é defesa-in-depth de aplicação/processo, não sandbox Windows. Não prometer isolamento contra processo comprometido/mesmo usuário. Reavaliar AppContainer/conta OS em fase de auditoria/release.

## Alternativas

- Uma tabela compartilhada com `access_namespace`: rejeitada para informação privilegiada porque o campo é apenas metadado e métodos genéricos permitem query sem ACL.
- Filtrar a UI ou prompt: rejeitado; canais de logs, ferramentas, `info`, filenames, cache e storage continuariam expostos.
- Iniciar evaluator como função no processo do agente: rejeitado; não há boundary observável e torna possível consulta durante episódio.
- Alegar sandbox por `subprocess`: rejeitado; processos na mesma conta continuam com acesso ao filesystem e podem ser depurados.

## Consequências e rollback

Ganha-se um contrato verificável antes de existir policy de agente; os modos híbrido/oracle exigem configuração explícita e geram mais schemas/auditoria. A camada Python protege apenas usuários do API; aplicação comprometida ou escrita direta no SQLite a contorna. Timestamps/IDs técnicos devem ser opacos no canal do agente. Rollback remove código/schema/CLI PG-06 sem tocar `.local`, oracle, datasets, modelos, ROM, saves ou logs.

## Fontes e validação

- Fonte de requisitos do projeto: `01-PROTOCOLO-GERAL.md` seção 4 e `prompts/PG-06-isolamento.md`.
- Contrato de run/event/artifact/namespaces: `referencias/CONTRATOS-E-REGISTROS.md`.
- Implementação é Python stdlib com contrato local próprio; nenhuma API externa/OS sandbox é alegada. Validações e versões estão registradas em `docs/reports/PG-06-report.md`.
