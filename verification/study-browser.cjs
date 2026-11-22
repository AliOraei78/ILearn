const { legacyFile } = require('./curriculum-fixture.cjs');
const assert = require('node:assert/strict');
const { once } = require('node:events');
const { chromium, expect } = require(process.env.PLAYWRIGHT_MODULE || 'E:/Products/RightPixel/src/rightpixel-web/node_modules/@playwright/test');

async function verifyStudy(page, { offline = false, modelFixture = false } = {}) {
    const button = name => page.getByRole('button', { name, exact: true });
    const academy = page.getByRole('navigation', { name: 'آموزشگاه و کارگاه', exact: true });
    const tab = name => academy.getByRole('link', { name, exact: true }).click();
    const taskHeading = page.locator('#study-session-title');
    const inputs = page.locator('.study-question input:not([type=radio])');
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    const assertFits = async () => assert.equal(await page.evaluate(() =>
        document.documentElement.scrollWidth <= window.innerWidth), true);
    const start = async stage => {
        const pilot = page.locator('.study-list li').filter({ hasText: 'محاسبه با متغیرهای صحیح' });
        await pilot.getByRole('button', { name: 'شروع', exact: true }).click();
        await expect(taskHeading).toContainText(stage);
    };
    const submit = () => button('ثبت پاسخ').click();

    await expect(page.getByRole('heading', { name: 'برنامهٔ خودت را بساز' })).toBeVisible();
    await assertFits();
    await button('ذخیرهٔ برنامه').click();
    await expect(page.locator('.study-list')).toContainText('محاسبه با متغیرهای صحیح');
    await tab('مسیرها');
    await expect(page.locator('.study-list')).toContainText('پیش‌نیاز: محاسبه با متغیرهای صحیح');
    await tab('تقویم');
    await page.locator('#study-today-minutes').fill('0');
    await button('ذخیرهٔ زمان امروز').click();
    await expect(page.locator('.study-calendar [aria-current=date]')).toContainText('0 دقیقه');
    await tab('امروز');
    await expect(button('شروع')).toHaveCount(0);
    await tab('تقویم');
    await button('بازگشت به بودجهٔ عادی').click();
    await expect(page.locator('.study-calendar [aria-current=date]')).toContainText('15 دقیقه');
    await tab('امروز');

    await start('آموزش');
    await expect(page.locator('pre').last()).toHaveText('9');
    await assertFits();
    await button('پایان آموزش').click();
    await start('تمرین');
    if (modelFixture) {
        await button('نمونهٔ تمرین با AI').click();
        await expect(page.getByRole('alert')).toContainText('پیشنهاد AI معتبر نبود');
        await expect(page.locator('.study-question').first()).toContainText('10');
        await button('نمونهٔ تمرین با AI').click();
        await expect(page.locator('.study-question').first()).toContainText('30');
        await button('راهنمای مفهومی با AI').click();
        await expect(page.getByText('مقدار تازه را بعد از هر دستور یادداشت کن.', { exact: true })).toBeVisible();
    }
    await button('راهنمای بعدی').click();
    await expect(page.locator('.work .feedback')).toContainText('سمت راست');
    if (offline) {
        await button('راهنمای مفهومی با AI').click();
        await expect(page.getByRole('alert')).toContainText('مربی آنلاین فعلاً در دسترس نیست');
    }
    const firstAnswer = modelFixture ? '۳۲' : '۱۲';
    await inputs.nth(0).fill(firstAnswer);
    await button('ذخیره و ادامه در زمان دیگر').click();
    await expect(button('ادامه')).toBeVisible();
    await page.reload();
    await button('ادامه').click();
    await expect(inputs.nth(0)).toHaveValue(firstAnswer);
    await inputs.nth(1).fill(modelFixture ? '58' : '13');
    await submit();
    await start('آزمون مستقل');
    await expect(button('راهنمای بعدی')).toHaveCount(0);
    await expect(button('راهنمای مفهومی با AI')).toHaveCount(0);
    await expect(button('نمونهٔ تمرین با AI')).toHaveCount(0);
    await expect(inputs.nth(0)).toBeEmpty();
    await inputs.nth(0).fill('18');
    await inputs.nth(1).fill('0');
    await submit();
    await expect(page.getByRole('status').filter({ hasText: 'مرحلهٔ بعد تمرین' })).toBeVisible();
    await tab('پیشرفت و مرور');
    await page.getByText('محاسبه با متغیرهای صحیح', { exact: true }).click();
    await button('درخواست بررسی دوباره').click();
    await page.getByLabel('دلیل درخواست').fill('گام دوم را دوباره بررسی کن');
    await button('ثبت درخواست').click();
    await expect(page.getByText(/نتیجهٔ بررسی دوباره/)).toContainText('دو برابر');
    await tab('امروز');
    await start('تمرین اصلاحی');
    await expect(inputs).toHaveCount(1);
    await inputs.fill('22');
    await submit();
    await start('آزمون مستقل');
    await inputs.nth(0).fill('24');
    await inputs.nth(1).fill('40');
    await submit();
    await expect(page.getByRole('status').filter({ hasText: 'تسلط تأیید شد' })).toBeVisible();
    await expect(page.locator('.study-list')).toContainText('تصمیم با شرط');
    await button('این برنامه برایم سنگین است').click();
    await button('اعمال 7 دقیقه').click();
    await expect(page.getByText(/بودجهٔ در دسترس 7 دقیقه/)).toBeVisible();
    await page.reload();
    await expect(page.getByText(/بودجهٔ در دسترس 7 دقیقه/)).toBeVisible();
    await tab('پیشرفت و مرور');
    await expect(page.getByText('1 درس', { exact: true })).toBeVisible();
    await assertFits();
    await page.screenshot({ path: `artifacts/study-${offline ? 'offline' : 'web'}.png`, fullPage: true });
    const nextDay = await page.evaluate(() => {
        const date = new Date();
        date.setDate(date.getDate() + 1);
        return date.toISOString();
    });
    await page.clock.setFixedTime(new Date(nextDay));
    await page.reload();
    await expect(academy.getByRole('link', { name: 'پیشرفت و مرور', exact: true })).toHaveAttribute('aria-current', 'page');
    await tab('امروز');
    await expect(page.getByText(/بودجهٔ در دسترس 15 دقیقه/)).toBeVisible();
    const review = page.locator('.study-list li').filter({ hasText: 'مرور · محاسبه با متغیرهای صحیح' });
    await review.getByRole('button', { name: 'شروع', exact: true }).click();
    await expect(taskHeading).toContainText('مرور');
    await inputs.nth(0).fill('0');
    await inputs.nth(1).fill('0');
    await submit();
    await expect(page.locator('.study-list')).toContainText('تمرین اصلاحی');
    await expect(page.locator('.study-list')).not.toContainText('تصمیم با شرط');
    if (offline) {
        const backupVerified = await page.evaluate(async () => {
            const backup = {
                Format: 'ILearn.Offline', Version: 1,
                Profile: JSON.parse(await ilearnOffline.read('profile')),
                Progress: JSON.parse(await ilearnOffline.read('progress'))
            };
            const valid = JSON.stringify(backup);
            const bad = structuredClone(backup);
            bad.Progress.Study.Topics['cs-arithmetic'].Draft = null;
            let rejected = false;
            try { await ilearnOffline.restoreBackup(JSON.stringify(bad)); }
            catch { rejected = true; }
            await ilearnOffline.restoreBackup(valid);
            const restored = JSON.parse(await ilearnOffline.read('progress'));
            return rejected && restored.Study.Topics['cs-arithmetic'].Attempts.length === 3;
        });
        assert.equal(backupVerified, true);
        await page.reload();
        await expect(page.locator('.study-list')).toContainText('تمرین اصلاحی');
    }
    await tab('درس‌ها و کارگاه‌ها');
    await expect(page).toHaveURL(/\/lobby$/);
    await expect(academy.getByRole('link', { name: 'درس‌ها و کارگاه‌ها', exact: true })).toHaveAttribute('aria-current', 'page');
    const menu = page.locator('#game-navigation');
    assert.equal(await menu.locator('a[href="/study"]').count(), 1);
    assert.equal(await menu.locator('a[href="/lobby"]').count(), 0);
    await tab('مسیرها');
    const filter = page.locator('#study-path-filter');
    for (const [path, count] of [['csharp', 136], ['rest-api', 42], ['sql-fundamentals', 37], ['postgresql', 27]]) {
        await filter.selectOption(path);
        await expect(page.locator('[data-study-unit]')).toHaveCount(count);
        await assertFits();
    }
    await filter.selectOption('sql-fundamentals');
    await page.locator('#study-topic-search').fill('SQL001');
    const unit = page.locator('[data-study-unit]');
    await expect(unit).toHaveCount(1);
    await unit.getByRole('link', { name: 'متن درس، تمرین‌ها و کارگاه' }).click();
    await expect(page).toHaveURL(/\/lobby\?lesson=SQL001&view=intro$/);
    await page.getByRole('link', { name: 'جلسهٔ تطبیقی این فصل' }).click();
    await expect(page).toHaveURL(/\/study\?section=paths&unit=SQL001$/);
    await expect(page.locator('[data-study-unit]')).toHaveAttribute('data-study-unit', 'SQL001');
    await tab('تنظیمات');
    await page.getByLabel('مبانی SQL', { exact: true }).check();
    await page.getByLabel('دقیقه در روز', { exact: true }).fill('40');
    await button('ذخیرهٔ برنامه').click();
    await page.goto(new URL('/study?section=paths&unit=SQL001', page.url()).href);
    await page.locator('[data-study-unit]').getByRole('button', { name: 'شروع درس', exact: true }).click();
    await expect(taskHeading).toContainText('مدل کتابخانه');
    await expect(page.getByText('بخش 1 از 2', { exact: true })).toBeVisible();
    await assertFits();
    await button('پایان این بخش').click();
    const sqlTask = page.locator('.study-list li').filter({ hasText: 'مدل کتابخانه' });
    await sqlTask.getByRole('button', { name: 'شروع', exact: true }).click();
    await expect(page.getByText('بخش 2 از 2', { exact: true })).toBeVisible();
    await tab('درس‌ها و کارگاه‌ها');
    await expect(page).toHaveURL(/\/lobby$/);
    await tab('امروز');
    await sqlTask.getByRole('button', { name: 'ادامه', exact: true }).click();
    await expect(page.getByText('بخش 2 از 2', { exact: true })).toBeVisible();
    await button('امروز').click();
    await sqlTask.getByRole('button', { name: 'ادامه', exact: true }).click();
    await page.locator('.lesson-part-practice a').last().click();
    await expect(page).toHaveURL(/\/lobby\?lesson=SQL001&view=practice&activity=\d+$/);
    const workshop = require(legacyFile('sql-fundamentals.json'))[0].Activities.find(item => item.Kind === 'workshop');
    await expect(page.locator('#activity-title')).toHaveText(workshop.Title);
    await expect(page.getByRole('textbox', { name: 'کد تو (اجرا نمی‌شود)' })).toBeVisible();
    await page.getByRole('link', { name: 'جلسهٔ تطبیقی این فصل' }).click();
    await page.locator('[data-study-unit]').getByRole('button', { name: 'ادامهٔ آموزش' }).click();
    await expect(page.getByText('بخش 2 از 2', { exact: true })).toBeVisible();
    await button('پایان آموزش').click();
    const [guided, , independent] = require(legacyFile('study-sql.json')).SQL001;
    for (const [stage, variant] of [['تمرین', guided], ['آزمون مستقل', independent]]) {
        await sqlTask.getByRole('button', { name: 'شروع', exact: true }).click();
        await expect(taskHeading).toContainText(stage);
        await assertFits();
        if (variant === independent) {
            await expect(button('راهنمای بعدی')).toHaveCount(0);
            await expect(button('راهنمای مفهومی با AI')).toHaveCount(0);
        } else {
            const hint = page.locator('.work p.feedback[role=status]');
            const nextHint = button('راهنمای بعدی');
            const answer = variant[0].Options[Number(variant[0].Answer)];
            for (let level = 1; level <= 4; level++) {
                await nextHint.click();
                await expect(hint).not.toContainText(answer);
            }
            await expect(page.getByText('مرور توضیح و مثال حل‌شده', { exact: true }).locator('..')).toHaveAttribute('open', '');
            await nextHint.click();
            await expect(hint).toContainText(answer);
            await expect(nextHint).toBeDisabled();
            await assertFits();
        }
        for (const [index, question] of variant.entries()) {
            const item = page.locator('.study-question').nth(index);
            if (question.Options) await item.locator(`input[type=radio][value="${question.Answer}"]`).check();
            else await item.locator('input').fill(question.Answer);
        }
        await submit();
    }
    await expect(page.getByRole('status').filter({ hasText: 'تسلط تأیید شد' })).toBeVisible();
    assert.deepEqual(errors, []);
}

module.exports = verifyStudy;

if (require.main === module) {
    const server = require('./offline-server.cjs');
    (async () => {
        server.listen(0, '127.0.0.1');
        await once(server, 'listening');
        const browser = await chromium.launch({ channel: 'chrome', headless: true });
        try {
            const page = await browser.newPage({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });
            await page.goto('http://127.0.0.1:' + server.address().port);
            await page.locator('#profile-name').fill('آزمون یادگیری');
            await page.getByRole('button', { name: 'ساخت پروفایل و شروع' }).click();
            await expect(page).toHaveURL(/\/study$/);
            await verifyStudy(page, { offline: true });
            console.log('PASS offline onboarding, budget, lesson, help fallback, draft, assessment, recovery, appeal, mastery, review and backup.');
        } finally {
            await browser.close();
        }
    })().catch(error => {
        console.error(error);
        process.exitCode = 1;
    }).finally(() => server.close());
}
