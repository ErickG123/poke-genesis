# Cobertura do jogo e do agente

Este é o índice inicial de cobertura, não um mapa do jogo. O catálogo completo de eixos e regras está em `referencias/MAPA-DE-COBERTURA-FIRERED.md`.

| Namespace | Itens mapeados | Denominador | Status |
|---|---:|---|---|
| reference | 0 | unknown | NOT_MAPPED |
| observed | 0 | unknown | NOT_MAPPED |
| agent_knowledge | 0 | unknown | NOT_MAPPED |
| oracle_eval | 0 | unknown | NOT_MAPPED |

Nenhum mapa, mecânica, entidade ou campanha foi verificado nesta fase. Esses zeros são estado do catálogo inicial, não métrica de desempenho ou prova de ausência no jogo. Não usar a referência como memória do agente.

## Identidade técnica da ROM

PG-01 inspecionou e registrou uma ROM local (`rom-575ba876bc795f23`), mas sua assinatura não corresponde aos perfis FireRed Rev 0/1 consultados; status `unknown/unmatched`. Esse registro técnico não conta como entidade/mapa observado nem altera os contadores acima. Ver [rom-identity.md](rom-identity.md).

## Infraestrutura PG-02 — cobertura do contrato de emulador

Esta seção mede apenas validação de infraestrutura do agente; não altera namespaces de conhecimento do jogo.

| Capacidade | Estado observado |
|---|---|
| Boot de ROM privada e handshake | Observado em mGBA 0.10.5 |
| Captura do core e normalização 240×160 RGB8 | Observado em execução real |
| Input START e alteração visual | Observado; índices externos incluem atraso de entrega |
| Avanço exato N frames | Aceito pelo callback no smoke real (60→60); tempo de parede/contador externo são medidas distintas |
| Snapshot/restore reproduzível | Aceito no smoke real com captura de pixels alinhada |
| Handshake de protocolo v1 | Validado em smoke real; tentativa tardia sem host aberto falhou e foi preservada |
| Pause/resume, close/detach, recuperação e processo órfão | Aceitos no lifecycle real; pausa reteve capture, retomada liberou, close deixou zero processos e novo frontend reconectou |
| Contrato sem acesso à memória | Implementado |
| Adaptador fake isolado | Testes sintéticos identificados `simulated` |

Status desta matriz: PASS para infraestrutura PG-02. A cobertura de mapa/mecânicas permanece nos zeros/unknown acima.
