import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { vi } from 'vitest';
import { DocumentationPage } from './documentation.page';

const catalog = {
  schema_version: '1.0.0',
  generated_at_utc: '2026-12-13T00:00:00Z',
  source_root: 'docs/',
  document_count: 2,
  catalog_sha256: 'a'.repeat(64),
  documents: [
    {
      id: 'game/reference-atlas.md',
      path: 'game/reference-atlas.md',
      title: 'Reference Atlas',
      category: 'game',
      namespace: 'reference_atlas',
      phase: null,
      status: null,
      sha256: 'b'.repeat(64),
      content: '# Reference Atlas\nCurated source facts.',
      references: [{ label: 'Coverage', target_id: 'game/cobertura.md' }],
    },
    {
      id: 'game/cobertura.md',
      path: 'game/cobertura.md',
      title: 'Observed Coverage',
      category: 'game',
      namespace: 'observed_atlas',
      phase: null,
      status: null,
      sha256: 'c'.repeat(64),
      content: '# Observed Coverage\nUnknown denominator.',
      references: [],
    },
  ],
};

describe('DocumentationPage', () => {
  beforeEach(async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true, json: async () => catalog }));
    await TestBed.configureTestingModule({
      imports: [DocumentationPage],
      providers: [provideRouter([])],
    }).compileComponents();
  });

  afterEach(() => vi.unstubAllGlobals());

  it('loads the local catalog, displays provenance, and follows an internal reference', async () => {
    const fixture = TestBed.createComponent(DocumentationPage);
    await fixture.whenStable();
    fixture.detectChanges();
    expect(fixture.componentInstance.catalog()?.document_count).toBe(2);
    expect(fixture.nativeElement.textContent).toContain('Reference Atlas');
    expect(fixture.nativeElement.textContent).toContain('Referência curada');
    const link = fixture.nativeElement.querySelector('.references button') as HTMLButtonElement;
    link.click();
    fixture.detectChanges();
    expect(fixture.componentInstance.selectedId()).toBe('game/cobertura.md');
    fixture.destroy();
  });

  it('rejects an invalid catalog instead of rendering unvalidated content', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({ ok: true, json: async () => ({ documents: [] }) }),
    );
    const fixture = TestBed.createComponent(DocumentationPage);
    await fixture.whenStable();
    fixture.detectChanges();
    expect(fixture.componentInstance.error()).toBe(true);
    expect(fixture.nativeElement.querySelector('[role="alert"]')).not.toBeNull();
    fixture.destroy();
  });
});
