# PG-19 análise estatística e decisão

Para resultado binário pré-registrado, o relatório inclui successes/failures/missing por braço, n observado, proporção, intervalo score de Wilson, diferença absoluta de proporções (tratamento menos controle) e intervalo Newcombe-Wilson para a diferença. Não interpreta HP/estado oculto e não estima p-value ou posterior bayesiano.

O tamanho de efeito mínimo prático e a direção (`increase`, `decrease` ou `difference_unknown`) são declarados antes da randomização. Para direção conhecida, `supported` exige que o intervalo ultrapasse o limite mínimo na direção prevista; `refuted` exige que o intervalo descarte esse limite. Para direção desconhecida, `supported` exige intervalo fora de `[-minimum_effect,+minimum_effect]`; `refuted` exige que o intervalo caiba integralmente nessa faixa de equivalência. Nos demais casos é `inconclusive`. Sem randomização executada conforme plano, pré-registro, confounders controlados, sessões separadas, evidência/run refs, amostra, replicações ou limite de dados ausentes, o status é `inconclusive`.

Para família de comparações maior que um, alpha é dividido por Bonferroni antes de construir os intervalos. A implementação não escolhe automaticamente famílias ou comparações, nem substitui revisão do protocolo. Ela retorna `simulated` no artefato e fixtures nunca aumentam cobertura.
