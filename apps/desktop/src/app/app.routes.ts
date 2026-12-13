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
      import('./features/vision/vision-review.page').then((module) => module.VisionReviewPage),
  },
  {
    path: 'atlas',
    loadComponent: () =>
      import('./features/documentation/documentation.page').then(
        (module) => module.DocumentationPage,
      ),
    data: { scope: 'atlas' },
  },
  {
    path: 'knowledge',
    loadComponent: () =>
      import('./features/knowledge/generations.page').then((module) => module.GenerationsPage),
    data: { titleKey: 'nav.knowledge' },
  },
  {
    path: 'experiments',
    loadComponent: () =>
      import('./features/documentation/documentation.page').then(
        (module) => module.DocumentationPage,
      ),
    data: { scope: 'experiments' },
  },
  {
    path: 'training',
    loadComponent: () =>
      import('./features/training/training-arena.page').then((module) => module.TrainingArenaPage),
    data: { titleKey: 'nav.training' },
  },
  {
    path: 'replays',
    loadComponent: () =>
      import('./features/documentation/documentation.page').then(
        (module) => module.DocumentationPage,
      ),
    data: { scope: 'replays' },
  },
  {
    path: 'documentation',
    loadComponent: () =>
      import('./features/documentation/documentation.page').then(
        (module) => module.DocumentationPage,
      ),
    data: { scope: 'all' },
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
