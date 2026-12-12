# Dataset card — [dataset_id]

- Version: 1
- Status: template; no dataset or game frames are included
- License/access: unknown / private-local until explicitly resolved
- Source/ROM variant: unknown; do not infer from header or filename
- Pipeline and transforms: record software version and each lossless transform
- Labels: manual/visual/oracle separated; annotator, confidence and review required
- Split: stable group hash over session/checkpoint/variant; neighboring frames stay together
- Dedup: exact SHA-256 and dHash64 Hamming threshold must be recorded
- Known gaps/errors: fill from executed validation, never simulate counts
- Retention/export: `.local/datasets/`; local-only COCO/YOLO; no raw game image in Git
