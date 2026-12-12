# PG-09 data lineage

This document defines the lineage record; no real frame was collected when this template was committed.

| Stage | Required record | Current implementation |
|---|---|---|
| Capture/import | frame_id/index, RGB8 shape, SHA-256, source, simulated flag, run/session/variant group | `FrameObservation`; dataset API requires at least one opaque split group |
| Transform | transform name/version/parameters, ROI and original frame hash | explicit transform list; original RGB bytes remain in content-addressed private blob |
| Label | manual/visual/oracle origin, annotator, confidence, geometry, review state | closed label contract; unknown remains literal `unknown` |
| Dedup | exact hash, dHash64, Hamming threshold and duplicate decision | manifest stores algorithm/threshold/hash and returns exact or near candidate without deleting source |
| Split | session/checkpoint/variant group IDs, stable seed and assigned split | shared groups map to one split; conflicting joins are rejected |
| Export | dataset version, local output, format, license/access and split mapping | local-only COCO/YOLO methods; export refuses existing or external destination |

Synthetic fixtures and metrics from unit tests are not game observations. Oracle labels require an external post-episode authorized workflow; PG-08 currently has no supported production fields.
