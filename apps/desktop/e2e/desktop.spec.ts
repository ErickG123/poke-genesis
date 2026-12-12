import { expect, test } from '@playwright/test';

test('shows honest browser mode and navigates to empty features', async ({ page }) => {
  await page.goto('/');
  await expect(page.getByRole('heading', { name: 'Visão geral' })).toBeVisible();
  await expect(
    page
      .locator('.status-card strong')
      .filter({ hasText: 'Abra o app pelo Tauri para habilitar IPC.' }),
  ).toBeVisible();
  await page.getByRole('link', { name: 'Treinamento' }).click();
  await expect(page.getByRole('heading', { name: 'Treinamento' })).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Ainda não há dados' })).toBeVisible();
});

test('opens gameplay with the documented keyboard shortcut', async ({ page }) => {
  await page.goto('/');
  await page.keyboard.press('Control+Shift+2');
  await expect(page.getByRole('heading', { name: 'Sessão de jogo', level: 1 })).toBeVisible();
});
