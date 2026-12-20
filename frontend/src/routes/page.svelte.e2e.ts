import { expect, test } from '@playwright/test';

test('picks a genre, plays a turn, and shows the timeline and a stat change', async ({ page }) => {
	await page.addInitScript(() => {
		localStorage.setItem('entropi-e2e', '1');
	});
	await page.goto('/');

	await expect(page.getByRole('heading', { name: 'Choose a genre' })).toBeVisible();
	await page.getByRole('button', { name: 'Horror' }).click();

	await expect(page.getByText('A floorboard creaks in the empty house.')).toBeVisible();
	await expect(page.getByText('Hunger: 3 / 10')).toBeVisible();

	await page.locator('input[name="line"]').fill('Look down the hallway');
	await page.getByRole('button', { name: 'button' }).click();

	await expect(page.getByRole('listitem')).toHaveText(
		'You look down the hallway. Dust shifts in the quiet room.'
	);
	await expect(page.getByText('Hunger: 4 / 10')).toBeVisible();
});
