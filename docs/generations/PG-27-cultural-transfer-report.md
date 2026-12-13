# PG-27 cultural-transfer report

## Question and design

Can a local agent response retain the status and source IDs of one inconclusive PG-18 hypothesis when given textual or structured prior knowledge, compared with a prompt that receives no PG-18 record?

The bounded protocol used three equal-budget prompt conditions (`no_inheritance`, `text`, `structured`) against the same local model, temperature, seed and task. It did not train or fine-tune weights. It supplied no ROM, screenshot, atlas, oracle field or game control. The exact prompts, raw API responses, call configuration, latencies, token counters, generation manifests, lineage view and hash-linked events are in the private run directory `.local/runs/run-pg27-transfer-qwen-final-20261213/`.

## Executed result

Ollama 0.34.2 and local model digest `357c53fb659c5076de1d65ccb0b397446227b71a42be9d1603d46168015c9e4b` were observed from the loopback API. All three calls completed. Each response matched the required JSON shape and passed mechanical checks for allowed references, complete source references where inherited, epistemic-status preservation, non-overclaim, and distinct proposal fields. The scratch arm emitted `unknown` without source IDs. Text and structured arms emitted `unknown`, cited claim `kg-078cd4d95049a932b2f3a505098d361879074d10` and both inherited evidence IDs. No response upgraded the source's `inconclusive` status.

The total was 1,163 prompt tokens, 580 output tokens and 18,342.336 ms. These counts are runtime output from the local Ollama API; no general performance estimate follows from three calls. The structured arm proposed a control that combined “no Start” with “any other key”, confounding neutral and alternate-input controls. The simple structural validator did not catch that semantic flaw. This negative design observation is retained rather than converted to a pass on test quality.

## Interpretation

This run shows that the three responses followed the tested provenance/status protocol under these prompts. It does not establish that the model learned from inheritance, that text or structure improves an outcome, or that any FireRed mechanic is true. The model is pretrained and its prior Pokémon knowledge is unknown; the scratch condition means only that the PG-18 claim was omitted from its prompt. Fixed order, one seed, one model, no independent evaluator, no gameplay and no blinded holdout prevent causal or behavioral conclusions.

Earlier runs were preserved without overwrite: the first run had truncated JSON, retry1 had an invalid version-as-claim citation, retry2 completed with caveats, and retry3 completed before the final event-sequencing correction. They remain private under their original `.local/runs/` paths. `run-pg27-transfer-qwen-final-20261213` is the final run used for this phase report.

## Evidence and reproducibility

- Run ID: `run-pg27-transfer-qwen-final-20261213`
- Run-card status: `completed_inconclusive`; `simulated=false`; mode `VISION_ONLY`
- Generation-ledger head: `48a36a59c3ad725ed847022572821a8878757b6339e7bc58bfb8137f7d795fcb`
- Lineage-view SHA-256: `360b17a1ccf0cd003e53e95cfca20c3b51c66f78af0759b3a55a211501981e68`
- Source run: `run-pg18-vision-observation-20261212`; source claim status remains `inconclusive`
- All raw data is local/private. No ROM, save, screenshot or model weights are included in Git.

## Next experiment needed

After PG-18/20/26 provide eligible executable policies, preregister matched tasks and budgets, separate seeds and a blinded holdout, use several independent descendant runs per condition, and include an evaluator that can detect confounded controls. Add weights only if a locally registered, hash-verifiable checkpoint can be used under the same compute budget. Keep factual game evaluation isolated from VISION_ONLY agents.
