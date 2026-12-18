const { test, expect } = require('@playwright/test');
const fs = require('node:fs');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const repo = path.resolve(__dirname, '../../../..');
const workbook = path.join(repo, 'course', 'website');
const origin = 'http://127.0.0.1:18374/training/';
const chapterIds = fs.readdirSync(path.join(workbook, 'chapters')).map(name => path.parse(name).name).sort();
const slidesOf = id => [...fs.readFileSync(path.join(workbook, 'chapters', `${id}.html`), 'utf8').matchAll(/<article class="slide" id="([^"]+)"/g)].map(match => match[1]);
const visibleSlide = page => page.locator('article.slide:visible');
const firstResult = page => page.locator('[data-search-results] > .chapter-tile').first();

async function openChapter(page, id, hash = '', lang = '') {
  await page.goto(origin + `${lang}chapters/${id}.html${hash}`);
  if (id !== 'ch01') await page.locator('dialog.prerequisites button').click();
}

test('home: sticky header with tier menu, one tile per row, prerequisites and resources', async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 720 });
  await page.goto(origin + 'index.html');
  await expect(page.locator('.tiers .tier-block')).toHaveCount(3);
  const tiles = page.locator('.tiers .chapter-tile');
  await expect(tiles).toHaveCount(42);
  await expect(page.locator('.tiers .chapter-tile .context-pill')).toHaveCount(42);
  const [first, second] = [await tiles.nth(0).boundingBox(), await tiles.nth(1).boundingBox()];
  expect(second.y).toBeGreaterThanOrEqual(first.y + first.height);
  expect(Math.abs(second.x - first.x)).toBeLessThan(1);

  const prerequisite = page.locator('[data-chapter="ch08"] .tile-prereq a').first();
  await expect(prerequisite).toHaveAttribute('target', '_blank');
  await expect(prerequisite).toHaveAttribute('rel', /noopener/);
  await expect(prerequisite.locator('.chapter-number')).toHaveText(/^[1-9]\d?$/);
  await expect(page.locator('[data-chapter="ch01"] .prereq-none')).toHaveText('none');
  await expect(page.getByText('Understand it.')).toHaveCount(0);

  const resources = page.locator('#resources .resource-card');
  expect(await resources.count()).toBeGreaterThanOrEqual(6);
  for (const link of await page.locator('#resources a[href^="https://"]').all()) await expect(link).toHaveAttribute('target', '_blank');

  await page.evaluate(() => scrollTo(0, 3000));
  await expect.poll(() => page.evaluate(() => scrollY)).toBeGreaterThan(500);
  expect((await page.locator('.site-header').boundingBox()).y).toBe(0);
  await expect(page.locator('.tier-nav a')).toHaveText(['T1 Essentials', 'T2 Developer', 'T3 Expert']);
});

test('home: tile hover lifts the tile and lights its title bar', async ({ page }) => {
  await page.goto(origin + 'index.html');
  const tile = page.locator('.tiers .chapter-tile').nth(4);
  const bar = () => tile.locator('.tile-title').evaluate(element => getComputedStyle(element, '::before').boxShadow);
  expect(await bar()).toBe('none');
  await tile.hover();
  await expect(tile).toHaveCSS('transform', 'matrix(1, 0, 0, 1, 0, -2)');
  await expect.poll(bar).not.toBe('none');
});

