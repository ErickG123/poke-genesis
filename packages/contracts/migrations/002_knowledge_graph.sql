CREATE TABLE knowledge_nodes (
    node_id TEXT PRIMARY KEY REFERENCES record_ids(record_id),
    entity_type TEXT NOT NULL CHECK (entity_type IN (
        'observation','claim','hypothesis','evidence_link','experiment','rule_revision',
        'prediction','contradiction','skill','concept','belief'
    )),
    variant_id TEXT NOT NULL,
    context_id TEXT NOT NULL,
    created_at_utc TEXT NOT NULL
);

CREATE TABLE knowledge_edges (
    edge_id TEXT PRIMARY KEY,
    link_record_id TEXT NOT NULL REFERENCES record_ids(record_id),
    link_version INTEGER NOT NULL CHECK (link_version > 0),
    ordinal INTEGER NOT NULL CHECK (ordinal >= 0),
    source_id TEXT NOT NULL REFERENCES knowledge_nodes(node_id),
    source_version INTEGER NOT NULL CHECK (source_version > 0),
    target_ref TEXT NOT NULL,
    target_node_id TEXT REFERENCES knowledge_nodes(node_id),
    relation TEXT NOT NULL CHECK (relation IN (
        'supports','refutes','inconclusive','relates_to','contradicts','revises',
        'derived_from','predicts','observed_in','alias_of','split_from','merged_from'
    )),
    context_id TEXT NOT NULL,
    created_at_utc TEXT NOT NULL,
    UNIQUE(link_record_id, link_version, ordinal),
    FOREIGN KEY(link_record_id, link_version)
        REFERENCES record_versions(record_id, version),
    FOREIGN KEY(source_id, source_version)
        REFERENCES record_versions(record_id, version)
);

CREATE INDEX knowledge_nodes_type_variant_context_idx
    ON knowledge_nodes(entity_type, variant_id, context_id, node_id);
CREATE INDEX knowledge_edges_source_relation_idx
    ON knowledge_edges(source_id, relation, created_at_utc, edge_id);
CREATE INDEX knowledge_edges_target_node_relation_idx
    ON knowledge_edges(target_node_id, relation, edge_id);
CREATE INDEX knowledge_edges_target_ref_idx
    ON knowledge_edges(target_ref, relation);

CREATE TRIGGER knowledge_nodes_no_update BEFORE UPDATE ON knowledge_nodes
BEGIN SELECT RAISE(ABORT, 'knowledge_nodes is append-only'); END;
CREATE TRIGGER knowledge_nodes_no_delete BEFORE DELETE ON knowledge_nodes
BEGIN SELECT RAISE(ABORT, 'knowledge_nodes is append-only'); END;
CREATE TRIGGER knowledge_edges_no_update BEFORE UPDATE ON knowledge_edges
BEGIN SELECT RAISE(ABORT, 'knowledge_edges is append-only'); END;
CREATE TRIGGER knowledge_edges_no_delete BEFORE DELETE ON knowledge_edges
BEGIN SELECT RAISE(ABORT, 'knowledge_edges is append-only'); END;
