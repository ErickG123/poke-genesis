import { TestBed } from '@angular/core/testing';
import { GenerationsPage } from './generations.page';

const baseExport = {
  schema_version: 'pg27-view-v1',
  access_mode: 'VISION_ONLY',
  privacy: 'local_file_only_no_upload',
  generations: [
    {
      generation_id: 'generation-child',
      parent_ids: ['generation-parent'],
      source_refs: [],
      role: 'scientist',
      model_id: 'qwen-local',
      inheritance: ['structured'],
      status: 'completed',
      access_mode: 'VISION_ONLY',
      inherited_claims: [
        {
          claim_id: 'claim-uncertain',
          version: 2,
          statement: 'A title input may produce a transition.',
          status: 'inconclusive',
          context_id: 'title',
          namespace: 'agent_knowledge',
          evidence_refs: ['evidence-source'],
          decision: 'defer',
          decision_reason: 'Keep the source uncertainty.',
          representation: 'structured',
        },
      ],
    },
    {
      generation_id: 'generation-parent',
      parent_ids: [],
      source_refs: [],
      role: 'teacher',
      model_id: 'qwen-local',
      inheritance: ['none'],
      status: 'completed',
      access_mode: 'VISION_ONLY',
      inherited_claims: [],
    },
  ],
  events: [
    {
      sequence: 1,
      event_hash: 'a'.repeat(64),
      event_type: 'agent_message',
      created_at_utc: '2026-12-13T12:00:00Z',
      payload: {
        message: {
          role: 'critic',
          proposal_kind: 'falsifiable_test',
          body: 'Compare one input with neutral frames.',
        },
      },
    },
    {
      sequence: 2,
      event_hash: 'b'.repeat(64),
      event_type: 'claim_conflict_recorded',
      created_at_utc: '2026-12-13T12:00:01Z',
      payload: {
        resolution: 'unresolved',
        rationale: 'No matched control has been observed.',
        context_id: 'title',
      },
    },
  ],
};

async function importJson(component: GenerationsPage, value: unknown): Promise<void> {
  const input = document.createElement('input');
  const file = new File([JSON.stringify(value)], 'generation-export.json', {
    type: 'application/json',
  });
  Object.defineProperty(file, 'text', { value: async () => JSON.stringify(value) });
  Object.defineProperty(input, 'files', { value: [file] });
  await component.loadExport({ target: input } as unknown as Event);
}

describe('GenerationsPage', () => {
  beforeEach(async () => {
    await TestBed.configureTestingModule({ imports: [GenerationsPage] }).compileComponents();
  });

  it('imports a local export and displays lineage, inherited uncertainty, and conflict state', async () => {
    const fixture = TestBed.createComponent(GenerationsPage);
    await importJson(fixture.componentInstance, baseExport);
    fixture.detectChanges();

    expect(fixture.componentInstance.generationCount()).toBe(2);
    expect(fixture.nativeElement.textContent).toContain('generation-child');
    expect(
      fixture.nativeElement.querySelector('a[href="#generation-generation-parent"]'),
    ).not.toBeNull();
    expect(fixture.nativeElement.textContent).toContain('inconclusive');
    expect(fixture.nativeElement.textContent).toContain('Compare one input with neutral frames.');
    expect(fixture.nativeElement.textContent).toContain('No matched control has been observed.');
    fixture.destroy();
  });

  it('rejects an export containing a privileged mode', async () => {
    const fixture = TestBed.createComponent(GenerationsPage);
    await importJson(fixture.componentInstance, { ...baseExport, access_mode: 'ORACLE_ANALYSIS' });
    expect(fixture.componentInstance.view()).toBeNull();
    expect(fixture.componentInstance.error()).not.toBe('');
    fixture.destroy();
  });

  it('rejects duplicate generation ids and malformed events', async () => {
    const fixture = TestBed.createComponent(GenerationsPage);
    const duplicated = {
      ...baseExport,
      generations: [...baseExport.generations, baseExport.generations[0]],
    };
    await importJson(fixture.componentInstance, duplicated);
    expect(fixture.componentInstance.view()).toBeNull();
    await importJson(fixture.componentInstance, {
      ...baseExport,
      events: [{ event_type: 8, payload: null }],
    });
    expect(fixture.componentInstance.view()).toBeNull();
    fixture.destroy();
  });

  it('rejects lineage exports with a missing parent', async () => {
    const fixture = TestBed.createComponent(GenerationsPage);
    const orphaned = { ...baseExport, generations: [baseExport.generations[0]] };
    await importJson(fixture.componentInstance, orphaned);
    expect(fixture.componentInstance.view()).toBeNull();
    expect(fixture.componentInstance.error()).not.toBe('');
    fixture.destroy();
  });
});
