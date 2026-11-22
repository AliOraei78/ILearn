const { legacyFile } = require('./curriculum-fixture.cjs');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium, expect } = require(process.env.PLAYWRIGHT_MODULE || 'E:/Products/RightPixel/src/rightpixel-web/node_modules/@playwright/test');
const { measure, enlarged } = require('./layout-checks.cjs');
const postgres = process.argv[2] === 'postgresql';
const subject = postgres ? 'postgresql' : 'sql-fundamentals';
const subjectName = postgres ? /^PostgreSQL/ : /مبانی SQL/;
const lessons = JSON.parse(fs.readFileSync(legacyFile(subject + '.json'), 'utf8'));
const first = lessons[0];
const last = lessons.at(-1);
const server = require('./offline-server.cjs');

(async () => {
    await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
    const base = 'http://127.0.0.1:' + server.address().port;
    const browser = await chromium.launch({ channel: 'chrome', headless: true });
    try {
        const page = await browser.newPage({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });
        const errors = [];
        const layouts = [];
        page.on('pageerror', error => errors.push(error.message));
        const solve = require('./offline-solve.cjs')(page, expect);
        const button = name => page.getByRole('button', { name, exact: true });
        const stored = () => page.evaluate(async () => JSON.parse(await ilearnOffline.read('progress')));
        const list = page.locator('.chapters:not(.archive-chapters)>li');
        const key = (lesson, activity) => `${subject}/${lesson.Id}/${activity.Id}`;

        await page.goto(base);
        await page.locator('#profile-name').fill('آزمون فصل SQL');
        await button('ساخت پروفایل و شروع').click();
        await expect(page).toHaveURL(/\/study$/);
        await page.goto(base + '/lobby');
        await page.getByRole('button', { name: subjectName }).click();
        const subjectUrl = new RegExp('view=chapters&subject=' + subject + '$');
        await expect(page).toHaveURL(subjectUrl);
        await expect(list).toHaveCount(lessons.filter(lesson => lesson.Phase === 1).length);
        await page.locator('#phase-filter').selectOption('0');
        await expect(list).toHaveCount(lessons.length);
        await expect(page.locator('.archive-chapters')).toHaveCount(0);
        await measure(page, 'SQL chapter list', layouts);
        await page.locator('#chapter-search').fill(first.Id);
        await expect(list).toHaveCount(1);
        await list.first().getByRole('button').click();
        if (postgres) {
            await expect(page.locator('.summary pre').first()).toContainText('name: ilearn-pg-lab');
            await enlarged(page, 'PostgreSQL setup at enlarged text', layouts);
        }
        await button('جلسهٔ بعد').click();
        await page.reload();
        await expect(page.locator('#teaching-session-count')).toContainText('جلسه 2');
        await expect(page.locator('.summary pre').first()).toContainText(
            postgres ? 'SELECT count(*) AS title_count FROM library.titles' : 'CREATE TABLE titles');
        if (!postgres) await enlarged(page, 'SQL setup at enlarged text', layouts);
        await button('فهرست فصل‌ها').click();
        await expect(page).toHaveURL(subjectUrl);

        for (const [index, lesson] of lessons.entries()) {
            await page.goto(base + '/lobby?lesson=' + lesson.Id + '&view=intro&session=1');
            for (const [position, session] of lesson.Sessions.entries()) {
                await expect(page.locator('#teaching-session-title')).toContainText(session.Title);
                await expect(page.getByRole('radio')).toHaveCount(0);
                if (position === 0) await button('جلسهٔ بعد').click();
            }
            await button('شروع چالش‌ها').click();
            for (const [position, activity] of lesson.Activities.entries()) {
                await page.locator('#activity-picker').selectOption(String(position));
                await expect(page.locator('#activity-title')).toContainText(activity.Title);
                const entryKey = key(lesson, activity);
                const rank = page.locator('#player-level-progress');
                let oldCredit;
                if (activity.ContentVersion) {
                    await expect.poll(async () => (await stored()).Positions[lesson.Id]).toBe(position);
                    await page.evaluate(async ([entryKey, rowAnswer]) => {
                        const progress = JSON.parse(await ilearnOffline.read('progress'));
                        progress.Entries[entryKey] = {
                            Complete: true, Answers: [rowAnswer ? '0:0' : '0'],
                            Feedback: 'درست بود. توضیح قبلی', FullAnswer: 'پاسخ قبلی', Source: 'پاسخ‌نامه'
                        };
                        await ilearnOffline.saveProgress(JSON.stringify(progress));
                    }, [entryKey, activity.Kind === 'slots']);
                    await page.reload();
                    await expect(page.locator('.challenge-reward')).toContainText('امتیاز تکمیل قبلی محفوظ است');
                    await expect(page.locator('#activity-feedback')).toHaveCount(0);
                    await expect(page.locator('.options input:checked')).toHaveCount(0);
                    if (activity.Kind === 'slots') await expect(page.locator('#slot-0')).toHaveValue('');
                    oldCredit = await rank.getAttribute('value');
                }
                if (index === 0 && position === 0) {
                    const first = activity.Answers.find(answer => answer.startsWith('0:')).split(':')[1];
                    await page.locator('#slot-0').selectOption(first);
                    await button('ثبت جواب').click();
                    const feedback = page.locator('.work > div.feedback');
                    await expect(feedback).toContainText('پاسخ همهٔ ردیف‌ها');
                    for (const answer of activity.Answers.filter(answer => !answer.startsWith('0:'))) {
                        const [row, option] = answer.split(':').map(Number);
                        await page.locator('#slot-' + row).selectOption(String((option + 1) % activity.Options.length));
                    }
                    await button('ثبت جواب').click();
                    await expect(feedback).toContainText('1 از ' + activity.Rows.length + ' پاسخ درست است');
                    await page.reload();
                    await expect(feedback).toContainText('1 از ' + activity.Rows.length + ' پاسخ درست است');
                    await page.locator('#slot-0').selectOption('');
                    await expect(feedback).toHaveCount(0);
                }
                if (lesson.Id === 'SQL003' && activity.Kind === 'repair') {
                    await button('آزمایش تعمیر').click();
                    await expect(page.locator('.test-results li').first()).toContainText('رد');
                    await button('ثبت جواب').click();
                    await expect(page.locator('.work > div.feedback')).toContainText('تست‌های ردشده');
                }
                if (lesson.Id === 'PG05' && activity.Kind === 'counterexample') {
                    await expect(page.locator('.options bdi').first()).toHaveText(activity.Options[0]);
                    await page.locator('.options input').first().check();
                    await button('آزمایش نمونه').click();
                    await expect(page.locator('.puzzle-controls div.feedback')).toContainText('همان روز UTC');
                    await button('ثبت جواب').click();
                    await expect(page.locator('.work > div.feedback')).toContainText('هنوز درست نیست');
                }
                if (lesson.Id === 'SQL004' && activity.Kind === 'counterexample') {
                    await page.locator('.options input').nth(1).check();
                    await button('آزمایش نمونه').click();
                    await button('ثبت جواب').click();
                    await expect(page.locator('.work > div.feedback')).toContainText('هنوز درست نیست');
                    await page.locator('.options input').nth(2).check();
                    await button('آزمایش نمونه').click();
                    await expect(page.locator('.sample-active')).toContainText('نتیجه را نامعلوم می‌گذارد');
                }
                if (lesson.Id === 'SQL012' && activity.Kind === 'repair') {
                    await page.locator('#slot-0').selectOption('2');
                    await button('آزمایش تعمیر').click();
                    await expect(page.locator('.test-results li')).toHaveText([
                        /عضو دارای امانت قدیمی و تازه.*قبول/,
                        /عضوی که فقط امانت قدیمی دارد.*رد/,
                        /عضو بی‌سابقه.*قبول/,
                    ]);
                    await button('ثبت جواب').click();
                    await expect(page.locator('.work > div.feedback')).toContainText('تست‌های ردشده');
                }
                if (lesson.Id === 'PG07' && activity.Kind === 'counterexample') {
                    await page.locator('.options input').nth(0).check();
                    await button('آزمایش نمونه').click();
                    await button('ثبت جواب').click();
                    await expect(page.locator('.work > div.feedback')).toContainText('هنوز درست نیست');
                    await page.locator('.options input').nth(2).check();
                    await button('آزمایش نمونه').click();
                    await expect(page.locator('.sample-active')).toContainText('عنوان دیده‌نشده جا می‌افتد');
                }
                if (lesson.Id === 'PG11' && activity.Kind === 'choice') {
                    const expression = page.locator('.options bdi').filter({ hasText: /^metadata ->> 'subtitle' IS NOT NULL$/ });
                    await expect(expression).toHaveAttribute('dir', 'ltr');
                }
                if (lesson.Id === 'SQL019' && activity.Kind === 'experiment') {
                    const inputs = page.locator('.experiment-inputs button');
                    const policies = page.locator('.options input');
                    const feedback = page.locator('#activity-feedback');
                    await inputs.nth(0).click();
                    await inputs.nth(2).click();
                    await policies.nth(2).check();
                    await button('ثبت جواب').click();
                    await expect(feedback).toContainText('چند قانون هنوز با نتیجه‌ها سازگارند');
                    await expect.poll(async () => (await stored()).Entries[entryKey].GameState.History).toEqual([0, 2]);
                    await page.reload();
                    await expect(inputs.nth(2)).toBeDisabled();
                    await expect(page.locator('.experiment-notes li')).toHaveCount(2);
                    await expect(feedback).toContainText('چند قانون هنوز');
                    await expect.poll(async () => (await stored()).Entries[entryKey].NeedsReview).toBe(false);
                    await measure(page, 'SQL019 ambiguous experiment', layouts);
                    await button('شروع مجدد دور').click();
                    await inputs.nth(1).click();
                    await inputs.nth(2).click();
                    await policies.nth(1).check();
                    await button('ثبت جواب').click();
                    await expect(feedback).toContainText('نتیجهٔ آزمایش 2');
                    await policies.nth(2).check();
                    await button('ثبت جواب').click();
                    await expect(feedback).toContainText('درست بود.');
                    await button('شروع مجدد دور').click();
                }
                if (lesson.Id === 'PG16' && activity.Kind === 'simulation') {
                    const moves = page.locator('.puzzle-controls .options button');
                    const status = page.locator('.game-stage [role=status]');
                    const feedback = page.locator('#activity-feedback');
                    for (const move of [0, 4, 1]) await moves.nth(move).click();
                    await expect(status).toContainText('منتظر ۱۰۲');
                    await moves.nth(3).click();
                    await expect(status).toContainText('40P01');
                    await expect(status).toBeFocused();
                    await button('ثبت جواب').click();
                    await expect(feedback).toContainText('هنوز درست نیست.');
                    await expect.poll(async () => (await stored()).Entries[entryKey].GameState.History).toEqual([0, 4, 1, 3]);
                    await page.reload();
                    await expect(status).toContainText('40P01');
                    await measure(page, 'PG16 deadlock simulation', layouts);
                    await button('برگشت آخرین حرکت').click();
                    await expect(status).toContainText('منتظر ۱۰۲');
                    await button('شروع مجدد دور').click();
                    for (const move of [0, 3, 1, 2]) await moves.nth(move).click();
                    await expect(status).toContainText('B قفل ۱۰۱');
                    await expect(status).not.toContainText('منتظر');
                    await moves.nth(4).click();
                    await moves.nth(5).click();
                    await button('ثبت جواب').click();
                    await expect(feedback).toContainText('درست بود.');
                    await button('شروع مجدد دور').click();
                }
                if (lesson.Id === last.Id && activity.Kind === 'workshop') {
                    await button('پاسخ کامل').click();
                    await expect(page.locator('#reference-code')).toHaveText(activity.SolutionCode);
                    if (postgres) await expect(page.locator('[data-reference-file="session-b.sql"] pre')).toContainText('library.borrow_copy');
                    await measure(page, 'SQL final reference and setup', layouts);
                    await button('بستن پاسخ کامل').click();
                }
                await solve(activity);
                await expect.poll(async () => (await stored()).Entries[entryKey]?.Complete).toBe(true);
                if (activity.ContentVersion) {
                    await expect(rank).toHaveAttribute('value', oldCredit);
                    await expect.poll(async () => (await stored()).Entries[entryKey]?.ContentVersion).toBe(activity.ContentVersion);
                    await expect.poll(async () => (await stored()).Entries[entryKey].Feedback).toMatch(/^درست بود/);
                    const replayed = (await stored()).Entries[entryKey];
                    assert.equal(replayed.FullAnswer, '');
                    assert.equal(replayed.NeedsReview, false);
                }
            }
            await expect(page.getByText('همهٔ چالش‌های این فصل تکمیل شد.')).toBeVisible();
            if (index + 1 < lessons.length) await expect(button('واحد بعد: ' + lessons[index + 1].Id)).toBeVisible();
        }

        const revisedKey = `${subject}/${postgres ? 'PG16' : 'SQL019'}/challenge-2`;
        assert.equal(await page.evaluate(async key => {
            const backup = {
                Format: 'ILearn.Offline', Version: 1, Profile: JSON.parse(await ilearnOffline.read('profile')),
                Progress: JSON.parse(await ilearnOffline.read('progress'))
            };
            ilearnOffline.validateBackup(JSON.stringify(backup));
            backup.Progress.Entries[key].ContentVersion = -1;
            try { ilearnOffline.validateBackup(JSON.stringify(backup)); }
            catch { return true; }
            return false;
        }, revisedKey), true);

        await page.goto(base + '/lobby?lesson=' + first.Id + '&activity=0');
        for (let position = 0; position < first.Activities[0].Rows.length; position++)
            await page.locator('#slot-' + position).selectOption('0');
        await button('ثبت جواب').click();
        await expect(button('مرور اشتباه‌ها (1)')).toBeVisible();
        await page.goto(base + '/lobby');
        await button('مرور اشتباه‌ها (1)').click();
        await expect(page).toHaveURL(new RegExp('lesson=' + first.Id + '&activity=0&review=1$'));
        await button('مرور آموزش این چالش').click();
        await expect(page.locator('#teaching-session-title')).toContainText(first.Sessions[0].Title);

        await page.goto(base + '/lobby?view=chapters');
        await page.locator('#phase-filter').selectOption('0');
        await expect(list).toHaveCount(123);
        await expect(page.locator('.archive-chapters li')).toHaveCount(10);
        await page.goto(base + '/lobby?view=chapters&subject=rest-api');
        await page.locator('#phase-filter').selectOption('0');
        await expect(list).toHaveCount(42);
        if (postgres) {
            await page.goto(base + '/lobby?view=chapters&subject=sql-fundamentals');
            await page.locator('#phase-filter').selectOption('0');
            await expect(list).toHaveCount(36);
        }
        await page.goto(base + '/code-room');
        await expect(page.locator('#code-subject option[value="' + subject + '"]')).toHaveCount(0);
        assert.deepEqual(layouts.filter(layout => layout.findings.length), []);
        assert.deepEqual(errors, []);
        const sessions = lessons.reduce((total, lesson) => total + lesson.Sessions.length, 0);
        const activities = lessons.reduce((total, lesson) => total + lesson.Activities.length, 0);
        console.log(`PASS ${subject}: ${lessons.length} units, ${sessions} teaching sessions, ${activities} activities, saved progress and mobile layout (${layouts.length} checks)`);
    } finally {
        await browser.close();
    }
})().catch(error => {
    console.error(error);
    process.exitCode = 1;
}).finally(() => server.close());
