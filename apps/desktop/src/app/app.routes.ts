import { Routes } from '@angular/router';

export const routes: Routes = [
  { path: '', pathMatch: 'full', redirectTo: 'overview' },
  {
    path: 'overview',
    loadComponent: () =>
      import('./features/overview/overview.page').then((module) => module.OverviewPage),
  },
  {
    path: 'gameplay',
    loadComponent: () =>
      import('./features/gameplay/gameplay.page').then((module) => module.GameplayPage),
  },
  {
    path: 'vision',
    loadComponent: () =>
      import('./features/empty-feature.page').then((module) => module.EmptyFeaturePage),
    data: { titleKey: 'nav.vision' },
  },
  {
    path: 'atlas',
    loadComponent: () =>
      import('./features/empty-feature.page').then((module) => module.EmptyFeaturePage),
    data: { titleKey: 'nav.atlas' },
  },
  {
    path: 'knowledge',
    loadComponent: () =>
      import('./features/empty-feature.page').then((module) => module.EmptyFeaturePage),
    data: { titleKey: 'nav.knowledge' },
  },
  {
    path: 'experiments',
    loadComponent: () =>
      import('./features/empty-feature.page').then((module) => module.EmptyFeaturePage),
    data: { titleKey: 'nav.experiments' },
  },
  {
    path: 'training',
    loadComponent: () =>
      import('./features/empty-feature.page').then((module) => module.EmptyFeaturePage),
    data: { titleKey: 'nav.training' },
  },
  {
    path: 'replays',
    loadComponent: () =>
      import('./features/empty-feature.page').then((module) => module.EmptyFeaturePage),
    data: { titleKey: 'nav.replays' },
  },
  {
    path: 'logs',
    loadComponent: () => import('./features/logs/logs.page').then((module) => module.LogsPage),
  },
  {
    path: 'settings',
    loadComponent: () =>
      import('./features/settings/settings.page').then((module) => module.SettingsPage),
  },
  { path: '**', redirectTo: 'overview' },
];
