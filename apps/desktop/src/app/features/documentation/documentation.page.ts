import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { ActivatedRoute } from '@angular/router';
import { DocumentCatalog, ProjectDocument, isDocumentCatalog } from './documentation.model';
import { I18nService } from '../../core/services/i18n.service';

const PAGE_SIZE = 10;
type Scope = 'all' | 'atlas' | 'experiments' | 'replays';

@Component({
  selector: 'pg-documentation-page',
  templateUrl: './documentation.page.html',
  styleUrl: './documentation.page.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class DocumentationPage {
  readonly i18n = inject(I18nService);
  readonly scope = (inject(ActivatedRoute).snapshot.data['scope'] ?? 'all') as Scope;
  readonly catalog = signal<DocumentCatalog | null>(null);
  readonly loading = signal(true);
  readonly error = signal(false);
  readonly query = signal('');
  readonly category = signal('all');
  readonly page = signal(0);
  readonly selectedId = signal('');

  readonly scopedDocuments = computed(() => {
    const documents = this.catalog()?.documents ?? [];
    if (this.scope === 'atlas')
      return documents.filter(
        (doc) => doc.namespace === 'reference_atlas' || doc.namespace === 'observed_atlas',
      );
    if (this.scope === 'experiments')
      return documents.filter((doc) =>
        ['causal', 'multiverse', 'battles', 'campaigns', 'scientist'].includes(doc.category),
      );
    if (this.scope === 'replays')
      return documents.filter(
        (doc) =>
          doc.phase === 'PG-03' ||
          doc.category === 'sessions' ||
          doc.path.includes('replay') ||
          doc.path.includes('run-card'),
      );
    return documents;
  });

  readonly categories = computed(() => [
    'all',
    ...new Set(this.scopedDocuments().map((doc) => doc.category)),
  ]);
  readonly filtered = computed(() => {
    const query = this.query().trim().toLocaleLowerCase();
    return this.scopedDocuments().filter((doc) => {
      const categoryMatch = this.category() === 'all' || doc.category === this.category();
      const queryMatch =
        !query || `${doc.title}\n${doc.path}\n${doc.content}`.toLocaleLowerCase().includes(query);
      return categoryMatch && queryMatch;
    });
  });
  readonly pageCount = computed(() => Math.max(1, Math.ceil(this.filtered().length / PAGE_SIZE)));
  readonly visibleDocuments = computed(() =>
    this.filtered().slice(this.page() * PAGE_SIZE, (this.page() + 1) * PAGE_SIZE),
  );
  readonly referenceDocuments = computed(() =>
    this.visibleDocuments().filter((doc) => doc.namespace === 'reference_atlas'),
  );
  readonly observedDocuments = computed(() =>
    this.visibleDocuments().filter((doc) => doc.namespace === 'observed_atlas'),
  );
  readonly selected = computed<ProjectDocument | null>(() => {
    const docs = this.catalog()?.documents ?? [];
    return docs.find((doc) => doc.id === this.selectedId()) ?? null;
  });
  readonly unresolvedReferenceCount = computed(() => {
    const docs = new Set((this.catalog()?.documents ?? []).map((doc) => doc.id));
    return (this.catalog()?.documents ?? []).reduce(
      (total, doc) => total + doc.references.filter((ref) => !docs.has(ref.target_id)).length,
      0,
    );
  });

  constructor() {
    void this.loadCatalog();
  }

  async loadCatalog(): Promise<void> {
    this.loading.set(true);
    this.error.set(false);
    try {
      const response = await fetch('/docs/catalog.json', { cache: 'no-cache' });
      if (!response.ok) throw new Error('catalog request failed');
      const value: unknown = await response.json();
      if (!isDocumentCatalog(value)) throw new Error('catalog contract invalid');
      this.catalog.set(value);
      this.selectFirstVisible();
    } catch {
      this.catalog.set(null);
      this.error.set(true);
    } finally {
      this.loading.set(false);
    }
  }

  setQuery(value: string): void {
    this.query.set(value);
    this.page.set(0);
    this.selectFirstVisible();
  }

  setCategory(value: string): void {
    this.category.set(value);
    this.page.set(0);
    this.selectFirstVisible();
  }

  changePage(delta: number): void {
    this.page.set(Math.max(0, Math.min(this.pageCount() - 1, this.page() + delta)));
    this.selectFirstVisible();
  }

  select(documentId: string): void {
    this.selectedId.set(documentId);
  }

  openReference(targetId: string): void {
    if (!this.catalog()?.documents.some((doc) => doc.id === targetId)) return;
    const index = this.filtered().findIndex((doc) => doc.id === targetId);
    if (index >= 0) {
      this.page.set(Math.floor(index / PAGE_SIZE));
      this.selectedId.set(targetId);
      return;
    }
    this.category.set('all');
    this.query.set('');
    const allScoped = this.scopedDocuments();
    const scopedIndex = allScoped.findIndex((doc) => doc.id === targetId);
    if (scopedIndex >= 0) {
      this.page.set(Math.floor(scopedIndex / PAGE_SIZE));
      this.selectedId.set(targetId);
    } else {
      this.selectedId.set(targetId);
    }
  }

  exportIndex(): void {
    const visible = this.filtered().map((doc) => ({
      id: doc.id,
      title: doc.title,
      category: doc.category,
      namespace: doc.namespace,
      phase: doc.phase,
      status: doc.status,
      sha256: doc.sha256,
      references: doc.references,
    }));
    const payload = JSON.stringify(
      {
        schema_version: 'pg29-document-index-v1',
        exported_at_utc: new Date().toISOString(),
        redaction: 'metadata_only_no_document_content_or_private_artifacts',
        documents: visible,
      },
      null,
      2,
    );
    const url = URL.createObjectURL(new Blob([payload], { type: 'application/json' }));
    const anchor = document.createElement('a');
    anchor.href = url;
    anchor.download = 'pokegenesis-document-index.json';
    document.body.append(anchor);
    anchor.click();
    anchor.remove();
    globalThis.setTimeout(() => URL.revokeObjectURL(url), 0);
  }

  statusLabel(status: string | null): string {
    return status ? this.i18n.t(`docs.status.${status}`) : this.i18n.t('docs.status.unknown');
  }

  namespaceLabel(namespace: string): string {
    return this.i18n.t(`docs.namespace.${namespace}`);
  }

  private selectFirstVisible(): void {
    const current = this.selectedId();
    if (this.visibleDocuments().some((doc) => doc.id === current)) return;
    this.selectedId.set(this.visibleDocuments()[0]?.id ?? '');
  }
}
