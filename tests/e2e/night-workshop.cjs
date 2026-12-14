const assert = require('node:assert/strict');
const { once } = require('node:events');
const { mkdir, writeFile } = require('node:fs/promises');
const path = require('node:path');
const { chromium, expect } = require(process.env.PLAYWRIGHT_MODULE || 'E:/Products/RightPixel/src/rightpixel-web/node_modules/@playwright/test');
const { measure, enlarged } = require('./layout-checks.cjs');
const server = require('./offline-server.cjs');

const output = path.resolve(process.env.ILEARN_UI_REPORT_ROOT || 'artifacts/night-workshop');
const mobile = { width: 390, height: 844 };
const desktop = { width: 1366, height: 900 };
const layouts = [], errors = [], steps = [];

function contrast(foreground, background) {
    const luminance = color => color.slice(1).match(/../g)
        .map(channel => parseInt(channel, 16) / 255)
        .map(channel => channel <= .04045 ? channel / 12.92 : ((channel + .055) / 1.055) ** 2.4)
        .reduce((total, channel, index) => total + channel * [.2126, .7152, .0722][index], 0);
    const [dark, light] = [luminance(foreground), luminance(background)].sort((a, b) => a - b);
    return (light + .05) / (dark + .05);
}

async function audit(page, base) {
    const go = async (url, ready) => {
        await page.goto(base + url);
        await expect(page.locator(ready).first()).toBeVisible({ timeout: 30000 });
    };
    const record = message => { steps.push(message); console.log('PASS ' + message); };
    async function inspect(name, screenshot = false) {
        await measure(page, name, layouts);
        await enlarged(page, name, layouts);
        if (screenshot) {
            for (const size of [mobile, desktop]) {
                await page.setViewportSize(size);
                await page.evaluate(() => scrollTo(0, 0));
                await page.screenshot({ path: path.join(output, `offline-${name}-${size.width}.png`) });
            }
        }
    }

    await go('/', '#profile-name');
    const assetBase = base + '/_content/ILearn.Presentation/';
    for (const asset of ['styles/foundation.css', 'styles/workspace.css', 'styles/academy.css',
        'styles/tutor-chat.css', 'styles/accounts.css', 'fonts/IRANSansWeb.woff2',
        'fonts/IRANSansWeb_Bold.woff2', 'brand.svg', 'avatars.js', 'tutor-chat.js', 'study.js']) {
        const response = await page.request.get(assetBase + asset);
        assert.ok(response.ok(), `Missing published asset ${asset}`);
    }
    const colors = await page.evaluate(async () => {
        await document.fonts.ready;
        await document.fonts.load('700 1rem IRANSans', 'آموزشگاه');
        if (![...document.fonts].filter(font => font.family === 'IRANSans').every(font => font.status === 'loaded'))
            throw new Error('The bundled Persian font did not load');
        const root = getComputedStyle(document.documentElement);
        return Object.fromEntries(['canvas', 'surface', 'inset', 'control', 'selected',
            'ink', 'muted', 'accent', 'accent-ink', 'error-ink', 'error-surface', 'paper', 'paper-ink', 'paper-muted']
            .map(key => [key, root.getPropertyValue('--' + key).trim()]));
    });
    for (const background of ['canvas', 'surface', 'inset', 'control', 'selected'])
        for (const foreground of ['ink', 'muted', 'accent'])
            assert.ok(contrast(colors[foreground], colors[background]) >= 4.5, foreground + ' on ' + background);
    assert.ok(contrast(colors['accent-ink'], colors.accent) >= 4.5);
    assert.ok(contrast(colors['error-ink'], colors['error-surface']) >= 4.5);
    for (const foreground of ['paper-ink', 'paper-muted'])
        assert.ok(contrast(colors[foreground], colors.paper) >= 4.5, foreground + ' on paper');
    record('shared assets, local font and 19 AA text contrast pairs');
    await inspect('profile-setup', true);
    await page.locator('#profile-name').fill('بازیکن بررسی کارگاه شبانه');
    await page.getByRole('button', { name: 'ساخت پروفایل و شروع' }).click();
    await expect(page).toHaveURL(base + '/study');
    await expect(page.locator('.study-course-card[data-course-id="dev-foundations"]')).toHaveAttribute('aria-pressed', 'true');
    await page.locator('.study-course-card[data-course-id="csharp-core"]').click();
    await page.locator('.study-course-card[data-course-id="dev-foundations"]').click();
    await expect(page.locator('.study-course-card[data-course-id="csharp-core"]')).toHaveAttribute('aria-pressed', 'true');
    await inspect('study-settings', true);
    const dailyMinutes = page.locator('.study-settings .study-budget input').first();
    const saveSettings = page.getByRole('button', { name: 'ذخیرهٔ برنامه' });
    await dailyMinutes.fill('27');
    await page.evaluate(() => {
        const save = ilearnOffline.saveProgressWithStores;
        let failFirstWrite = true;
        ilearnOffline.saveProgressWithStores = (json, labsJson, attemptsJson) => {
            if (!failFirstWrite) return save(json, labsJson, attemptsJson);
            failFirstWrite = false;
            return new Promise((_, reject) => {
                window.rejectSettingsSave = () => {
                    delete window.rejectSettingsSave;
                    reject(new Error('Test: settings write failed'));
                };
            });
        };
    });
    await saveSettings.click();
    await page.waitForFunction(() => typeof window.rejectSettingsSave === 'function');
    await expect(dailyMinutes).toHaveValue('27');
    await expect(saveSettings).toBeDisabled();
    await page.evaluate(() => window.rejectSettingsSave());
    await expect(page.locator('.study-main [role=alert]')).toBeVisible();
    await expect(dailyMinutes).toHaveValue('27');
    await saveSettings.click();
    await expect(page.locator('#course-placement-title')).toBeVisible();
    await page.getByRole('button', { name: 'تازه‌کارم · شروع مستقیم از ابتدا', exact: true }).click();
    const nextTask = page.locator('.study-next .primary');
    await expect(nextTask).toBeVisible();
    await expect(page.locator('.study-folio .study-folio-title bdi')).not.toBeEmpty();
    await expect(page.locator('.study-path-line [aria-current=step]')).toHaveCount(1);
    await page.setViewportSize(mobile);
    await page.evaluate(() => scrollTo(0, 0));
    const nextBounds = await nextTask.boundingBox();
    assert.ok(nextBounds && nextBounds.y >= 0 && nextBounds.y + nextBounds.height <= mobile.height,
        'The next task action must fit in the initial mobile viewport');
    await inspect('today', true);
    record('create local profile, save study settings and highlight the next real task');
    record('retain initial settings during failed storage and persist the draft on retry');

    await go('/study?section=calendar', '.study-calendar');
    const calendarToday = page.locator('.study-calendar [aria-current=date]');
    const dayDetail = page.locator('.calendar-day-detail');
    await expect(calendarToday).toBeVisible();
    await expect(dayDetail).toContainText('۲۷ دقیقه');
    await page.getByRole('button', { name: 'ماه بعد' }).click();
    await expect(calendarToday).toHaveCount(0);
    await page.getByRole('button', { name: 'ماه جاری' }).click();
    await expect(calendarToday).toBeVisible();
    await page.getByRole('button', { name: 'نمای هفتگی' }).click();
    await expect(calendarToday).toContainText('۲۷ دقیقه');
    await page.getByRole('button', { name: 'هفتهٔ بعد' }).click();
    await expect(calendarToday).toHaveCount(0);
    await page.getByRole('button', { name: 'هفتهٔ جاری' }).click();
    await page.locator('#study-today-minutes').fill('0');
    await page.getByRole('button', { name: 'ذخیرهٔ زمان امروز' }).click();
    await expect(calendarToday).toContainText('۰ دقیقه');
    await page.reload();
    await expect(page.locator('#study-today-minutes')).toHaveValue('0');
    await page.getByRole('button', { name: 'بازگشت به بودجهٔ عادی' }).click();
    await expect(page.locator('#study-today-minutes')).toHaveValue('27');
    await expect(dayDetail).toContainText('۲۷ دقیقه');
    record('navigate Shamsi monthly and weekly calendar and persist or remove the daily override');

    await go('/study', '.study-next .primary');
    await page.setViewportSize(mobile);
    const toggle = page.locator('.sidebar-toggle');
    await toggle.press('Enter');
    await expect(toggle).toHaveAttribute('aria-expanded', 'true');
    await expect(page.locator('#game-navigation a[href="/study?section=reference"]')).toHaveCount(0);
    await expect(page.locator('#game-navigation a[href="/code-room"]')).toHaveCount(0);
    await expect(page.locator('#game-navigation a[href="/interview"]')).toHaveCount(0);
    const pathsLink = page.locator('#game-navigation a[href="/study?section=paths"]');
    await pathsLink.focus();
    await page.keyboard.press('Escape');
    await expect(toggle).toHaveAttribute('aria-expanded', 'false');
    await expect(toggle).toBeFocused();
    await toggle.press('Space');
    await pathsLink.press('Enter');
    await expect(page.locator('#study-topic-search')).toBeVisible();
    await expect(pathsLink).toHaveAttribute('aria-current', 'page');
    await expect(page.locator('#game-navigation')).toBeHidden();
    record('mobile menu keyboard open, Escape focus return, and path selection');

    await page.locator('#study-topic-search').fill('CSJ00');
    await expect(page.locator('li[data-study-unit="CSJ00"]')).toBeVisible();
    await inspect('paths-search', true);

    await go('/study?section=lesson&unit=CSJ00', '#chapter-preview-title');
    const tutor = page.getByRole('button', { name: 'گفت‌وگو با مربی هوش مصنوعی' });
    await tutor.click();
    await expect(page.locator('#tutor-chat-panel:modal')).toBeVisible();
    await inspect('tutor', true);
    await page.keyboard.press('Escape');
    await expect(tutor).toBeFocused();
    record('Core path search and native tutor dialog keyboard behavior');

    for (const removed of ['/code-room', '/interview', '/lobby']) {
        await page.goto(base + removed);
        await expect(page.getByRole('heading', { name: 'این صفحه پیدا نشد' })).toBeVisible();
        await expect(page.locator('a[href="/study"]')).toBeVisible();
    }

    await go('/study?section=lesson&unit=CSJ01', '#chapter-preview-title');
    await expect(page.locator('.chapter-simulator-details')).toHaveCount(0);
    await page.evaluate(async () => {
        const progress = JSON.parse(await ilearnOffline.read('progress'));
        progress.Study.Topics.CSJ00 = { ...progress.Study.Topics.CSJ00, Mastered: true, Stage: 4 };
        await ilearnOffline.write('progress', JSON.stringify(progress));
    });
    await go('/study?section=lesson&unit=CSJ01', '#chapter-preview-title');
    await page.locator('.chapter-simulator-details > summary').click();
    await expect(page.locator('#sim-main-CSJ01')).toBeVisible();
    assert.equal(await page.locator('#sim-main-CSJ01').evaluate(el => getComputedStyle(el).direction), 'rtl');
    await inspect('interview-sim', true);

    await go('/study?section=lesson&unit=CSJ00', '#chapter-preview-title');
    await expect(page.locator('.study-lesson-nav [aria-current=page]')).toHaveCount(1);
    await page.locator('.study-lesson-nav a').nth(1).click();
    await expect(page.locator('.study-lesson-nav a').nth(1)).toHaveAttribute('aria-current', 'page');
    await expect(page.locator('.lesson-note.paper-surface')).toBeVisible();
    await inspect('lesson', true);
    record('RTL interview simulator editor and lesson section navigation');
}

(async () => {
    await mkdir(output, { recursive: true });
    server.listen(0, '127.0.0.1');
    await once(server, 'listening');
    const browser = await chromium.launch({ headless: true, channel: 'chrome' });
    try {
        const page = await browser.newPage({ viewport: desktop });
        page.on('pageerror', error => errors.push(error.message));
        page.on('response', response => {
            if (response.status() >= 400) errors.push(`${response.status()} ${response.url()}`);
        });
        await audit(page, 'http://127.0.0.1:' + server.address().port);
        assert.deepEqual(layouts.filter(row => row.findings.length), []);
        assert.deepEqual(errors, []);
    } finally {
        await writeFile(path.join(output, 'offline-ui.json'), JSON.stringify({ layouts, steps, errors }, null, 2));
        await browser.close();
    }
})().catch(error => {
    console.error(error);
    process.exitCode = 1;
}).finally(() => server.close());