test('home: tiers collapse, persist across reload and reopen from the header menu', async ({ page }) => {
  await page.goto(origin + 'index.html');
  const toggle = n => page.locator(`#tier-${n} .block-toggle`);
  await toggle(2).click();
  await toggle(3).click();
  await expect(page.locator('#tier-2-list')).toBeHidden();
  await page.reload();
  await expect(toggle(2)).toHaveAttribute('aria-expanded', 'false');
  await expect(page.locator('#tier-3-list')).toBeHidden();
  await expect(page.locator('#tier-1-list')).toBeVisible();
  await page.locator('.tier-nav a', { hasText: 'T3' }).click();
  await expect(page.locator('#tier-3-list')).toBeVisible();
  await expect(page.locator('#tier-3 .block-heading')).toBeInViewport();
  await page.getByRole('button', { name: 'Collapse all' }).click();
  await expect(page.locator('.tiers .chapter-list:visible')).toHaveCount(0);
  await page.getByRole('button', { name: 'Expand all' }).click();
  await expect(page.locator('.tiers .chapter-list:visible')).toHaveCount(3);
  await page.goto(origin + 'chapters/ch01.html');
  await expect(page.locator('.tier-nav a[aria-current]')).toHaveText('T1 Essentials');
  await page.locator('.tier-nav a', { hasText: 'T2' }).click();
  await expect(page).toHaveURL(/index\.html#tier-2$/);
  await expect(page.locator('#tier-2 .block-heading')).toBeInViewport();
});

test('search ranks chapter metadata, highlights matches and restores from the URL', async ({ page }) => {
  await page.goto(origin + 'index.html');
  const input = page.getByRole('searchbox');
  const status = page.locator('[data-search-status]');
  await input.fill('entitlements');
  await expect(firstResult(page)).toHaveAttribute('data-chapter', 'ch05');
  await expect(firstResult(page).locator('mark').first()).toBeVisible();
  await expect(status).toContainText('entitlements');
  await expect(page.locator('.tiers')).toBeHidden();
  await expect(page).toHaveURL(/\?q=entitlements/);
  await input.fill('mqtt');
  await expect(firstResult(page)).toHaveAttribute('data-chapter', 'ch37');
  const order = () => page.locator('[data-search-results] > .chapter-tile').evaluateAll(items => items.map(item => item.dataset.chapter));
  await input.fill('OPC UA');
  const spaced = await order();
  await input.fill('opc-ua');
  await expect.poll(order).toEqual(spaced);
  expect(spaced.length).toBeGreaterThan(0);
  await input.fill('<img src=x onerror=alert(1)>');
  await expect(status).toContainText('No chapter matches');
  await expect(page.locator('main img')).toHaveCount(0);
  await page.getByRole('button', { name: 'Clear filters' }).click();
  await expect(page.locator('.tiers')).toBeVisible();
  await expect(page.locator('mark')).toHaveCount(0);
  await expect(page).not.toHaveURL(/\?q=/);

  const tileTags = page.locator('[data-chapter="ch37"] .tag-list').first();
  await expect(tileTags).toBeHidden();
  await page.getByRole('button', { name: 'Show tags' }).click();
  await expect(tileTags).toBeVisible();
  await page.getByRole('button', { name: 'Hide tags' }).click();
  await expect(tileTags).toBeHidden();
  const chip = name => page.locator(`.chip[data-tag="${name}"]`);
  await expect(page.locator('.chip')).toHaveCount(23);
  for (const name of ['FTOptix PRO license', 'Entitlements', 'Alarms', 'Database']) await expect(chip(name)).toBeVisible();
  await chip('MQTT').click();
  await expect(chip('MQTT')).toHaveAttribute('aria-pressed', 'true');
  await expect(input).toHaveValue('');
  await expect(page).toHaveURL(/\?tag=MQTT$/);
  const tagged = await order();
  expect(tagged).toContain('ch37');
  await chip('Security').click();
  await expect.poll(order).toEqual([]);
  await chip('Security').click();
  await input.fill('broker');
  await expect(firstResult(page)).toHaveAttribute('data-chapter', 'ch37');
  await expect(firstResult(page).locator('.tile-matches a').first()).toHaveAttribute('href', /^chapters\/ch37\.html#ch37-t\d\d-s01$/);
  await expect(status).toContainText('“broker” + MQTT');
  await page.reload();
  await expect(input).toHaveValue('broker');
  await expect(chip('MQTT')).toHaveAttribute('aria-pressed', 'true');
  await expect(firstResult(page)).toHaveAttribute('data-chapter', 'ch37');
  await chip('MQTT').click();
  await expect(chip('MQTT')).toHaveAttribute('aria-pressed', 'false');
  await page.getByRole('button', { name: 'Clear filters' }).click();
  await expect(page.locator('.chip[aria-pressed="true"]')).toHaveCount(0);
  await expect(page.locator('.tiers')).toBeVisible();

  await page.getByRole('button', { name: 'Show tags' }).click();
  await page.locator('[data-chapter="ch37"] .tag[data-tag="QoS"]').click();
  await expect(input).toHaveValue('QoS');
  await expect(firstResult(page)).toHaveAttribute('data-chapter', 'ch37');

  await page.goto(origin + 'index.html?q=alias');
  await expect(input).toHaveValue('alias');
  await expect(firstResult(page)).toBeVisible();
  await page.keyboard.press('/');
  await expect(input).toBeFocused();
  await openChapter(page, 'ch08');
  await expect(page.getByRole('searchbox')).toHaveCount(0);
});

test('prerequisite dialog only lists chapters and closes on a single acknowledgement', async ({ page }) => {
  await page.goto(origin + 'chapters/ch35.html#ch35-t04-s04');
  const dialog = page.locator('dialog.prerequisites');
  await expect(dialog).toBeVisible();
  await expect(dialog.getByRole('button')).toHaveCount(1);
  await expect(dialog.getByRole('button')).toHaveText('I understand');
  await expect(dialog.locator('p')).toHaveCount(1);
  const [frame, button] = [await dialog.boundingBox(), await dialog.getByRole('button').boundingBox()];
  expect(Math.abs((button.x + button.width / 2) - (frame.x + frame.width / 2))).toBeLessThan(2);
  const list = await dialog.locator('.prereq-list').boundingBox();
  expect(button.y - (list.y + list.height)).toBeGreaterThanOrEqual(20);
  for (const link of await dialog.locator('.prereq-list a').all()) {
    await expect(link).toHaveAttribute('target', '_blank');
    await expect(link.locator('.chapter-number')).toHaveText(/^[1-9]\d?$/);
  }
  await page.keyboard.press('Escape');
  await expect(dialog).toBeHidden();
  await expect(page).toHaveURL(/ch35\.html#ch35-t04-s04$/);
  await expect(visibleSlide(page)).toHaveAttribute('id', 'ch35-t04-s04');
  await page.goto(origin + 'chapters/ch01.html');
  await expect(page.locator('dialog.prerequisites')).toHaveCount(0);
  await expect(visibleSlide(page)).toHaveAttribute('id', 'ch01-t01-s01');
});

test('slides follow arrows, history and topic links; invalid routes recover', async ({ page }) => {
  await openChapter(page, 'ch35', '#ch35-t04-s04');
  await page.keyboard.press('ArrowRight');
  await expect(visibleSlide(page)).toHaveAttribute('id', 'ch35-t05-s01');
  await expect(page.locator('[data-slide-link="ch35-t05-s01"]')).toHaveAttribute('aria-current', 'step');
  await page.goBack();
  await expect(visibleSlide(page)).toHaveAttribute('id', 'ch35-t04-s04');
  await page.goto(origin + 'chapters/ch08.html#nonexistent');
  await page.getByRole('button', { name: 'I understand' }).click();
  await expect(page.locator('.route-error')).toBeVisible();
  await expect(visibleSlide(page)).toHaveCount(0);
  await page.locator('[data-slide-link]').first().click();
  await expect(visibleSlide(page)).toHaveCount(1);
  await page.locator('[data-sources-open]').click();
  await expect(page.locator('.sources-dialog [data-sources-list] a').first()).toBeVisible();
  await page.getByRole('button', { name: 'Close' }).click();
});

for (const lang of ['', 'it/']) for (const [width, height] of [[1280, 720], [1920, 1080]]) {
  test(`every ${lang ? 'Italian' : 'English'} slide fits ${width}x${height} without scrollbars or page errors`, async ({ page }) => {
    test.setTimeout(300000);
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    await page.setViewportSize({ width, height });
    for (const id of chapterIds) {
      await openChapter(page, id, '', lang);
      await expect(page.locator('[data-slide-link]')).toHaveCount(slidesOf(id).length);
      for (const slide of slidesOf(id)) {
        await page.evaluate(hash => { location.hash = hash; }, slide);
        await expect(visibleSlide(page)).toHaveAttribute('id', slide);
        const problems = await page.evaluate(() => {
          const found = [];
          const active = document.querySelector('article.slide:not([hidden])');
          const sidebar = document.querySelector('.topic-sidebar');
          const link = sidebar.querySelector(`[data-slide-link="${active.id}"]`);
          const root = document.documentElement;
          if (root.scrollHeight > innerHeight + 1 || root.scrollWidth > innerWidth + 1) found.push('document');
          const [box, frame] = [link.getBoundingClientRect(), sidebar.getBoundingClientRect()];
          if (link.getAttribute('aria-current') !== 'step' || box.top < frame.top - 1 || box.bottom > frame.bottom + 1) found.push('sidebar link');
          if (active.scrollHeight > active.clientHeight + 2 || active.scrollWidth > active.clientWidth + 2) found.push('slide');
          return found;
        });
        expect(problems, `${slide} overflow`).toEqual([]);
      }
      await expect(page.locator('[data-next]')).toBeDisabled();
      await expect(page.locator('.next-chapter')).toBeVisible();
    }
    expect(errors).toEqual([]);
  });
}

test('full screen: the button and F show only the slide and its bar, and the arrows keep working', async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 720 });
  await openChapter(page, 'ch05', '#ch05-t01-s01');
  const button = page.locator('[data-fullscreen]');
  const active = () => page.evaluate(() => document.fullscreenElement !== null && document.fullscreenElement.matches('.deck'));
  const width = () => page.locator('article.slide:visible').evaluate(element => element.getBoundingClientRect().width);
  const normal = await width();
  await button.click();
  await expect.poll(active).toBe(true);
  await expect(button).toHaveAttribute('aria-pressed', 'true');
  await expect.poll(width).toBeGreaterThan(normal);
  await page.keyboard.press('ArrowRight');
  await expect(visibleSlide(page)).toHaveAttribute('id', 'ch05-t02-s01');
  await page.keyboard.press('ArrowLeft');
  await expect(visibleSlide(page)).toHaveAttribute('id', 'ch05-t01-s01');
  expect(await active()).toBe(true);
  await page.keyboard.press('f');
  await expect.poll(active).toBe(false);
  await expect(button).toHaveAttribute('aria-pressed', 'false');
  await page.keyboard.press('f');
  await expect.poll(active).toBe(true);
});

