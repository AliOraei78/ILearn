const assert = require('node:assert/strict');
const { once } = require('node:events');
const { mkdir, writeFile } = require('node:fs/promises');
const { gunzipSync } = require('node:zlib');
const { chromium, expect } = require(process.env.PLAYWRIGHT_MODULE || 'E:/Products/RightPixel/src/rightpixel-web/node_modules/@playwright/test');
const server = require('./offline-server.cjs');
const path = require('node:path');

const filter = new Set(process.argv.slice(2).filter(argument => !argument.startsWith('--')));
const errors = [], issues = [];
const inspected = {};

async function inspect(page, portion, expectedWidth) {
    const result = await page.evaluate(() => ({
        width: document.documentElement.clientWidth,
        scrollWidth: document.documentElement.scrollWidth,
        direction: getComputedStyle(document.documentElement).direction,
        overflowing: [...document.querySelectorAll('main *')]
            .filter(el => !el.closest('pre, code, .learning-table') && el.getBoundingClientRect().right > innerWidth + 2)
            .slice(0, 4).map(el => el.id || el.className || el.tagName)
    }));
    if (result.width !== expectedWidth || result.scrollWidth > result.width + 1 || result.direction !== 'rtl')
        issues.push({ ...portion, expectedWidth, ...result });
}

async function auditWidth(browser, base, width, selected, sections) {
    const page = await browser.newPage({ viewport: { width, height: 820 } });
    page.on('pageerror', error => errors.push({ width, message: error.message }));
    page.on('console', message => {
        if (message.type() === 'error' && /Unhandled exception/.test(message.text())) errors.push({ width, message: message.text() });
    });
    try {
        await page.goto(base);
        await page.locator('#profile-name').fill('بررسی آموزشگاه');
        await page.getByRole('button', { name: 'ساخت پروفایل و شروع' }).click();
        await expect(page).toHaveURL(/\/study$/);
        const practice = page.locator('.lesson-part-practice');
        for (const portion of sections) {
            const url = `/study?section=lesson&unit=${portion.unit}&session=${portion.part}`;
            await page.evaluate(path => Blazor.navigateTo(path), url);
            await expect(page).toHaveURL(base + url);
            await expect(page.locator('[aria-labelledby="chapter-preview-title"] h3').first()).not.toBeEmpty();
            const toFa = value => String(value).replace(/\d/g, d => '۰۱۲۳۴۵۶۷۸۹'[d]);
            await expect(page.getByText(`بخش ${toFa(portion.position)} از ${toFa(portion.count)}`, { exact: true })).toBeVisible();
            if (portion.isModular) {
                await expect(practice).toHaveCount(0);
                await expect(page.locator('.chapter-hub-panel').first()).toBeVisible();
            } else {
                await expect(practice).toBeVisible();
                await practice.locator('details').evaluateAll(details => details.forEach(el => { el.open = true; }));
            }
            await inspect(page, portion, width);
            inspected[width] = (inspected[width] ?? 0) + 1;
        }
        for (const unit of selected.filter(unit => ['CSJ00', 'CSJ01', 'CSJ02', 'CSJ10', 'CSJ15', 'CSJ18', 'CSJ24', 'RAJ00', 'RAJ01', 'RAJ12', 'RAJ24'].includes(unit.Id))) {
            const url = `/study?section=paths&unit=${unit.Id}`;
            await page.evaluate(path => Blazor.navigateTo(path), url);
            await expect(page.locator('[data-study-unit]')).toHaveAttribute('data-study-unit', unit.Id);
            await expect(page.getByText('آزمون تطبیقی این درس در حال آماده‌سازی است.')).toHaveCount(0);
            await inspect(page, { unit: unit.Id, part: 'adaptive' }, width);
        }
        console.log(`PASS Academy UI: ${sections.length} teaching sections at ${width}px; ${issues.filter(issue => issue.expectedWidth === width).length} layout issues.`);
    } finally {
        await page.close();
    }
}

(async () => {
    server.listen(0, '127.0.0.1');
    await once(server, 'listening');
    const base = 'http://127.0.0.1:' + server.address().port;
    const response = await fetch(base + '/curriculum.pack');
    assert.ok(response.ok);
    const { Lessons: chapters } = JSON.parse(gunzipSync(Buffer.from(await response.arrayBuffer()))).Content;
    const selected = filter.size ? chapters.filter(unit => filter.has(unit.Id)) : chapters;
    const sections = selected.flatMap(unit => unit.Sessions.map((part, index) => ({
        unit: unit.Id,
        part: part.ResumeIndex,
        position: index + 1,
        count: unit.Sessions.length,
        isModular: !!unit.JobReady?.UsesModularFlow
    })));
    assert.ok(sections.length, 'No matching teaching sections');
    const browser = await chromium.launch({ channel: 'chrome', headless: true });
    try {
        await Promise.all([320, 1366].map(width => auditWidth(browser, base, width, selected, sections)));
        assert.deepEqual(inspected, { 320: sections.length, 1366: sections.length });
        assert.deepEqual(issues, []);
        assert.deepEqual(errors, []);
    } finally {
        const output = process.env.ILEARN_UI_REPORT_ROOT || 'artifacts/academy-qa';
        await mkdir(output, { recursive: true });
        await writeFile(path.join(output, 'study-edition-layout.json'), JSON.stringify({
            chapters: selected.length, sections: sections.length, inspected, issues, errors
        }, null, 2));
        await browser.close();
    }
})().catch(error => {
    console.error(error);
    process.exitCode = 1;
}).finally(() => server.close());
