# Política de retenção PG-04

## Escopo e local

Banco, blobs, exports e temporários ficam em `.local/event-store/` ou em path privado explicitamente configurado. A pasta é excluída do Git. Não copiar evidências para serviços externos. O sistema não remove dados automaticamente; preservar originais e resultados negativos é requisito de rastreabilidade.

## Classes

| Classe | Dados | Retenção nesta fase | Limite/controle |
|---|---|---|---|
| `semantic` | eventos, ações, observações e revisões | manter completos; sem TTL automático | consultas e export por run |
| `keyframe` | frames escolhidos e metadados | somente se selecionados explicitamente | hash, `capture_policy`, `dropped`; blob opcional |
| `failure` | evidência associada a falha | manter até revisão humana | acesso privado e export redigido |
| `full_capture` | captura contínua opcional | desativada por padrão | exige orçamento de bytes definido na execução |
| `artifact` | artefatos genéricos | metadados exigem `retention_class` e `access_namespace` | blob limitado a 64 MiB por chamada e orçamento de espaço livre |
| `synthetic` / `test` | fixtures e dados de teste | diretórios temporários de testes; artefatos sintéticos são rotulados | nunca tratar como observação ou treino real |

Frames são indexados por hash, shape, formato, política e `blob_ref`; PG-04 não captura pixel automaticamente. Evento não deve ser descartado silenciosamente. A API não tem fila assíncrona; pressão do escritor bloqueia e/ou retorna erro explícito. O parâmetro de orçamento mínimo padrão é 64 MiB de espaço livre.

## Acesso, export e integridade

Namespace de acesso acompanha blobs; RBAC não está implementado nesta fase, portanto a proteção depende das permissões do usuário/sistema de arquivos local. Exports permanecem sob a raiz privada e redigem caminhos absolutos, identificadores/hash de ROM, snapshots/savestates, pixels e `blob_ref`. O arquivo de export tem manifest com SHA-256; exports com mais de 100.000 eventos são rejeitados explicitamente.

Execute `python scripts/pg04_events.py integrity` antes de arquivar/copiar o store. Falhas, blobs órfãos ou corrupção são reportados sem reparo destrutivo. Backup/restauração automatizados pertencem a fase posterior. Exclusão/expurgo requer procedimento explícito aprovado e evidência de escopo; não existe comando de expurgo PG-04.
