# PG-18 — timeline real de memória científica

Run local: `run-pg18-vision-observation-20261212`; modo `VISION_ONLY`; `simulated=false`; emulador mGBA 0.10.5. Capturas e hashes completos constam no manifest privado `.local/runs/run-pg18-vision-observation-20261212/real-observation-manifest.json`.

| Seq | Record | Versão | Relação/evidência | Estado |
|---:|---|---:|---|---|
| 2 | Observation `kg-431abd29ff707fc9e6acad4a8d87878abd591028` | 1 | screenshot de título, prefix SHA `0412fe685b984df9` | Observado: logo FireRed, Charizard, PRESS START |
| 3 | Claim `kg-539feaff7dcdffb54f8851dac802265038cc9c45` | 1 | evidencia elementos visuais | Proposta de anotação |
| 4 | EvidenceLink `kg-672619cebf1e14ca40ee85a4e0e26351ff3fcf1a` | 1 | `supports` claim → screenshot | Revisão visual manual |
| 5 | Hypothesis `kg-078cd4d95049a932b2f3a505098d361879074d10` | 1 | hipótese de transição por tecla pretendida como Start | Testing |
| 6 | Experiment `kg-955a5f16fc50767150007f759700c23678307cda` | 1 | Return manual uma vez; screenshot ainda no título | Inconclusive |
| 7 | EvidenceLink `kg-4c2d85784f3121f9b00f547e1ff04898ce803195` | 1 | `inconclusive` hypothesis → screenshot pós-ação | Qualidade baixa, input não instrumentado |
| 8 | RuleRevision `kg-9f96f70df39987b7369a609a1e64c34995327b9f` | 1 | regra provisória baseada no experimento | Inconclusive |
| 9 | Hypothesis | 2 | edge `derived_from` → Observation | Inconclusive; relação explícita adicionada |
| 10 | Experiment | 2 | edge `derived_from` → Hypothesis | Inconclusive; relação explícita adicionada |
| 11 | RuleRevision | 2 | edge `derived_from` → Experiment | Inconclusive; revisão append-only |
| 12 | Hypothesis | 3 | edge `derived_from` → Observation | Statement refinado: Return foi pretendido como Start, mapping/input não confirmado |

O store reporta 7 nós, 11 versões, 12 eventos e 7 arestas. Versões anteriores são preservadas. A regra diz apenas que a transição não está validada neste experimento; não afirma comportamento verdadeiro da mecânica.
