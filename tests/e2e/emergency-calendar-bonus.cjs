const assert = require('node:assert/strict');
const { once } = require('node:events');
const { mkdir, writeFile } = require('node:fs/promises');
const { gunzipSync } = require('node:zlib');
const path = require('node:path');
const { chromium, expect } = require(process.env.PLAYWRIGHT_MODULE || 'E:/Products/RightPixel/src/rightpixel-web/node_modules/@playwright/test');
const { measure, enlarged } = require('./layout-checks.cjs');
const server = require('./offline-server.cjs');

const output = path.resolve(process.env.ILEARN_UI_REPORT_ROOT || 'artifacts/emergency-calendar-qa');
const mobile = { width: 390, height: 844 };
const tablet = { width: 768, height: 1024 };
const desktop = { width: 1366, height: 900 };
const layouts = [], errors = [], steps = [];

async function solveQuestions(page, questions) {
    const normText = value => value.replace(/`/g, '').replace(/\s+/g, ' ').trim();
    for (const [index, question] of questions.entries()) {
        const field = page.locator('fieldset.study-question').nth(index);
        const kind = question.Kind || (question.Options ? 'choice' : 'number');
        if (kind === 'choice') {
            await field.locator(`input[value="${question.Answer}"]`).check();
        } else if (kind === 'multi-choice') {
            for (const ans of question.Answer.split(','))
                await field.locator(`input[value="${ans}"]`).check();
        } else if (kind === 'bug-line') {
            await field.locator(`input[value="${question.Answer}"]`).check();
        } else if (kind === 'order') {
            const wanted = question.Answer.split(',').map(i => normText(question.Options[Number(i)]));
            for (let targetPos = 0; targetPos < wanted.length; targetPos++) {
                while (true) {
                    const texts = await field.locator('.order-item .order-text').allInnerTexts();
                    const currentPos = texts.findIndex(t => normText(t) === wanted[targetPos]);
                    assert.ok(currentPos >= targetPos, `Order item not found: ${wanted[targetPos]}`);
                    if (currentPos === targetPos) break;
                    await field.getByRole('button', { name: `انتقال مورد ${currentPos + 1} به بالا`, exact: true }).click();
                }
            }
        } else if (kind === 'code-fix') {
            await field.locator('textarea').fill(question.Answer);
        } else {
            await field.locator('input').fill(question.Answer);
        }
    }
}

async function audit(page, base) {
    const record = message => { steps.push(message); console.log('PASS ' + message); };
    async function inspect(name, screenshot = false, fullPage = false) {
        await measure(page, name, layouts);
        await enlarged(page, name, layouts);
        if (screenshot) {
            for (const size of [mobile, tablet, desktop]) {
                await page.setViewportSize(size);
                await page.evaluate(() => scrollTo(0, 0));
                await page.screenshot({ path: path.join(output, `${name}-${size.width}.png`), fullPage });
            }
            await page.setViewportSize(desktop);
        }
    }

    const packResp = await fetch(base + '/curriculum.pack');
    assert.ok(packResp.ok);
    const content = JSON.parse(gunzipSync(Buffer.from(await packResp.arrayBuffer()))).Content;

    await page.goto(base);
    await expect(page.locator('#profile-name')).toBeVisible({ timeout: 30000 });
    await page.locator('#profile-name').fill('کاربر آزمون تقویم و اضطراری');
    await page.getByRole('button', { name: 'ساخت پروفایل و شروع' }).click();
    await expect(page).toHaveURL(base + '/study');

    // Configure C# Core + 30 min normal budget & verify settings UI fixes
    await expect(page.locator('#study-emergency-minutes')).toHaveValue('10');
    await expect(page.locator('.study-course-card[data-course-id="dev-foundations"]')).toHaveAttribute('aria-pressed', 'true');
    await page.locator('.study-course-card[data-course-id="csharp-core"]').click();
    await page.locator('.study-course-card[data-course-id="dev-foundations"]').click();
    await expect(page.locator('.study-course-card[data-course-id="csharp-core"]')).toHaveAttribute('aria-pressed', 'true');
    await inspect('settings-fixed', true, true);
    await page.locator('.study-preset-btn', { hasText: '۳۰ دقیقه' }).click();
    await page.getByRole('button', { name: 'ذخیرهٔ برنامه', exact: true }).click();
    await expect(page.locator('#course-placement-title')).toBeVisible();
    await page.getByRole('button', { name: 'تازه‌کارم · شروع مستقیم از ابتدا', exact: true }).click();
    await expect(page.locator('#study-today-title')).toBeVisible();

    // 0. Outside-path study BEFORE completing daily normal plan must NOT award extra XP or tick Today
    await page.goto(base + '/study?section=paths&unit=RAJ00');
    await page.locator('li[data-study-unit="RAJ00"]').getByRole('button', { name: /(?:شروع رسمی|ادامهٔ رسمی|ادامهٔ معارفه|ادامهٔ آموزش)/ }).click();
    await expect(page.locator('#course-placement-title')).toBeVisible();
    await page.getByRole('button', { name: 'تازه‌کارم · شروع مستقیم از ابتدا', exact: true }).click();
    await expect(page.locator('#study-today-title')).toBeVisible();
    await page.goto(base + '/study?section=paths&unit=RAJ00');
    await page.locator('li[data-study-unit="RAJ00"]').getByRole('button', { name: /(?:شروع رسمی|ادامهٔ رسمی|ادامهٔ معارفه و نقشهٔ فصل|ادامهٔ آموزش) \(خارج از برنامهٔ روزانه\)/ }).click();
    await expect(page.locator('.chapter-briefing')).toBeVisible();
    await page.getByRole('button', { name: 'شروع درس اول فصل', exact: true }).click();
    await expect(page.locator('.chapter-briefing')).toHaveCount(0);
    await expect(page.locator('.study-main .feedback').first()).toContainText('معارفهٔ فصل تمام شد');
    await expect(page.locator('.study-main .feedback').first()).not.toContainText('تمرین مازاد');
    await page.getByRole('button', { name: 'ذخیره و بازگشت', exact: true }).click();
    await page.goto(base + '/study?section=calendar');
    await expect(page.locator('.calendar-day[aria-current=date] .calendar-check')).toHaveCount(0);
    await expect(page.locator('.calendar-day[aria-current=date] .calendar-extra-dot')).toHaveCount(0);
    await page.goto(base + '/study');
    record('outside-path completion before daily budget does not prematurely grant extra XP or tick Today');

    // 1. Activate Emergency Mode (default 10 minutes) from Today page
    const emergencyBtn = page.locator('.study-today-actions .emergency-toggle-btn');
    await expect(emergencyBtn).toContainText('تایم اضطراری');
    await expect(emergencyBtn).toContainText('۱۰ دقیقه');
    await expect(page.locator('.study-today-actions button', { hasText: 'تقویم شمسی' })).toBeVisible();
    await emergencyBtn.click();

    // Button must rename to 'فعال‌سازی برنامهٔ عادی' without competing solid-mint .primary class
    await expect(emergencyBtn).toHaveText('فعال‌سازی برنامهٔ عادی');
    assert.ok(!(await emergencyBtn.evaluate(el => el.classList.contains('primary'))),
        'Emergency active toggle must not reuse solid .primary class');
    await expect(page.locator('.study-budget-stat')).toContainText('۰');
    await expect(page.locator('.study-budget-stat')).toContainText('۱ گام');
    await expect(page.locator('.study-plan-meta')).toContainText('۱۰ دقیقه');
    await expect(page.locator('.study-next')).toContainText('تخمین حدود');
    await inspect('today-emergency', true);

    // Pausing in Emergency Mode WITHOUT completing the allocated lesson must NOT tick the day
    await page.locator('.study-next .primary').click();
    await expect(page.locator('#study-session-title')).toBeVisible();
    await page.waitForTimeout(1200);
    await page.getByRole('button', { name: 'ذخیره و بازگشت', exact: true }).click();
    await expect(page).toHaveURL(base + '/study');
    await expect(page.locator('.study-bonus-banner')).toHaveCount(0);
    await expect(page.locator('.study-budget-stat')).toContainText('۰');
    await page.goto(base + '/study?section=calendar');
    await expect(page.locator('.calendar-day[aria-current=date] .calendar-check')).toHaveCount(0);
    await page.goto(base + '/study');

    // Complete 1st step (ChapterBriefing on CSJ00) in Emergency Mode -> ticks emergency day cleanly
    await page.locator('.study-next .primary').click();
    await expect(page.locator('#study-session-title')).toBeVisible();
    await page.getByRole('button', { name: 'شروع درس اول فصل', exact: true }).click();
    await expect(page).toHaveURL(base + '/study');

    await expect(page.locator('.study-main .feedback').first()).toContainText('برنامهٔ امروزت تیک خورد ✓');
    await expect(page.locator('.study-main .feedback button.primary')).toHaveCount(0);
    await expect(page.locator('.study-empty-diagnosis')).toContainText('درس اضطراری امروز تکمیل شد ✓');
    await expect(page.locator('.study-bonus-banner')).toBeVisible();
    await expect(page.locator('.study-budget-stat')).toContainText('✓ تکمیل شد');
    await expect(page.locator('.study-bonus-banner button', { hasText: 'تمرین مازاد بعدی' })).toHaveCount(0);
    await inspect('today-notice-fixed', true);
    record('emergency mode requires completing the allocated lesson (pausing never ticks prematurely) with zero duplicate CTAs');

    // 2. Customize Emergency Minutes from Settings while active -> syncs Today immediately, then customize inline & restore normal mode
    await page.goto(base + '/study?section=settings');
    await page.locator('#study-emergency-minutes').fill('4');
    await page.getByRole('button', { name: 'ذخیرهٔ برنامه', exact: true }).click();
    await expect(page.locator('.study-plan-meta')).toContainText('۴ دقیقه');
    await expect(page.locator('.emergency-config')).toHaveCount(0);

    await page.goto(base + '/study?section=settings');
    await page.locator('#study-emergency-minutes').fill('5');
    await page.getByRole('button', { name: 'ذخیرهٔ برنامه', exact: true }).click();
    await expect(page.locator('.study-plan-meta')).toContainText('۵ دقیقه');

    // Restore normal plan via 'فعال‌سازی برنامهٔ عادی' -> expands today's curriculum to 30m and clears emergency completion until normal lessons finish
    await page.locator('.study-today-actions .emergency-toggle-btn').click();
    await expect(emergencyBtn).toContainText('تایم اضطراری');
    await expect(emergencyBtn).toContainText('۵ دقیقه');
    await expect(page.locator('.study-plan-meta')).toContainText('۳۰ دقیقه');
    await expect(page.locator('.study-bonus-banner')).toHaveCount(0);
    await expect(page.locator('.study-next')).toBeVisible();
    await expect(page.locator('.study-day-panels .study-list li.is-completed')).toHaveCount(1);
    record('restoring normal 30-min plan updates today curriculum and un-ticks until newly added lessons complete');

    // 2b. Complete CSJ00 Lesson 0 to ensure Sessions[0] exists, then verify slow-learner (>45 logged minutes) never locks out remaining lessons,
    //     and outside-path official study before completion does not shrink the active plan or earn extra XP yet
    await page.locator('.study-next .primary').click();
    await expect(page.locator('#study-session-title')).toBeVisible();
    await page.getByRole('button', { name: 'پایان این درس و گام بعد', exact: true }).click();
    await expect(page.locator('.study-main .feedback').first()).toContainText(/ثبت شد|ذخیره شد/);
    await page.getByRole('button', { name: 'ذخیره و بازگشت', exact: true }).click();
    await expect(page).toHaveURL(base + '/study');
    await page.evaluate(async () => {
        const p = JSON.parse(await ilearnOffline.read('progress'));
        const s0 = p.Study.Topics.CSJ00.Sessions.find(s => s.Stage === 0);
        s0.Seconds = 2700; // 45 real minutes on a 30-minute daily parameter
        await ilearnOffline.write('progress', JSON.stringify(p));
    });
    await page.reload();
    await expect(page.locator('.study-plan-meta')).toContainText('۴۵ دقیقه');
    await expect(page.locator('.study-next .primary')).toBeVisible();
    await expect(page.locator('.study-bonus-banner')).toHaveCount(0);

    await page.goto(base + '/study?section=paths&unit=RAJ00');
    await page.locator('li[data-study-unit="RAJ00"]').getByRole('button', { name: /(?:شروع رسمی|ادامهٔ رسمی|ادامهٔ آموزش) \(خارج از برنامهٔ روزانه\)/ }).click();
    await expect(page.locator('#study-session-title')).toBeVisible();
    await page.getByRole('button', { name: 'پایان این درس و گام بعد', exact: true }).click();
    await expect(page.locator('.study-main .feedback').first()).toContainText(/ثبت شد|ذخیره شد/);
    await expect(page.locator('.study-main .feedback').first()).not.toContainText('تمرین مازاد');
    await expect(page).toHaveURL(base + '/study');
    await expect(page.locator('.study-bonus-banner')).toHaveCount(0);
    record('slow learner exceeding time parameter keeps remaining lessons unlocked and outside-path study waits for daily completion');

    // 3. Re-enable emergency mode (5m: CSJ00 already satisfied 5m plan), verify outside-path Extra XP & 'ادامهٔ فوری' button
    await emergencyBtn.click();
    await expect(emergencyBtn).toHaveText('فعال‌سازی برنامهٔ عادی');

    await page.goto(base + '/study?section=paths&unit=RAJ00');
    await page.locator('li[data-study-unit="RAJ00"]').getByRole('button', { name: /(?:شروع رسمی|ادامهٔ رسمی|ادامهٔ آموزش) \(خارج از برنامهٔ روزانه\)/ }).click();
    await expect(page.locator('#study-session-title')).toBeVisible();
    await page.getByRole('button', { name: 'پایان این درس و گام بعد', exact: true }).click();
    await expect(page).toHaveURL(base + '/study');

    const continueNoticeBtn = page.locator('.study-main .feedback button', { hasText: 'ادامهٔ فوری' });
    await expect(continueNoticeBtn).toBeVisible();
    const btnBox = await continueNoticeBtn.boundingBox();
    assert.ok(btnBox && btnBox.height >= 43 && btnBox.height <= 60,
        `Expected crisp single-line notice button height (43..60px), got ${btnBox?.height}`);
    await continueNoticeBtn.click();
    await expect(page.locator('#study-session-title')).toContainText('آزمایشگاه عملی');
    await page.waitForTimeout(1100);
    await page.getByRole('button', { name: 'ذخیره و بازگشت', exact: true }).click();
    await expect(page).toHaveURL(base + '/study');
    record('outside-path notice button has crisp single-line height (43..60px) and launches next part cleanly');

    // 4. Navigate to Shamsi calendar via Today button -> test logged duration, lesson count, month navigation sync, and weekly view
    await page.locator('.study-today-actions button', { hasText: 'تقویم شمسی' }).click();
    await expect(page).toHaveURL(base + '/study?section=calendar');
    const todayCell = page.locator('.calendar-day[aria-current=date]');
    await expect(todayCell).toBeVisible();
    await expect(todayCell.locator('.calendar-check')).toHaveText('✓');
    await expect(page.locator('.calendar-day-detail')).toContainText('۱ از ۱ گام');
    await expect(page.locator('.calendar-day-detail')).toContainText('۴۵ دقیقه مطالعه');
    await expect(page.locator('.study-calendar-stats')).toContainText('۱ روز');
    await expect(page.locator('.study-calendar-stats')).toContainText('مازاد');
    await inspect('calendar-shamsi-month', true);

    const currentMonthDetail = await page.locator('.calendar-day-detail h4').innerText();
    await page.getByRole('button', { name: 'ماه بعد' }).click();
    const nextMonthTitle = await page.locator('.calendar-month-bar h3').innerText();
    const nextMonthName = nextMonthTitle.split(' ')[0];
    await expect(page.locator('.calendar-day-detail h4')).toContainText(nextMonthName);
    await page.getByRole('button', { name: 'ماه جاری' }).click();
    await expect(page.locator('.calendar-day-detail h4')).toHaveText(currentMonthDetail);

    await page.getByRole('button', { name: 'نمای هفتگی' }).click();
    const weekToday = page.locator('.study-calendar.is-weekly [aria-current=date]');
    await expect(weekToday.locator('.calendar-check')).toHaveText('✓');
    await expect(weekToday).toContainText('۱ از ۱ گام');
    await inspect('calendar-shamsi-week', true);
    record('Shamsi calendar shows lesson completion ratio, logged duration, and keeps selected day synced across month navigation');

    // 5. Extra practice encouragement: complete RAJ00-LAB-01 outside active path AFTER day completion -> +15 XP extra -> badge, ★ مازاد
    await page.goto(base + '/study?section=paths&unit=RAJ00');
    await page.locator('li[data-study-unit="RAJ00"]').getByRole('button', { name: /^(?:شروع رسمی|ادامهٔ آزمایشگاه|ادامهٔ آموزش)/ }).click();
    await expect(page.locator('.practical-lab')).toBeVisible();
    await page.locator('.is-primm-predict textarea').fill('حدس می‌زنم محاسبهٔ تخفیف REST با decimal دقیق شود');
    for (const cb of await page.locator('.lab-checkpoints input[type="checkbox"]').all())
        await cb.check();
    await page.getByRole('button', { name: 'تکمیل آزمایشگاه و ادامه', exact: true }).click();
    await expect(page.locator('.study-main .feedback').first()).toContainText('۱۵');
    await expect(page.locator('.study-main .feedback').first()).toContainText('تمرین مازاد');

    await page.goto(base + '/study');
    await expect(page.locator('.study-bonus-banner')).toContainText('۳۰');
    await inspect('today-bonus', true);

    await page.goto(base + '/study?section=calendar');
    await expect(page.locator('.calendar-day[aria-current=date] .calendar-extra-dot')).toContainText('مازاد');

    await page.goto(base + '/study?section=progress');
    await page.locator('details.study-badges-section summary').click();
    await expect(page.locator('.study-badge-card.is-earned')).toHaveCount(1);
    await expect(page.locator('.study-badge-card.is-earned')).toContainText('فراتر از برنامه');
    await expect(page.locator('.study-stats')).toContainText('۱ روز از ۷ روز اخیر');
    await inspect('progress-badges', true);
    record('extra encouragement records +30 XP, unlocks milestone badge, and shows 7-day recent completion');

    // 6. Inspect fixed Chapter Hub, NotFound routes, Job-Ready Simulator, and Tutor Chat
    await page.goto(base + '/study?section=lesson&unit=CSJ00');
    await expect(page.locator('#chapter-preview-title')).toBeVisible();
    await inspect('chapter-hub-fixed', true);

    for (const removed of ['/code-room', '/interview', '/lobby']) {
        await page.goto(base + removed);
        await expect(page.getByRole('heading', { name: 'صفحه پیدا نشد' })).toBeVisible();
        await expect(page.locator('a[href="/study"]')).toBeVisible();
    }
    await expect(page.locator('#game-navigation a[href*="section=reference"]')).toHaveCount(0);

    await page.goto(base + '/study?section=lesson&unit=CSJ01');
    await expect(page.locator('#chapter-preview-title')).toBeVisible();
    await inspect('job-ready-hub-fixed', true);

    await page.getByRole('button', { name: 'گفت‌وگو با مربی هوش مصنوعی' }).click();
    await expect(page.locator('#tutor-chat-panel:modal')).toBeVisible();
    await inspect('tutor-fixed', true);
    record('all updated UI views pass layout, overflow, overlap, and 200% zoom checks');
}

(async () => {
    await mkdir(output, { recursive: true });
    server.listen(0, '127.0.0.1');
    await once(server, 'listening');
    const browser = await chromium.launch({ headless: true, channel: 'chrome' });
    try {
        const page = await browser.newPage({ viewport: desktop });
        page.on('pageerror', error => errors.push(error.message));
        page.on('dialog', dialog => { errors.push('Unexpected script dialog'); dialog.dismiss(); });
        page.on('response', response => {
            if (response.status() >= 400) errors.push(`${response.status()} ${response.url()}`);
        });
        await audit(page, 'http://127.0.0.1:' + server.address().port);
        assert.deepEqual(layouts.filter(row => row.findings.length), []);
        assert.deepEqual(errors, []);
        console.log('ALL EMERGENCY, SHAMSI CALENDAR, BONUS, AND UI AUDIT CHECKS PASSED');
    } finally {
        await writeFile(path.join(output, 'emergency-calendar-report.json'),
            JSON.stringify({ layouts, steps, errors }, null, 2));
        await browser.close();
    }
})().catch(error => {
    console.error(error);
    process.exitCode = 1;
}).finally(() => server.close());