test('EN/IT switch keeps the slide, translates the interface and does not repeat the prerequisite reminder', async ({ page }) => {
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  await openChapter(page, 'ch05', '#ch05-t02-s01');
  await page.locator('.lang-switch a[hreflang="it"]').click();
  await expect(page).toHaveURL(/\/training\/it\/chapters\/ch05\.html#ch05-t02-s01$/);
  await expect(page.locator('html')).toHaveAttribute('lang', 'it');
  await expect(page.locator('dialog[open]')).toHaveCount(0);
  await expect(visibleSlide(page)).toHaveAttribute('id', 'ch05-t02-s01');
  await expect(page.locator('[data-progress]')).toHaveText(/^Argomento 2 di \d+ · Slide \d+ di \d+$/);
  await expect(page.locator('.tier-nav a')).toHaveText(['T1 Essenziali', 'T2 Sviluppatore', 'T3 Esperto']);
  await expect(page.locator('.lang-switch a[aria-current]')).toHaveText('IT');
  await page.locator('.lang-switch a[hreflang="en"]').click();
  await expect(page).toHaveURL(/\/training\/chapters\/ch05\.html#ch05-t02-s01$/);
  await expect(page.locator('dialog[open]')).toHaveCount(0);
  await page.goto(origin + 'it/index.html?q=allarmi');
  await expect(firstResult(page)).toHaveAttribute('data-chapter', 'ch15');
  await expect(page.locator('[data-search-status]')).toContainText('corrispondono a “allarmi”');
  expect(errors).toEqual([]);
});

test('slide headings use the topic title, keep the authored heading as subtitle and number multi-slide topics; the menu shows one of the two', async ({ page }) => {
  await openChapter(page, 'ch01');
  for (const link of await page.locator('[data-slide-link]').all()) {
    const id = await link.getAttribute('data-slide-link');
    const heading = page.locator(`#${id} > h2`);
    const name = (await link.locator('.topic-title').textContent()).replace(/^🛠 [^:]*: /u, '');
    await expect(page.locator(`#${id} > h2, #${id} > .slide-subtitle`).filter({ hasText: name })).not.toHaveCount(0);
    const part = (await link.locator('.topic-index').textContent()).split('.')[2];
    if (part) await expect(heading.locator('.slide-part')).toContainText(`${part}/`);
  }
  await expect(page.locator('#ch01-t04-s02 > .slide-subtitle')).toHaveText('Token Cost per Feature');
  const headings = await page.locator('article.slide > h2, article.slide > .slide-subtitle').allTextContents();
  expect(headings.filter(text => /\bnot\b|n't/i.test(text))).toEqual([]);
});

test('numbered lists are plain lists without step controls', async ({ page }) => {
  await openChapter(page, 'ch05');
  await expect(page.locator('.list-bar, ol.is-animated')).toHaveCount(0);
  expect(await page.evaluate(() => 'CourseLists' in window)).toBe(false);
});

test('local files, mobile topic drawer and printable content', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto(pathToFileURL(path.join(workbook, 'chapters/ch35.html')).href);
  await page.getByRole('button', { name: 'I understand' }).click();
  await expect(page.locator('.topic-sidebar')).toBeHidden();
  await page.getByRole('button', { name: 'Topics', exact: true }).click();
  await expect(page.locator('.topic-sidebar')).toBeVisible();
  await page.locator('[data-slide-link="ch35-t04-s01"]').click();
  await expect(page.locator('.topic-sidebar')).toBeHidden();
  await expect(visibleSlide(page)).toHaveAttribute('id', 'ch35-t04-s01');
  await page.goto(pathToFileURL(path.join(workbook, 'index.html')).href + '?q=mqtt');
  await expect(firstResult(page)).toHaveAttribute('data-chapter', 'ch37');
  await page.goto(pathToFileURL(path.join(workbook, 'chapters/ch42.html')).href);
  await page.getByRole('button', { name: 'I understand' }).click();
  await page.emulateMedia({ media: 'print' });
  await expect(visibleSlide(page)).toHaveCount(slidesOf('ch42').length);
});

test('without JavaScript all slides and prerequisites remain readable', async ({ browser }) => {
  const context = await browser.newContext({ javaScriptEnabled: false });
  const page = await context.newPage();
  await page.goto(origin + 'chapters/ch42.html');
  await expect(page.locator('.prerequisite-static')).toBeVisible();
  await expect(visibleSlide(page)).toHaveCount(slidesOf('ch42').length);
  await page.goto(origin + 'index.html');
  await expect(page.locator('.tiers .chapter-tile')).toHaveCount(42);
  await context.close();
});

test('the chosen theme follows the reader across pages, languages, tabs and the Back button', async ({ page, context }) => {
  await page.emulateMedia({ colorScheme: 'light' });
  await page.goto(origin + 'index.html');
  const root = page.locator('html');
  await page.locator('[data-theme-toggle]').click();
  await page.locator('.lang-switch a[hreflang="it"]').click();
  await expect(root).toHaveAttribute('data-theme', 'dark');
  await page.locator('[data-chapter="ch01"] .tile-link').click();
  await expect(root).toHaveAttribute('data-theme', 'dark');

  const other = await context.newPage();
  await other.goto(origin + 'exercises/exercises.html');
  await other.locator('[data-theme-choice="light"]').click();
  await expect(root).toHaveAttribute('data-theme', 'light');

  // Playwright turns off the browser's page cache, so replay what the Back button does: an old page shown again.
  await page.evaluate(() => { document.documentElement.dataset.theme = 'dark'; dispatchEvent(new PageTransitionEvent('pageshow', { persisted: true })); });
  await expect(root).toHaveAttribute('data-theme', 'light');
});

test('files outside course/website are not served', async ({ request }) => {
  for (const target of ['tools/wayground/ANSWER_KEY.md', 'quiz/server/server.js']) {
    const response = await request.get(origin + target);
    expect(response.status()).toBe(404);
  }
});
