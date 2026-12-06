const assert = require('node:assert/strict');
const { once } = require('node:events');
const { mkdir, writeFile } = require('node:fs/promises');
const { gunzipSync } = require('node:zlib');
const path = require('node:path');
const { chromium, expect } = require(process.env.PLAYWRIGHT_MODULE || 'E:/Products/RightPixel/src/rightpixel-web/node_modules/@playwright/test');
const { measure, enlarged } = require('./layout-checks.cjs');
const server = require('./offline-server.cjs');

const output = path.resolve(process.env.ILEARN_UI_REPORT_ROOT || 'artifacts/study-access-qa');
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
    async function inspect(name, screenshot = false) {
        await measure(page, name, layouts);
        await enlarged(page, name, layouts);
        if (screenshot) {
            for (const size of [mobile, desktop]) {
                await page.setViewportSize(size);
                await page.evaluate(() => scrollTo(0, 0));
                await page.screenshot({ path: path.join(output, `${name}-${size.width}.png`), fullPage: false });
            }
            await page.setViewportSize(desktop);
        }
    }

    const packResp = await fetch(base + '/curriculum.pack');
    assert.ok(packResp.ok);
    const content = JSON.parse(gunzipSync(Buffer.from(await packResp.arrayBuffer()))).Content;

    await page.goto(base);
    await expect(page.locator('#profile-name')).toBeVisible({ timeout: 30000 });
    await page.locator('#profile-name').fill('کاربر آزمون جامع دسترسی');
    await page.getByRole('button', { name: 'ساخت پروفایل و شروع' }).click();
    await expect(page).toHaveURL(base + '/study');

    // 1. Settings: verify Core-only selection (zero legacy picker cards or archive notice)
    await expect(page.locator('.study-reference-picker')).toHaveCount(0);
    await expect(page.locator('.study-course-card[data-course-id="csharp-core"]')).toHaveAttribute('aria-pressed', 'true');
    await expect(page.locator('.study-settings-archive-note')).toHaveCount(0);
    await expect(page.locator('#game-navigation a[href*="section=reference"]')).toHaveCount(0);
    await inspect('settings-core-only', true);
    record('settings hides legacy archive controls and renders Core paths cleanly');

    // 2. Configure Core track with 60-min budget -> verify projected multi-step daily schedule (through CSJ00 and CSJ01 simulator)
    await page.locator('.study-preset-btn', { hasText: '60 دقیقه' }).click();
    await page.getByRole('button', { name: 'ذخیرهٔ برنامه', exact: true }).click();
    await expect(page.locator('#course-placement-title')).toBeVisible();
    await page.getByRole('button', { name: 'تازه‌کارم · شروع مستقیم از ابتدا (بدون آزمون)', exact: true }).click();
    await expect(page.locator('#study-today-title')).toBeVisible();
    const plannedItemsCount = await page.locator('.study-day-panels .study-list > li').count();
    assert.ok(plannedItemsCount >= 4, `Expected multi-step daily projection (>=4 follow-up items), got ${plannedItemsCount}`);
    await expect(page.locator('.study-day-panels')).toContainText('بخش 2 از 4');
    await expect(page.locator('.study-day-panels')).toContainText('تمرین');
    await expect(page.locator('.study-day-panels')).toContainText('شبیه‌ساز مصاحبه');
    await inspect('today-projected-plan', true);
    record('priority-first multi-step daily schedule projection fills daily budget across primer and interview simulator');

    // 3. Open session resume after pause on tight 2-minute budget (no lockout)
    await page.goto(base + '/study?section=calendar');
    await page.locator('#study-today-minutes').fill('2');
    await page.getByRole('button', { name: 'ذخیرهٔ زمان امروز', exact: true }).click();
    await page.goto(base + '/study?section=paths&unit=CSJ00');
    await page.getByRole('button', { name: 'شروع درس', exact: true }).click();
    await expect(page.locator('#study-session-title')).toContainText('آموزش');
    await page.waitForTimeout(1200);
    await page.getByRole('button', { name: 'بازگشت / ذخیره و ادامه در زمان دیگر', exact: true }).click();
    await expect(page).toHaveURL(base + '/study');
    await expect(page.locator('.study-next .primary')).toHaveText('ادامه');
    await page.locator('.study-next .primary').click();
    await expect(page.locator('#study-session-title')).toContainText('آموزش');
    await page.getByRole('button', { name: 'بازگشت / ذخیره و ادامه در زمان دیگر', exact: true }).click();
    await expect(page.locator('#study-today-title')).toBeVisible();
    record('open session resumes cleanly after pause without budget lockout');

    // 4. Rest day (0 min budget) -> diagnosis + direct start outside budget
    await page.goto(base + '/study?section=calendar');
    await page.locator('#study-today-minutes').fill('0');
    await page.getByRole('button', { name: 'ذخیرهٔ زمان امروز', exact: true }).click();
    await expect(page.locator('.calendar-day-detail')).toContainText('0 دقیقه');
    await page.goto(base + '/study');
    await expect(page.locator('.study-empty-diagnosis')).toContainText('روز آزاد');
    await page.locator('.study-empty-diagnosis button', { hasText: 'خارج از بودجه' }).click();
    await expect(page.locator('#study-session-title')).toBeVisible();
    await page.getByRole('button', { name: 'بازگشت / ذخیره و ادامه در زمان دیگر', exact: true }).click();
    await expect(page.locator('#study-today-title')).toBeVisible();
    record('rest day diagnosis allows explicit official continuation outside budget');

    // 5. Complete Chapter Hub on CSJ00 (Summary, Topics, Example, ExampleOutput, Practice/Exam Hub)
    await page.goto(base + '/study?section=lesson&unit=CSJ00');
    await expect(page.locator('#chapter-preview-title')).toBeVisible();
    const outlineBox = page.locator('details.session-outline');
    await expect(outlineBox).toBeVisible();
    await outlineBox.locator('summary').click();
    await expect(outlineBox).toContainText('سرفصل‌های این فصل');
    await expect(outlineBox).toContainText('خلاصهٔ کلیدی');
    await expect(outlineBox).toContainText('مثال کامل فصل');
    await expect(outlineBox.locator('pre code').first()).toBeVisible();

    const hubPanel = page.locator('.chapter-hub-panel');
    await expect(hubPanel).toBeVisible();
    await expect(hubPanel.getByRole('button', { name: 'تمرین هدایت‌شدهٔ فصل (آزاد)' })).toBeVisible();
    await expect(hubPanel.getByRole('button', { name: /خودآزمایی آزاد/ })).toBeVisible();

    await expect(page.locator('.chapter-hub-footer a')).toBeVisible();
    await inspect('chapter-hub-csj00', true);

    // Pager moves to section 2
    await page.locator('.study-part-pager a', { hasText: 'بخش بعدی' }).click();
    await expect(page.getByText('بخش 2 از 4', { exact: true })).toBeVisible();
    record('chapter hub renders summary, topics, example/output, section pager, assessment hub, and path link');

    // 6. Direct Free Practice & Free Self-Test on LOCKED, NON-ACTIVE-PATH chapter (RAJ01) on 0-min rest day
    const beforeFreeTopics = await page.evaluate(async () => JSON.parse(await ilearnOffline.read('progress')).Study.Topics);
    await page.goto(base + '/study?section=lesson&unit=RAJ01');
    await expect(page.locator('#chapter-preview-title')).toBeVisible();
    await page.getByRole('button', { name: 'تمرین هدایت‌شدهٔ فصل (آزاد)', exact: true }).click();
    await expect(page.locator('#study-free-title')).toBeVisible();
    await expect(page.locator('.tutor-launcher')).toBeVisible(); // AI tutor allowed in free practice
    await page.getByRole('button', { name: 'راهنمای بعدی', exact: true }).click();
    await expect(page.locator('.study-session .feedback')).toBeVisible();
    await solveQuestions(page, content.StudyAssessments.RAJ01[0]);
    await page.getByRole('button', { name: 'ثبت و بررسی پاسخ', exact: true }).click();
    await expect(page.getByRole('region', { name: 'بازخورد پاسخ‌ها' })).toBeVisible();
    await expect(page.locator('.study-main .feedback').first()).toContainText('100 از ۱۰۰');
    assert.deepEqual(await page.evaluate(async () => JSON.parse(await ilearnOffline.read('progress')).Study.Topics), beforeFreeTopics);
    await inspect('free-practice-raj01', true);

    // Direct URL for free self-test quiz on RAJ01 (locked, outside paths, 0-min budget)
    await page.goto(base + '/study?section=quiz&unit=RAJ01');
    await expect(page.locator('#study-free-title')).toBeVisible();
    await expect(page.locator('.tutor-launcher')).toHaveCount(0); // AI tutor locked in self-test
    await expect(page.getByRole('button', { name: 'راهنمای بعدی' })).toHaveCount(0);
    await solveQuestions(page, content.StudyAssessments.RAJ01[0]);
    await page.getByRole('button', { name: 'ثبت و بررسی پاسخ', exact: true }).click();
    await expect(page.getByRole('region', { name: 'بازخورد پاسخ‌ها' })).toBeVisible();
    assert.deepEqual(await page.evaluate(async () => JSON.parse(await ilearnOffline.read('progress')).Study.Topics), beforeFreeTopics);
    record('free practice and strict self-test work on locked/non-active chapters without mutating official topic progress');

    // 7. Mastered chapter with due review: accessible from Paths, Calendar, Progress, and Chapter Hub + User Answer in Rubric
    const todayIso = await page.evaluate(() => {
        const d = new Date();
        return [d.getFullYear(), d.getMonth() + 1, d.getDate()].map(n => String(n).padStart(2, '0')).join('-');
    });
    const csj01Exam = content.StudyAssessments.CSJ01[2];
    await page.evaluate(async ({ todayIso, q0, q1 }) => {
        const p = JSON.parse(await ilearnOffline.read('progress'));
        p.Study.Overrides = {};
        p.Study.Topics.CSJ00 = { Stage: 4, Mastered: true, Attempts: [], Sessions: [] };
        p.Study.Topics.CSJ01 = {
            Stage: 4,
            Mastered: true,
            ReviewOn: todayIso,
            ReviewStep: 0,
            Attempts: [{
                Stage: 2,
                Date: todayIso,
                Answers: [q0.Answer, q1.Answer],
                Score: 100,
                WeakSkills: [],
                Rubric: [
                    { Skill: q0.Skill, Answer: q0.Answer, Feedback: q0.Feedback, Reference: q0.Options ? q0.Options[Number(q0.Answer)] : q0.Answer, Kind: q0.Kind || (q0.Options ? 'choice' : 'number') },
                    { Skill: q1.Skill, Answer: q1.Answer, Feedback: q1.Feedback, Reference: q1.Options ? q1.Options[Number(q1.Answer)] : q1.Answer, Kind: q1.Kind || (q1.Options ? 'choice' : 'number') }
                ]
            }],
            Sessions: []
        };
        await ilearnOffline.write('progress', JSON.stringify(p));
    }, { todayIso, q0: csj01Exam[0], q1: csj01Exam[1] });

    // Paths must show both 'شروع مرور رسمی' and 'آزمون مجدد آزاد' on mastered Core chapter with due review
    await page.goto(base + '/study?section=paths&unit=CSJ01');
    await expect(page.getByRole('button', { name: 'شروع مرور رسمی', exact: true })).toBeVisible();
    await expect(page.getByRole('button', { name: 'آزمون مجدد آزاد', exact: true })).toBeVisible();

    // Mastered chapter free self-test exposes ALL independent exam variants
    await page.getByRole('button', { name: 'آزمون مجدد آزاد', exact: true }).click();
    await expect(page.locator('.study-variant-picker button')).toHaveCount(content.StudyAssessments.CSJ01.length - 2);
    await expect(page.locator('.tutor-launcher')).toHaveCount(0);

    // Calendar shows clickable 'شروع مرور' button on today's detail panel and weekly cell
    await page.goto(base + '/study?section=calendar');
    await expect(page.locator('.calendar-day-detail button.calendar-review-btn')).toBeVisible();
    await page.getByRole('button', { name: 'نمای هفتگی' }).click();
    await expect(page.locator('.study-calendar.is-weekly [aria-current=date] button.calendar-review-btn')).toBeVisible();

    // Progress shows due reviews section AND user's own given answer inside مرور پاسخ‌نامه
    await page.goto(base + '/study?section=progress');
    await expect(page.locator('.study-due-reviews')).toBeVisible();
    await page.locator('.study-main details > summary', { hasText: 'CSJ01' }).first().click();
    await page.locator('details > summary', { hasText: 'مرور پاسخ‌نامه' }).first().click();
    await expect(page.locator('.study-attempt')).toContainText('پاسخ تو');
    await expect(page.locator('.study-attempt')).toContainText('پاسخ مرجع');
    await inspect('progress-and-due-reviews', true);
    record('mastered chapter due reviews & free exam retake work across Paths, Calendar, Progress, and Chapter Hub');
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
        console.log('ALL STUDY ACCESS AND PLANNING E2E CHECKS PASSED');
    } finally {
        await writeFile(path.join(output, 'study-access-report.json'),
            JSON.stringify({ layouts, steps, errors }, null, 2));
        await browser.close();
    }
})().catch(error => {
    console.error(error);
    process.exitCode = 1;
}).finally(() => server.close());
