const { legacyFile } = require('./curriculum-fixture.cjs');
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const { once } = require('node:events');
const { chromium, expect } = require(process.env.PLAYWRIGHT_MODULE || 'E:/Products/RightPixel/src/rightpixel-web/node_modules/@playwright/test');
const { measure, enlarged } = require('./layout-checks.cjs');
const lessons = JSON.parse(fs.readFileSync(legacyFile('rest-api.json'), 'utf8'));
const explicitUrl = process.env.ILEARN_OFFLINE_URL;
const server = explicitUrl ? null : require('./offline-server.cjs');

(async () => {
    let browser;
    try {
        if (server) {
            server.listen(0, '127.0.0.1');
            await once(server, 'listening');
        }
        const base = explicitUrl || 'http://127.0.0.1:' + server.address().port;
        browser = await chromium.launch({ channel: 'chrome', headless: true });
        const page = await browser.newPage({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });
        const errors = [];
        const layouts = [];
        page.on('pageerror', error => errors.push(error.message));
        const solve = require('./offline-solve.cjs')(page, expect);
        const button = name => page.getByRole('button', { name, exact: true });
        const stored = () => page.evaluate(async () => JSON.parse(await ilearnOffline.read('progress')));
        const list = () => page.locator('.chapters:not(.archive-chapters)>li');
        await page.goto(base);
        await page.locator('#profile-name').fill('آزمون کتابخانه');
        await button('ساخت پروفایل و شروع').click();
        await expect(page).toHaveURL(/\/study$/);
        await page.goto(base + '/lobby');
        await page.getByRole('button', { name: /REST API \(ASP\.NET Core Web API\)/ }).click();
        await expect(page).toHaveURL(/view=chapters&subject=rest-api$/);
        await page.locator('#phase-filter').selectOption('0');
        await expect(list()).toHaveCount(lessons.length);
        await expect(page.locator('.archive-chapters')).toHaveCount(0);
        await measure(page, 'REST API chapter list', layouts);
        await page.locator('#chapter-search').fill('API001');
        await expect(list()).toHaveCount(1);
        await list().first().getByRole('button').click();
        await expect(page.locator('#teaching-session-count')).toContainText('جلسه 1');
        await button('جلسهٔ بعد').click();
        await expect(page.locator('#teaching-session-count')).toContainText('جلسه 2');
        await page.reload();
        await expect(page.locator('#teaching-session-count')).toContainText('جلسه 2');
        await expect(page.getByRole('radio')).toHaveCount(0);
        await enlarged(page, 'REST API teaching', layouts);
        await button('فهرست فصل‌ها').click();
        await expect(page).toHaveURL(/view=chapters&subject=rest-api$/);
        await expect(page.getByRole('button', { name: /API001.*ادامهٔ آموزش/ })).toBeVisible();

        for (const [unitIndex, lesson] of lessons.entries()) {
            await page.goto(base + '/lobby?lesson=' + lesson.Id + '&view=intro&session=1');
            for (const [sessionIndex, session] of lesson.Sessions.entries()) {
                await expect(page.locator('#teaching-session-title')).toContainText(session.Title);
                await expect(page.locator('.summary .learning-code pre')).toBeVisible();
                await expect(page.getByRole('radio')).toHaveCount(0);
                if (sessionIndex + 1 < lesson.Sessions.length) await button('جلسهٔ بعد').click();
            }
            await button('شروع چالش‌ها').click();
            for (const [index, activity] of lesson.Activities.entries()) {
                await page.locator('#activity-picker').selectOption(String(index));
                await expect(page.locator('#activity-title')).toContainText(activity.Title);
                if (lesson.Id === 'API018' && activity.Kind === 'simulation')
                    await measure(page, 'REST API concurrent edit game', layouts);
                if (lesson.Id === 'API007' && activity.Kind === 'pipeline') {
                    const moves = page.locator('.puzzle-controls .options button');
                    await expect(moves.nth(2)).toBeEnabled();
                    await moves.nth(2).click();
                    await expect(page.locator('.game-stage [role=status]')).toContainText('زمان‌سنج هنوز شروع نشده');
                    await expect(page.getByText('این مسیر به هدف نرسید.', { exact: false })).toBeVisible();
                    await expect(page.getByText('عملیات را جابه‌جا یا حذف کن.', { exact: false })).toBeVisible();
                    await expect(page.locator('.game-stage [role=status]')).toBeFocused();
                    await page.reload();
                    await expect(page.locator('.game-stage [role=status]')).toContainText('زمان‌سنج هنوز شروع نشده');
                    await button('برگشت آخرین حرکت').click();
                    await expect(page.locator('.pipeline-stages li')).toHaveCount(1);
                }
                if (lesson.Id === 'API008' && activity.Kind === 'slots') {
                    const route = page.locator('.activity-prompt bdi').filter({ hasText: /^GET \/reports\/\{year:int\}$/ });
                    await expect(route).toHaveAttribute('dir', 'ltr');
                    assert.ok(await route.evaluate(element => {
                        const text = element.firstChild;
                        const range = document.createRange();
                        const offset = text.textContent.indexOf('{');
                        const x = index => {
                            range.setStart(text, index);
                            range.setEnd(text, index + 1);
                            return range.getBoundingClientRect().x;
                        };
                        return getComputedStyle(element.parentElement).direction === 'rtl' &&
                            x(offset) < x(offset + 5) && x(offset + 5) < x(offset + 9);
                    }));
                    const feedback = page.locator('.work > div.feedback[role=status]');
                    for (const [row, option] of [2, 1, 1, 0].entries())
                        await page.locator(`#slot-${row}`).selectOption(String(option));
                    await button('ثبت جواب').click();
                    await expect(feedback).toContainText('3 از 4 پاسخ درست است');
                    await expect(feedback).toContainText('روش درخواست');
                }
                if (lesson.Id === 'API011' && activity.Kind === 'experiment') {
                    const inputs = page.locator('.experiment-inputs button');
                    const feedback = page.locator('.work > div.feedback[role=status]');
                    await inputs.nth(1).click();
                    await inputs.nth(2).click();
                    await expect(page.locator('.experiment-notes li')).toHaveCount(2);
                    await expect(page.locator('.experiment-notes li').first()).toContainText('handler مقدار ۰ را رد کرد');
                    await expect(page.locator('.experiment-notes li').last()).toContainText('handler اجرا نشد');
                    await page.locator('.options input').nth(1).check();
                    await button('ثبت جواب').click();
                    await expect(feedback).toContainText('چند قانون هنوز');
                    await inputs.nth(3).click();
                    await page.locator('.options input').nth(2).check();
                    await button('ثبت جواب').click();
                    await expect(feedback).toContainText('نتیجهٔ آزمایش 4');
                    await expect.poll(async () => (await stored()).Entries['rest-api/API011/experiment']?.Complete).toBe(false);
                    await button('شروع مجدد دور').click();
                }
                if (lesson.Id === 'API013' && activity.Kind === 'experiment') {
                    const inputs = page.locator('.experiment-inputs button');
                    for (const input of [0, 1, 2]) await inputs.nth(input).click();
                    await page.locator('.options input').nth(Number(activity.Answers[0])).check();
                    await button('ثبت جواب').click();
                    await expect(page.locator('.work > div.feedback')).toContainText('چند قانون هنوز');
                    await expect.poll(async () => (await stored()).Entries['rest-api/API013/experiment']?.Complete).toBe(false);
                    await button('شروع مجدد دور').click();
                    await expect(inputs.nth(3)).toBeEnabled();
                }
                if (lesson.Id === 'API013' && activity.Kind === 'counterexample') {
                    await page.getByRole('radio', { name: '۷ صندلی در کارگاه سفال' }).check();
                    await button('آزمایش نمونه').click();
                    await expect(page.locator('.sample-active')).toContainText('خارج از ادعا');
                    await expect(page.locator('.sample-verdict')).toContainText('این نمونه ادعا را رد نکرد.');
                    await button('ثبت جواب').click();
                    await expect(page.locator('.work > div.feedback[role=status]')).toContainText('این نمونه ادعا را رد نمی‌کند');
                    await expect.poll(async () => (await stored()).Entries['rest-api/API013/counterexample']?.Complete).toBe(false);
                }
                if (lesson.Id === 'API005' && activity.Kind === 'experiment') {
                    const inputs = page.locator('.experiment-inputs button');
                    for (const input of [0, 1, 2]) await inputs.nth(input).click();
                    await page.locator('.options input').first().check();
                    await button('ثبت جواب').click();
                    await expect(page.locator('.work > div.feedback')).toContainText('چند قانون هنوز');
                    await expect.poll(async () => (await stored()).Entries['rest-api/API005/experiment']?.Complete).toBe(false);
                    await button('شروع مجدد دور').click();
                    await expect(inputs.nth(3)).toHaveAccessibleName('آزمایش 4 هر دو قالب ناسازگار');
                }
                if (lesson.Id === 'API031' && activity.Kind === 'experiment') {
                    const inputs = page.locator('.experiment-inputs button');
                    await expect(inputs).toHaveCount(5);
                    for (const input of [0, 3, 4]) await inputs.nth(input).click();
                    await page.locator('.options input').nth(Number(activity.Answers[0])).check();
                    await button('ثبت جواب').click();
                    await expect(page.locator('.work > div.feedback[role=status]')).toContainText('چند قانون هنوز');
                    await expect.poll(async () => (await stored()).Entries['rest-api/API031/experiment']?.Complete).toBe(false);
                    await button('شروع مجدد دور').click();
                    await expect(inputs.nth(1)).toBeEnabled();
                    await measure(page, 'REST API experiment input cards', layouts);
                }
                if (lesson.Id === 'API034' && activity.Kind === 'experiment') {
                    const inputs = page.locator('.experiment-inputs button');
                    for (const input of [0, 1, 4]) await inputs.nth(input).click();
                    await page.locator('.options input').nth(Number(activity.Answers[0])).check();
                    await button('ثبت جواب').click();
                    await expect(page.locator('.work > div.feedback')).toContainText('چند قانون هنوز');
                    await expect.poll(async () => (await stored()).Entries['rest-api/API034/experiment']?.Complete).toBe(false);
                    await button('شروع مجدد دور').click();
                }
                if (lesson.Id === 'API020' && activity.Kind === 'experiment') {
                    const inputs = page.locator('.experiment-inputs button');
                    const feedback = page.locator('.work > div.feedback[role=status]');
                    await inputs.nth(1).click();
                    await inputs.nth(3).click();
                    await page.locator('.options input').nth(2).check();
                    await button('ثبت جواب').click();
                    await expect(feedback).toContainText('چند قانون هنوز');
                    await inputs.nth(4).click();
                    await page.locator('.options input').nth(1).check();
                    await button('ثبت جواب').click();
                    await expect(feedback).toContainText('آزمایش 5، «await با دادهٔ آماده»');
                    await expect.poll(async () => (await stored()).Entries['rest-api/API020/experiment']?.Complete).toBe(false);
                    await button('شروع مجدد دور').click();
                }
                if (lesson.Id === 'API021' && activity.Kind === 'experiment') {
                    const inputs = page.locator('.experiment-inputs button');
                    await inputs.nth(0).click();
                    await inputs.nth(1).click();
                    await inputs.nth(2).click();
                    await page.locator('.options input').first().check();
                    await button('ثبت جواب').click();
                    await expect(page.locator('.work > div.feedback[role=status]')).toContainText('چند قانون هنوز');
                    await expect.poll(async () => (await stored()).Entries['rest-api/API021/experiment']?.Complete).toBe(false);
                    await button('شروع مجدد دور').click();
                    await expect(inputs.nth(3)).toBeEnabled();
                }
                if (lesson.Id === 'API023' && activity.Kind === 'argument') {
                    const feedback = page.locator('#activity-feedback');
                    const savedOrder = await page.locator('#slot-0 option').evaluateAll(options => options.map(option => option.value));
                    await page.locator('#slot-0').selectOption('0');
                    await page.locator('#slot-1').selectOption('3');
                    await page.locator('#slot-2').selectOption('2');
                    await expect(feedback).toHaveCount(0);
                    await button('ثبت جواب').click();
                    await expect(feedback).toContainText('پس از رسیدن هر دو نوشتن');
                    await expect.poll(async () => (await stored()).Entries['rest-api/API023/argument']?.NeedsReview).toBe(true);
                    assert.equal((await stored()).Entries['rest-api/API023/argument'].Complete, false);
                    await page.reload();
                    await expect(feedback).toContainText('پس از رسیدن هر دو نوشتن');
                    assert.deepEqual(await page.locator('#slot-0 option').evaluateAll(options => options.map(option => option.value)), savedOrder);
                    await expect(page.locator('#slot-1')).toHaveValue('3');
                    const alternate = activity.Puzzle.Cases.filter(test => test.Success)[1];
                    for (const [row, option] of alternate.Input.entries())
                        await page.locator('#slot-' + row).selectOption(String(option));
                    await expect(feedback).toHaveCount(0);
                    await button('ثبت جواب').click();
                    await expect(feedback).toContainText('درست بود.');
                    await expect.poll(async () => (await stored()).Entries['rest-api/API023/argument'].Complete).toBe(true);
                }
                if (lesson.Id === 'API032' && activity.Kind === 'budget') {
                    const cards = page.locator('.options input');
                    const feedback = page.locator('.work > div.feedback[role=status]');
                    await cards.nth(3).check();
                    await button('ثبت جواب').click();
                    await expect(feedback).toContainText('این نیازها هنوز پوشش ندارند: غیبت در B');
                    await page.reload();
                    await expect(feedback).toContainText('این نیازها هنوز پوشش ندارند: غیبت در B');
                    await cards.nth(4).check();
                    await expect(feedback).toHaveCount(0);
                    await expect(page.getByText('1 بیشتر از بودجه', { exact: false })).toBeVisible();
                    await button('ثبت جواب').click();
                    await expect(feedback).toContainText('هزینهٔ طرح 1 واحد از سقف بیشتر است');
                    await expect.poll(async () => (await stored()).Entries['rest-api/API032/budget'].Complete).toBe(false);
                    await cards.nth(4).uncheck();
                    await cards.nth(2).check();
                    await expect(page.getByText('باقی‌مانده: 0', { exact: false })).toBeVisible();
                    await button('ثبت جواب').click();
                    await expect(page.locator('.work > div.feedback[role=status]')).toContainText('درست بود.');
                    await expect.poll(async () => (await stored()).Entries['rest-api/API032/budget'].Complete).toBe(true);
                    await button('شروع مجدد دور').click();
                }
                if (lesson.Id === 'API026' && activity.Kind === 'workshop') {
                    await button('پاسخ کامل').click();
                    await expect(page.locator('#reference-answer .learning-code pre')).toContainText('Invoke-RestMethod');
                    await measure(page, 'REST API workshop reference', layouts);
                    await button('بستن پاسخ کامل').click();
                }
                if (activity.ReferenceFiles && Object.keys(activity.ReferenceFiles).length > 0) {
                    await button('پاسخ کامل').click();
                    await expect(page.locator('#reference-code')).toHaveText(activity.SolutionCode);
                    for (const [file, source] of Object.entries(activity.ReferenceFiles)) {
                        await expect(page.locator(`[data-reference-file=${JSON.stringify(file)}] pre`)).toHaveText(source);
                    }
                    await button('بستن پاسخ کامل').click();
                }
                await solve(activity);
                await expect.poll(async () => (await stored()).Entries[`rest-api/${lesson.Id}/${activity.Id}`]?.Complete).toBe(true);
            }
            await expect(page.getByText('همهٔ چالش‌های این فصل تکمیل شد.')).toBeVisible();
            const next = lessons[unitIndex + 1];
            if (next) await expect(button('واحد بعد: ' + next.Id)).toBeVisible();
            else await expect(page.getByRole('button', { name: /^واحد بعد:/ })).toHaveCount(0);
        }

        await page.goto(base + '/lobby?lesson=API003&activity=0');
        await page.locator('#slot-0').selectOption('0');
        await button('ثبت جواب').click();
        await expect(button('مرور اشتباه‌ها (1)')).toBeVisible();
        await page.goto(base + '/lobby');
        await button('مرور اشتباه‌ها (1)').click();
        await expect(page).toHaveURL(/lesson=API003&activity=0&review=1$/);
        await button('مرور آموزش این چالش').click();
        await expect(page.locator('#teaching-session-title')).toContainText(lessons[2].Sessions[0].Title);
        await page.goto(base + '/code-room?subject=rest-api&chapter=API006');
        await expect(page.locator('#code-subject')).toHaveValue('rest-api');
        await expect(page.locator('#code-problem-title')).toContainText(lessons[5].Activities.at(-1).Title);
        await page.getByText('پاسخ مرجع', { exact: true }).click();
        await expect(page.locator('details[open] .learning-code pre')).toContainText('curl.exe');
        await page.goto(base + '/lobby?view=chapters');
        await page.locator('#phase-filter').selectOption('0');
        await expect(list()).toHaveCount(123);
        await expect(page.locator('.archive-chapters li')).toHaveCount(10);

        const progress = await stored();
        const entries = Object.entries(progress.Entries).filter(([key, value]) => key.startsWith('rest-api/') && value.Complete);
        assert.equal(entries.length, lessons.flatMap(lesson => lesson.Activities).length);
        assert.deepEqual(errors, []);
        assert.deepEqual(layouts.filter(layout => layout.findings.length), []);
        const sessions = lessons.reduce((count, lesson) => count + lesson.Sessions.length, 0);
        console.log(`PASS REST API list, ${sessions} teaching sessions, ${entries.length} activities, save/review, Code Room and C# archive`);
    } finally {
        if (browser) await browser.close();
        server?.close();
    }
})().catch(error => { console.error(error); process.exitCode = 1; });
