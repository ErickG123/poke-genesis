export interface InheritedClaimView {
  claim_id: string;
  version: number;
  statement: string;
  status: string;
  context_id: string;
  namespace: string;
  evidence_refs: string[];
  decision: string;
  decision_reason: string;
  representation: string;
}

export interface GenerationSourceRefView {
  source_kind: string;
  run_id: string;
  record_id: string;
  version: number;
  namespace: string;
}

export interface GenerationManifestView {
  generation_id: string;
  parent_ids: string[];
  source_refs: GenerationSourceRefView[];
  role: string;
  model_id: string;
  inheritance: string[];
  inherited_claims: InheritedClaimView[];
  status: string;
  access_mode: string;
}

export interface GenerationEventView {
  event_type: string;
  payload: Record<string, unknown>;
  sequence: number;
  created_at_utc: string;
  event_hash: string;
}

export interface GenerationViewExport {
  schema_version: 'pg27-view-v1';
  access_mode: 'VISION_ONLY';
  generations: GenerationManifestView[];
  events: GenerationEventView[];
  privacy: 'local_file_only_no_upload';
}
