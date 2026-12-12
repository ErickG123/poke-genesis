import { TestBed } from '@angular/core/testing';
import { provideRouter, Router } from '@angular/router';
import { vi } from 'vitest';
import { App } from './app.component';

describe('App', () => {
  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [App],
      providers: [provideRouter([])],
    }).compileComponents();
  });

  it('renders the local PokéGenesis shell and accessible navigation', async () => {
    const fixture = TestBed.createComponent(App);
    await fixture.whenStable();
    fixture.detectChanges();
    const compiled = fixture.nativeElement as HTMLElement;
    expect(compiled.querySelector('.brand strong')?.textContent).toContain('PokéGenesis');
    expect(compiled.querySelectorAll('.nav-link').length).toBe(10);
    expect(compiled.querySelector('.skip-link')).toBeTruthy();
    expect(compiled.querySelector('#main-content')).toBeTruthy();
  });

  it('maps Ctrl+Shift+2 to gameplay and ignores editing fields', async () => {
    const fixture = TestBed.createComponent(App);
    const router = TestBed.inject(Router);
    const navigation = vi.spyOn(router, 'navigateByUrl').mockResolvedValue(true);
    fixture.componentInstance.onShortcut(
      new KeyboardEvent('keydown', { key: '2', ctrlKey: true, shiftKey: true }),
    );
    expect(navigation).toHaveBeenCalledWith('/gameplay');
    const input = document.createElement('input');
    const editingEvent = new KeyboardEvent('keydown', { key: '2', ctrlKey: true, shiftKey: true });
    Object.defineProperty(editingEvent, 'target', { value: input });
    fixture.componentInstance.onShortcut(editingEvent);
    expect(navigation).toHaveBeenCalledTimes(1);
  });
});
