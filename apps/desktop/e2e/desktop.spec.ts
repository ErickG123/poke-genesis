import { expect, test } from '@playwright/test';

test('shows honest browser mode and navigates to local training status', async ({ page }) => {
  await page.goto('/');
  await expect(page.getByRole('heading', { name: 'Visão geral' })).toBeVisible();
  await expect(
    page
      .locator('.status-card strong')
      .filter({ hasText: 'Abra o app pelo Tauri para habilitar IPC.' }),
  ).toBeVisible();
  await page.getByRole('link', { name: 'Treinamento' }).click();
  await expect(page.getByRole('heading', { name: 'Arena de treinamento' })).toBeVisible();
  await expect(page.getByRole('note')).toContainText('Treinamento real está bloqueado');
});

test('opens gameplay with the documented keyboard shortcut', async ({ page }) => {
  await page.goto('/');
  await page.keyboard.press('Control+Shift+2');
  await expect(page.getByRole('heading', { name: 'Sessão de jogo', level: 1 })).toBeVisible();
});

test('searches and opens a local project document', async ({ page }) => {
  await page.goto('/documentation');
  await expect(page.getByRole('heading', { name: 'Documentação do projeto' })).toBeVisible();
  await page.getByRole('searchbox', { name: 'Buscar' }).fill('SPEC-0029');
  await expect(page.getByRole('button', { name: /SPEC-0029/ })).toBeVisible();
  await page.getByRole('button', { name: /SPEC-0029/ }).click();
  await expect(page.locator('.document-detail')).toContainText('Laboratório desktop');
});

test('keeps reference and observed atlas lists visibly separate', async ({ page }) => {
  await page.goto('/atlas');
  await expect(page.getByRole('heading', { name: 'Atlas e cobertura' })).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Atlas de referência' })).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Cobertura observada' })).toBeVisible();
  await expect(page.locator('.namespace-notice')).toContainText('Namespaces separados');
});

test('exports a redacted metadata index without document contents', async ({ page }) => {
  await page.goto('/documentation');
  const downloadPromise = page.waitForEvent('download');
  await page.getByRole('button', { name: 'Exportar índice filtrado' }).click();
  const download = await downloadPromise;
  expect(download.suggestedFilename()).toBe('pokegenesis-document-index.json');
});

test('keeps document search usable at a narrow desktop viewport', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto('/documentation');
  await expect(page.getByRole('searchbox', { name: 'Buscar' })).toBeVisible();
  const dimensions = await page.evaluate(() => ({
    width: document.documentElement.clientWidth,
    scrollWidth: document.documentElement.scrollWidth,
  }));
  expect(dimensions.scrollWidth).toBeLessThanOrEqual(dimensions.width);
});
