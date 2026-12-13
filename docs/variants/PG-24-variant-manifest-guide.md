# PG-24 variant manifests

Private manifests belong under `.local/variants/PG-24/`, never Git. `scripts/pg24_variants.py fixture` writes only a software protocol fixture marked `simulated=true`, target `none`; it is not a game variant. `split` reads a local secret key file and records a commitment plus private partition mapping. The key is never printed. `check-split` detects manifest alteration.

A real manifest requires opaque `var-<hex>` ID, base hash, patch/build hash, opaque semantic change IDs, split commitment, booleans and references for immutable base, build, boot and playability. These caller-supplied fields are not independent proof; reviewers must inspect the private evidence. Agent view exposes only an opaque variant ID and generic task after verification. The actual build/adaptation workflow is not implemented.
