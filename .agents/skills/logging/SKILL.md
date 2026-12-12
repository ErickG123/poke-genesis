# Protocolo de logs e evidências

- Use IDs opacos, UTC ISO-8601, monotonic clock para duração, schema versionado e relações sem órfãos.
- Registre falhas, abortos, retomadas, ações humanas, eventos observados/inferidos/privilegiados e perdas de frames.
- Metadados em store transacional; blobs content-addressed e privados. Relatórios numéricos devem vir de consultas determinísticas.
- Redija caminhos pessoais e segredos fora do armazenamento privado local. Não envie evidência a serviços externos.
