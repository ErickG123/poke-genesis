# Matriz de campos — modos de acesso PG-06

`Allow` é a política do payload exposto ao processo agente, não uma alegação de conteúdo já produzido. `Deny` significa que o campo sequer é aceito pelo construtor; não apenas ocultado na UI. `Post-only` é para evaluator depois de episódio fechado e não é acessível durante a sessão competitiva.

PG-08 implementa somente contratos read-only pós-episódio. O perfil de produção está vazio; todo campo listado no [catálogo de campos privilegiados](../oracle/privileged-fields.md) continua `unsupported`. A matriz não implica offsets nem leituras reais.

| Campo/dado | Origem/provenance | VISION_ONLY | VISION_ORACLE_REWARD | HYBRID | ORACLE_ANALYSIS | Controle |
|---|---|---|---|---|---|---|
| Pixels RGB8 atuais | `observed/frame_capture` | Allow | Allow | Allow | Post-only | bytes/base64 e shape fixos; agente não recebe referência |
| Histórico de ações do próprio run | `agent/action` ou humano registrado | Allow | Allow | Allow | Post-only | botão/hold/frame do próprio histórico; append-only |
| Recompensa ausente | nenhuma | Allow | Allow | Allow | N/A | null, provenance `none` |
| Recompensa calculada só dos pixels | `observed/intrinsic_visual` | Allow | Allow | Allow | Post-only | valor + versão/método explícitos; sem score de evaluator |
| Reward privilegiado | `oracle_eval/privileged_reward` | Deny | Allow (somente canal escalar) | Deny (não há allowlist de reward HYBRID nesta versão) | Post-only | prova de modo e provenance no run card/evento |
| Campos de estado privilegiado (HP/map/flags/etc.) | `reference_atlas` ou `oracle_eval` | Deny | Deny | Allow somente por allowlist versionada | Post-only | valores tipados limitados, origem por campo |
| Nome/caminho/hash/código da ROM | registry/local FS | Deny | Deny | Deny por padrão | Post-only se necessário | ID técnico permanece em manifesto privado, não no payload |
| Variante, ROM identity label, seed de benchmark | config/evaluator | Deny | Deny | Deny por padrão | Post-only | IDs opacos no run; não colocar label no filename |
| Índice absoluto de frame, snapshot/save bytes | emulator internals | Deny por padrão | Deny por padrão | Só campo explicitamente aprovado | Post-only | não expor adapter/savestate handle |
| `info`, logs de debug, erro detalhado, tool output | infraestrutura | Deny | Deny | Deny por padrão | Post-only redigido | broker expõe status sanitizado apenas |
| Prompt, cache, embedding e resposta de ferramenta | derivados de contexto | Deny por padrão | Deny por padrão | Deny por padrão | Post-only | provenance transitiva; bloquear escrita privilegiada em namespace de agente |
| IDs de run/episode/action | gerador local | Allow opaco | Allow opaco | Allow opaco | Post-only/referências internas | UUID opaco, sem timestamp/path embutido |
| `reference_atlas` | fonte técnica/referência | Deny | Deny | Deny salvo campo materializado explicitamente | Post-only | DB/namespace separado; ACL app |
| `observed_atlas` e `agent_knowledge` | observação/descoberta do agente | Read/write conforme papel | Read/write conforme papel | Read/write conforme papel | Read-only após episódio | DBs separados e provenance; nenhuma importação automática de referência |
| `oracle_eval` | avaliador privilegiado | Deny | Deny exceto reward escalar contratado | Deny por padrão | Post-only | DB/processo/papel separados; nunca join no agent worker |
