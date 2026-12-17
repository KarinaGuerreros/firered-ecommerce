import { expect, test, type Page } from '@playwright/test';
import { join } from 'node:path';

async function registrar(page: Page) {
  await page.goto('/');
  await page.getByRole('link', { name: 'Ver Casaca Alba' }).click();
  await page.getByLabel('Variante').selectOption('1');
  await expect(page.getByText('1 unidad disponible')).toBeVisible();
  await page.getByRole('button', { name: 'Añadir al carrito' }).click();
  await page.getByRole('link', { name: 'Ver carrito' }).click();
  await page.getByRole('button', { name: 'Registrar pedido' }).click();
  await expect(page.getByText('Pendiente de pago ficticio')).toBeVisible();
}

test('dos sesiones compran la última unidad y la segunda ve la incidencia', async ({ browser }) => {
  const primero = await browser.newContext({ viewport: { width: 1440, height: 1020 } });
  const segundo = await browser.newContext();
  try {
    const a = await primero.newPage();
    const b = await segundo.newPage();
    await a.goto('/');
    await expect(a.getByRole('link', { name: 'Ver Cuaderno Bruma' })).toBeVisible();
    if (process.env.FIRERED_SAMPLE_CAPTURAS) {
      await a.screenshot({ path: join(process.env.FIRERED_SAMPLE_CAPTURAS, 'catalogo.png'), fullPage: true });
    }
    await Promise.all([registrar(a), registrar(b)]);
    await a.getByRole('button', { name: 'Confirmar pago ficticio' }).click();
    await expect(a.getByText('Pago ficticio confirmado')).toBeVisible();
    await b.getByRole('button', { name: 'Confirmar pago ficticio' }).click();
    await expect(b.getByText('Pago ficticio recibido sin stock', { exact: true })).toBeVisible();
    await a.reload();
    await expect(a.getByText('Pago ficticio confirmado')).toBeVisible();
    if (process.env.FIRERED_SAMPLE_CAPTURAS) {
      await a.screenshot({ path: join(process.env.FIRERED_SAMPLE_CAPTURAS, 'reserva.png') });
      await b.setViewportSize({ width: 1440, height: 850 });
      await b.screenshot({ path: join(process.env.FIRERED_SAMPLE_CAPTURAS, 'incidencia.png') });
    }
    await a.setViewportSize({ width: 390, height: 844 });
    await a.getByRole('link', { name: 'Catálogo', exact: true }).click();
    await expect(a.getByRole('heading', { name: 'La colección' })).toBeVisible();
    expect(await a.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  } finally {
    await primero.close();
    await segundo.close();
  }
});
