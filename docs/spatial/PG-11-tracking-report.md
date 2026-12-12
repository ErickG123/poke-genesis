# Relatório do baseline de tracking PG-11

- **Engine:** código Python local `pg11-spatial-v1`; nenhuma dependência externa.
- **Frames reais processados:** 0.
- **Métricas FireRed:** indisponíveis.
- **Smoke sintético:** patches RGB8 repetidos e tradução artificial de pixels para testar detector de grid e camera-shift; resultados e logs sob `.local/runs/run-pg11-validation-20261212/`.
- **Matriz/ground truth:** nenhuma verdade de mapa ou colisão foi gerada. Testes incluem ambiguidade por cena plana, competição de tracking e separação do deslocamento de câmera.
- **Próximo gate:** capturar frames reais conhecidos por IDs, obter anotações humanas independentes para bbox/track e validar manualmente scroll vs avatar em múltiplos frames, fade, interiores, animações e movimentos bloqueados. Só depois medir erro/coverage real.
