# Dataset card PG-11 — observações espaciais

- **Dataset FireRed:** inexistente nesta fase; 0 capturas reais/labels selecionadas.
- **Validation/test real:** não disponível; denominadores permanecem unknown.
- **Fixtures:** testes e smoke usam imagens RGB8 fabricadas no momento e marcadas `simulated=true`. Elas ficam em `.local/runs/run-pg11-validation-20261212/` e nunca entram no namespace `observed`.
- **Labels:** detecções recebem `unknown`; appearance hash não equivale a NPC/item/porta/obstáculo/terreno. Colisão aparece como hipótese experimental com IDs e evidence refs, não como rótulo de ground truth.
- **Split e leakage:** avaliação aceita somente `validation`/`test`; IDs de treino informados devem ser disjuntos. Origem efetiva da anotação permanece caller supplied e está declarada no resultado.
- **Acesso/licença:** dados e PNGs de jogo futuros ficam privados, com licença declarada no dataset privado. Nenhum asset FireRed foi exportado nesta fase.
- **Modelo:** nenhum modelo treinado ou detector semântico foi criado.
