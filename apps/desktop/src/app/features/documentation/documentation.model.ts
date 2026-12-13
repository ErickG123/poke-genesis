export interface DocumentReference {
  label: string;
  target_id: string;
}

export interface ProjectDocument {
  id: string;
  path: string;
  title: string;
  category: string;
  namespace: string;
  phase: string | null;
  status: string | null;
  sha256: string;
  content: string;
  references: DocumentReference[];
}

export interface DocumentCatalog {
  schema_version: string;
  generated_at_utc: string;
  source_root: string;
  document_count: number;
  catalog_sha256: string;
  documents: ProjectDocument[];
}

export function isDocumentCatalog(value: unknown): value is DocumentCatalog {
  if (!value || typeof value !== 'object') return false;
  const catalog = value as Record<string, unknown>;
  if (
    catalog['schema_version'] !== '1.0.0' ||
    !Array.isArray(catalog['documents']) ||
    !Number.isInteger(catalog['document_count']) ||
    catalog['document_count'] !== catalog['documents'].length ||
    typeof catalog['catalog_sha256'] !== 'string'
  )
    return false;
  return catalog['documents'].every((entry: unknown) => {
    if (!entry || typeof entry !== 'object') return false;
    const doc = entry as Record<string, unknown>;
    return (
      typeof doc['id'] === 'string' &&
      doc['id'] === doc['path'] &&
      typeof doc['title'] === 'string' &&
      typeof doc['content'] === 'string' &&
      typeof doc['namespace'] === 'string' &&
      typeof doc['sha256'] === 'string' &&
      Array.isArray(doc['references']) &&
      doc['references'].every(
        (ref: unknown) =>
          !!ref &&
          typeof ref === 'object' &&
          typeof (ref as Record<string, unknown>)['label'] === 'string' &&
          typeof (ref as Record<string, unknown>)['target_id'] === 'string',
      )
    );
  });
}
