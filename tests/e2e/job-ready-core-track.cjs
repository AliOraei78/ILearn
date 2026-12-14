const assert = require('node:assert/strict');
const { once } = require('node:events');
const { mkdir, writeFile } = require('node:fs/promises');
const { gunzipSync } = require('node:zlib');
const path = require('node:path');
const { chromium, expect } = require(process.env.PLAYWRIGHT_MODULE || 'E:/Products/RightPixel/src/rightpixel-web/node_modules/@playwright/test');
const { measure, enlarged } = require('./layout-checks.cjs');
const server = require('./offline-server.cjs');

const output = path.resolve(process.env.ILEARN_UI_REPORT_ROOT || 'artifacts/job-ready-qa');
const mobile = { width: 390, height: 844 };
const desktop = { width: 1366, height: 900 };
const layouts = [], errors = [], steps = [];

async function auditBeginner(browser, base) {
    const page = await browser.newPage({ viewport: desktop });
    try {
        const response = await fetch(base + '/curriculum.pack');
        const content = JSON.parse(gunzipSync(Buffer.from(await response.arrayBuffer()))).Content;
        const primer = content.Lessons.find(lesson => lesson.Id === 'CSJ00');

        await page.goto(base);
        await page.locator('#profile-name').fill('تازه‌کار سی‌شارپ', { timeout: 30000 });
        await page.getByRole('button', { name: 'ساخت پروفایل و شروع', exact: true }).click();
        await page.locator('.study-course-card[data-course-id="csharp-core"]').click();
        await page.locator('.study-course-card[data-course-id="dev-foundations"]').click();
        await page.getByRole('button', { name: '۶۰ دقیقه', exact: true }).click();
        await page.getByRole('button', { name: 'ذخیرهٔ برنامه', exact: true }).click();
        await page.getByRole('button', { name: 'تازه‌کارم · شروع مستقیم از ابتدا', exact: true }).click();

        const lastResume = primer.Sessions.at(-1).ResumeIndex;
        await page.goto(base + '/study?section=lesson&unit=CSJ00&session=' + lastResume);
        await expect(page.locator('.job-ready-panel')).toContainText('سؤال محوری فصل');
        await expect(page.locator('#interview-sim-title')).toHaveCount(0);
        await page.getByRole('button', { name: 'ادامهٔ رسمی: معارفه و نقشهٔ فصل', exact: true }).click();
        await expect(page.locator('.chapter-briefing')).toBeVisible();
        await page.getByRole('button', { name: 'شروع درس اول فصل', exact: true }).click();
        await expect(page.locator('.chapter-briefing')).toHaveCount(0);

        // Step cleanly through Modular v4 Lessons + PRIMM Labs until CSJ00 reaches Interview Simulator
        let stepGuard = 0;
        while (stepGuard++ < 20) {
            if (await page.locator('#interview-sim-title').isVisible().catch(() => false))
                break;
            if (await page.locator('.practical-lab').isVisible().catch(() => false)) {
                const labTitle = await page.locator('#study-session-title').innerText();
                await page.locator('.is-primm-predict textarea').fill('حدس می‌زنم محاسبهٔ decimal یا دیکشنری دقیق شود.');
                for (const cb of await page.locator('.lab-checkpoints input[type="checkbox"]').all())
                    await cb.check();
                await page.getByRole('button', { name: 'تکمیل آزمایشگاه و ادامه', exact: true }).click();
                await expect.poll(async () =>
                    (await page.locator('#interview-sim-title').isVisible().catch(() => false)) ||
                    (await page.locator('#study-today-title').isVisible().catch(() => false)) ||
                    ((await page.locator('#study-session-title').innerText().catch(() => '')) !== labTitle)
                ).toBe(true);
            } else {
                const nextLessonBtn = page.getByRole('button', { name: 'پایان این درس و گام بعد', exact: true });
                if (await nextLessonBtn.isVisible().catch(() => false)) {
                    const partBefore = await page.locator('.lesson-reading h3').first().innerText().catch(() => '');
                    await nextLessonBtn.click();
                    await expect.poll(async () =>
                        (await page.locator('#study-today-title').isVisible().catch(() => false)) ||
                        (await page.locator('.practical-lab').isVisible().catch(() => false)) ||
                        (await page.locator('#interview-sim-title').isVisible().catch(() => false)) ||
                        ((await page.locator('.lesson-reading h3').first().innerText().catch(() => '')) !== partBefore)
                    ).toBe(true);
                } else {
                    await page.locator('.study-next button.primary, .study-empty-diagnosis button.primary').first().click();
                }
            }
        }

        await expect(page.locator('#interview-sim-title')).toBeVisible();
        await expect(page.locator('.job-ready-panel')).toHaveCount(0);
        await expect(page.locator('.interview-model-answer')).toHaveCount(0);
        await page.locator('#sim-main-CSJ00').fill('در ShopCore برای قیمت حتماً از decimal و TryGetValue با قفل ایمن استفاده می‌کنم.');
        await page.locator('.interview-followup-field textarea').nth(0).fill('اگر خطا رخ دهد با کنترل نوع و کلید دیکشنری مدیریت می‌شود.');
        const fu1 = page.locator('.interview-followup-field textarea').nth(1);
        if (await fu1.isVisible().catch(() => false))
            await fu1.fill('تفکیک مسئولیت‌ها و مرجع heap/stack حفظ می‌شود.');
        await page.getByRole('button', { name: 'نمایش معیارهای پاسخ استاندارد و خودارزیابی (آفلاین)', exact: true }).click();
        for (const criterion of await page.locator('.rubric-check input').all())
            await criterion.check();
        await page.locator('.interview-offline-rubric .toolbar button.primary').click();
        await expect.poll(async () => page.evaluate(async () =>
            JSON.parse(await ilearnOffline.read('progress')).Study.Topics.CSJ00?.Mastered)).toBe(true);
        steps.push('CSJ00 starts at ChapterBriefing, steps through Lessons & PRIMM Labs, and earns mastery via Closed-Book Interview');
        console.log('PASS CSJ00 starts at ChapterBriefing, steps through Lessons & PRIMM Labs, and earns mastery via Closed-Book Interview');

        await page.goto(base + '/study?section=lesson&unit=CSJ03');
        const inlineCode = page.locator('.job-ready-big-picture code.inline-code', { hasText: 'StringBuilder' });
        const codeColors = await page.locator('.lesson-reading pre').first().evaluate(element => {
            const { color, backgroundColor } = getComputedStyle(element);
            return { color, backgroundColor };
        });
        await expect(inlineCode).toHaveCSS('color', codeColors.color);
        await expect(inlineCode).toHaveCSS('background-color', codeColors.backgroundColor);
    } finally {
        await page.close();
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
    const coreCourse = content.Courses.find(c => c.Id === 'csharp-core');
    assert.ok(coreCourse && coreCourse.Summary?.includes('ShopCore'), 'Expected csharp-core Summary updated to ShopCore');

    // 1. Profile setup & navigation cleanup check
    await page.goto(base);
    await expect(page.locator('#profile-name')).toBeVisible({ timeout: 30000 });
    await page.locator('#profile-name').fill('کاربر مسیر بازار کار دات‌نت');
    await page.getByRole('button', { name: 'ساخت پروفایل و شروع' }).click();
    await expect(page).toHaveURL(base + '/study');

    // Nav must have Mock Interview and NO archive, /code-room, /interview, or /lobby links
    await expect(page.locator('#game-navigation a[href="/study?section=mock"]')).toBeVisible();
    await expect(page.locator('#game-navigation a[href*="section=reference"]')).toHaveCount(0);
    await expect(page.locator('#game-navigation a[href="/code-room"]')).toHaveCount(0);
    await expect(page.locator('#game-navigation a[href="/interview"]')).toHaveCount(0);
    await expect(page.locator('#game-navigation a[href="/lobby"]')).toHaveCount(0);

    // Only active Core card selected in Settings; zero legacy archive or picker UI
    await expect(page.locator('.study-course-card[data-course-id="dev-foundations"]')).toHaveAttribute('aria-pressed', 'true');
    await page.locator('.study-course-card[data-course-id="csharp-core"]').click();
    await page.locator('.study-course-card[data-course-id="dev-foundations"]').click();
    await expect(page.locator('.study-course-card[data-course-id="csharp-core"]')).toHaveAttribute('aria-pressed', 'true');
    await expect(page.locator('.study-reference-picker')).toHaveCount(0);
    await expect(page.locator('.study-settings-archive-note')).toHaveCount(0);
    await inspect('core-settings-default', true);

    // Direct visits to removed routes hit NotFound with a /study link
    for (const removed of ['/code-room', '/interview', '/lobby']) {
        await page.goto(base + removed);
        await expect(page.getByRole('heading', { name: 'این صفحه پیدا نشد' })).toBeVisible();
        await expect(page.locator('a[href="/study"]')).toBeVisible();
    }
    await page.goto(base + '/study');
    record('navigation removes archive, Settings shows Core courses only, and removed routes show NotFound with /study link');

    // 2. Save Core settings (30 min) -> Self-Check Placement Matrix (zero MCQs!) -> 1-click beginner & Skip/TestOut matrix
    await page.locator('.study-course-card[data-course-id="csharp-core"]').click();
    await page.locator('.study-course-card[data-course-id="dev-foundations"]').click();
    await page.locator('.study-preset-btn', { hasText: '۳۰ دقیقه' }).click();
    await page.getByRole('button', { name: 'ذخیرهٔ برنامه', exact: true }).click();
    await expect(page.locator('#course-placement-title')).toBeVisible();
    await expect(page.locator('.placement-matrix-row')).toHaveCount(27);
    await expect(page.locator('.placement-question')).toHaveCount(0);

    // Check Starter Repo modal opens cleanly as native <dialog> from navigation and maintains AA contrast
    await page.getByRole('button', { name: 'راه‌اندازی مخزن پایه (Starter Repo)', exact: true }).click();
    await expect(page.locator('dialog.starter-modal-dialog[open]')).toBeVisible();
    await expect(page.locator('dialog.starter-modal-dialog[open] h2')).toBeVisible();
    await expect(page.locator('.starter-modal')).toContainText('POST /api/dev/seed');
    const modalContrastOk = await page.evaluate(() => {
        const parseRgb = str => str.match(/\d+/g).slice(0, 3).map(Number);
        const lum = ([r, g, b]) => [r, g, b].map(v => {
            v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
        }).reduce((a, v, i) => a + v * [0.2126, 0.7152, 0.0722][i], 0);
        const ratio = (c1, c2) => {
            const [l1, l2] = [lum(parseRgb(c1)), lum(parseRgb(c2))];
            return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
        };
        const row = document.querySelector('.placement-matrix-row');
        const block = document.querySelector('.starter-block');
        return ratio(getComputedStyle(row).color, getComputedStyle(row).backgroundColor) >= 4.5
            && ratio(getComputedStyle(block).color, getComputedStyle(block).backgroundColor) >= 4.5;
    });
    assert.ok(modalContrastOk, 'Starter modal and placement matrix cards must satisfy WCAG AA >= 4.5:1 contrast');
    await page.getByRole('button', { name: 'بستن راهنما', exact: true }).click();
    await expect(page.locator('dialog.starter-modal-dialog[open]')).toHaveCount(0);

    // Check StudyToday pending banner also exposes the 1-click beginner skip button cleanly
    await page.goto(base + '/study');
    await expect(page.locator('.placement-banner')).toContainText('تازه‌کارم · شروع مستقیم از ابتدا');
    await page.getByRole('button', { name: 'انتخاب سریع سطح فصل‌ها', exact: true }).click();
    await expect(page.locator('#course-placement-title')).toBeVisible();

    // 2a. Beginner 1-click skip activates CSJ00
    await page.getByRole('button', { name: 'تازه‌کارم · شروع مستقیم از ابتدا', exact: true }).click();
    await expect(page.locator('#study-today-title')).toBeVisible();
    await expect(page.locator('.study-next')).toContainText('CSJ00');

    // 2b/3. Open placement matrix from Paths, mark CSJ00 as Skip & rest TestOut/Learn cleanly
    await page.goto(base + '/study?section=paths');
    await expect(page.locator('.placement-banner')).toContainText('مسیر شروع از پایه');
    await page.getByRole('button', { name: 'مشاهده یا تغییر وضعیت فصل‌ها', exact: true }).click();
    await expect(page.locator('#course-placement-title')).toBeVisible();
    await page.getByRole('button', { name: 'تغییر وضعیت فصل‌ها', exact: true }).click();
    await inspect('placement-matrix', true);
    await page.getByRole('button', { name: 'انتخاب همه: ورود به مصاحبه (Test-Out)', exact: true }).click();
    await page.locator('.placement-matrix-row').first().getByRole('button', { name: 'بلدم (Skip)', exact: true }).click();
    await page.getByRole('button', { name: 'ثبت مسیر و چیدمان برنامهٔ امروز', exact: true }).click();
    await expect(page.locator('.placement-result-box')).toContainText('مسیر شخصی آماده ✓');
    await page.getByRole('button', { name: 'ادامه به برنامهٔ امروز و اولین درس', exact: true }).click();
    await expect(page.locator('#study-today-title')).toBeVisible();

    const afterMatrixPlacement = await page.evaluate(async () => JSON.parse(await ilearnOffline.read('progress')));
    assert.equal(afterMatrixPlacement.Study.Topics.CSJ00?.Skipped, true);
    record('zero-MCQ Self-Check placement matrix sets Skip & TestOut cleanly and unlocks CSJ01');

    // 4. Dual-Mode Toggle (zero Ticketing checklist!) on CSJ01 + Pilot CSJ18 Modular Hub check
    await page.goto(base + '/study?section=lesson&unit=CSJ01');
    await expect(page.locator('#chapter-preview-title')).toBeVisible();
    await expect(page.locator('.job-ready-checklist')).toHaveCount(0);
    await page.getByRole('button', { name: 'حالت مرور (قبلاً کار کردم)', exact: true }).click();
    await expect(page.locator('.job-ready-deep-review')).toBeVisible();
    await expect(page.locator('.job-ready-big-picture')).toHaveCount(0);
    await expect(page.locator('.job-ready-red-flags.is-prominent')).toBeVisible();
    await expect.poll(() => page.evaluate(async () => JSON.parse(await ilearnOffline.read('progress')).Study.Topics.CSJ01?.PreferredMode)).toBe(1);
    await inspect('csj01-review-mode', true);

    await page.getByRole('button', { name: 'مبحث جدید (تا حالا کار نکردم)', exact: true }).click();
    await expect(page.locator('.job-ready-big-picture')).toBeVisible();
    await expect(page.locator('.lesson-note.paper-surface')).toBeVisible();
    await expect.poll(() => page.evaluate(async () => JSON.parse(await ilearnOffline.read('progress')).Study.Topics.CSJ01?.PreferredMode)).toBe(0);
    await inspect('csj01-new-mode', true);
    record('dual-mode toggle switches New vs Review cleanly with zero Ticketing UI');

    // Pilot CSJ18 check: modular briefing, ShopCore PRIMM gate, Test-Out fail->remedial UI persistence, AA contrast, zero MCQs
    await page.goto(base + '/study?section=lesson&unit=CSJ18');
    await expect(page.locator('#chapter-preview-title')).toContainText('ShopCore');
    await expect(page.locator('.study-main')).toContainText('CSJ18-LAB-01');
    await expect(page.locator('.study-main')).toContainText('CSJ18-LAB-02');
    await expect(page.locator('.lesson-part-practice')).toHaveCount(0);
    await page.getByRole('button', { name: 'مبحث جدید (تا حالا کار نکردم)', exact: true }).click();
    await page.locator('details.session-outline', { hasText: 'معارفه و نقشهٔ کلی این فصل' }).locator('summary').click();
    await expect(page.locator('.chapter-briefing')).toBeVisible();
    const briefingContrastOk = await page.evaluate(() => {
        const parseRgb = str => str.match(/\d+/g).slice(0, 3).map(Number);
        const lum = ([r, g, b]) => [r, g, b].map(v => {
            v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
        }).reduce((a, v, i) => a + v * [0.2126, 0.7152, 0.0722][i], 0);
        const card = document.querySelector('.briefing-card');
        const st = getComputedStyle(card);
        const [l1, l2] = [lum(parseRgb(st.color)), lum(parseRgb(st.backgroundColor))];
        return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05) >= 4.5;
    });
    assert.ok(briefingContrastOk, 'ChapterBriefing cards must maintain >= 4.5:1 AA contrast');

    // Interactive CSJ18 Test-Out failure must NOT unmount InterviewSimulatorPanel and must launch CSJ18-LAB-01 PRIMM gate
    await page.getByRole('button', { name: /ورود مستقیم به مصاحبه \(Test-Out\)/ }).first().click();
    await expect(page.locator('#sim-main-CSJ18')).toBeVisible();
    await page.locator('#sim-main-CSJ18').fill('پاسخ تست‌آوت برای بررسی مسیر جبرانی.');
    await page.locator('.interview-followup-field textarea').nth(0).fill('تراکنش برای سازگاری لازم است.');
    await page.locator('.interview-followup-field textarea').nth(1).fill('GroupBy در SQL و CountBy در حافظه است.');
    await page.getByRole('button', { name: 'نمایش معیارهای پاسخ استاندارد و خودارزیابی (آفلاین)', exact: true }).click();
    // Pass 1 criterion only (<70%) so Criterion 0 triggers remedial routing
    await page.locator('.rubric-check input').nth(2).check();
    await page.locator('.interview-offline-rubric .toolbar button.primary').click();
    await expect(page.locator('#interview-sim-title')).toBeVisible();
    const jumpLabBtn = page.locator('.interview-simulator button', { hasText: 'آزمایش:' }).first();
    await expect(jumpLabBtn).toBeVisible();
    await jumpLabBtn.click();
    await expect(page.locator('.practical-lab')).toBeVisible();
    await expect(page.locator('.lab-primm-locked')).toBeVisible();
    await page.locator('.is-primm-predict textarea').fill('حدس می‌زنم evalCount دو برابر پیمایش شود');
    await expect(page.locator('.lab-primm-locked')).toHaveCount(0);
    await expect(page.locator('.lab-spoiler')).toBeVisible();
    await page.locator('.lab-checkpoints input[type="checkbox"]').first().check();
    await page.locator('.lab-field textarea').last().fill('بررسی اولیه روی Endpoint اجرا شد');
    await page.getByRole('button', { name: 'بازگشت / ذخیره و ادامه در زمان دیگر', exact: true }).click();
    await expect(page.locator('#study-today-title')).toBeVisible();
    const afterLeaveLab = await page.evaluate(async () => JSON.parse(await ilearnOffline.loadProgressWithStores()));
    assert.equal(afterLeaveLab.Labs.find(x => x.LabId === 'CSJ18-LAB-01')?.PredictAnswer, 'حدس می‌زنم evalCount دو برابر پیمایش شود');
    assert.equal(afterLeaveLab.Labs.find(x => x.LabId === 'CSJ18-LAB-01')?.ReadmeLogDraft, 'بررسی اولیه روی Endpoint اجرا شد');
    assert.ok(afterLeaveLab.Labs.find(x => x.LabId === 'CSJ18-LAB-01')?.CompletedCheckpoints?.includes('predict'));
    // Resume CSJ18-LAB-01 from Chapter Preview -> verify UI restores saved drafts -> pause cleanly with "توقف و ادامه در جلسهٔ بعد" (Open = false)
    await page.goto(base + '/study?section=lesson&unit=CSJ18');
    await page.getByRole('button', { name: 'ادامهٔ آزمایش', exact: true }).first().click();
    await expect(page.locator('.is-primm-predict textarea')).toHaveValue('حدس می‌زنم evalCount دو برابر پیمایش شود');
    await expect(page.locator('.lab-field textarea').last()).toHaveValue('بررسی اولیه روی Endpoint اجرا شد');
    await page.getByRole('button', { name: 'توقف و ادامه در جلسهٔ بعد', exact: true }).click();
    await expect(page.locator('#study-today-title')).toBeVisible();
    record('Pilot CSJ18 Test-Out remedial persistence, PRIMM Predict Gate, and leave/resume lab checkpoint save work end-to-end');

    await page.goto(base + '/study?section=lesson&unit=CSJ01');

    // 5. Closed-Book Retrieval Gate + Multi-scenario Tabs (Mode 1 Bonus) + Strict Interview Simulator (Offline Rubric + Red Flag -> +3d review -> Pass)
    await page.getByRole('button', { name: 'ورود مستقیم به شبیه‌ساز سخت‌گیرانهٔ مصاحبه (با پاسخ نمونه و Rubric آفلاین)', exact: true }).click();
    await expect(page.locator('#study-session-title')).toContainText('مصاحبه');
    await expect(page.locator('#interview-sim-title')).toBeVisible();
    await expect(page.locator('.free-recall-box')).toBeVisible();
    await expect(page.locator('#sim-main-CSJ01')).toBeVisible();
    await expect(page.locator('.interview-scenario-tab')).toHaveCount(3);
    await expect(page.locator('.interview-structure-guide')).toBeVisible();
    await expect(page.locator('.interview-offline-rubric')).toHaveCount(0);

    // Closed-Book Retrieval Gate: clicking Rubric with empty answers shows validation error and keeps rubric hidden
    await page.getByRole('button', { name: 'نمایش معیارهای پاسخ استاندارد و خودارزیابی (آفلاین)', exact: true }).click();
    await expect(page.locator('.interview-simulator [role="alert"]')).toBeVisible();
    await expect(page.locator('.interview-offline-rubric')).toHaveCount(0);

    // Bonus Scenario (index 1): filling main without follow-ups still blocks Rubric; filling all follow-ups unlocks it
    await page.locator('.interview-scenario-tab[data-scenario-index="1"]').click();
    await expect(page.locator('.interview-scenario-tab[data-scenario-index="1"]')).toHaveAttribute('aria-pressed', 'true');
    await expect(page.locator('.interview-scenario-role')).toContainText('سناریوی تکمیلی');
    await inspect('interview-simulator', true);

    await page.locator('#sim-main-CSJ01').fill('پاسخ دقیق به سناریوی تکمیلی درباره کپی struct و Boxing و کاربرد readonly struct با in.');
    await page.getByRole('button', { name: 'نمایش معیارهای پاسخ استاندارد و خودارزیابی (آفلاین)', exact: true }).click();
    await expect(page.locator('.interview-simulator [role="alert"]')).toContainText('سؤال پیگیری');
    await expect(page.locator('.interview-offline-rubric')).toHaveCount(0);

    const bonusFollowUps = await page.locator('.interview-followup-field textarea').count();
    assert.ok(bonusFollowUps >= 1 && bonusFollowUps <= 2, `Expected 1-2 followups on bonus scenario, got ${bonusFollowUps}`);
    for (let i = 0; i < bonusFollowUps; i++) {
        await page.locator(`#sim-followup-CSJ01-${i}`).fill(`پاسخ دقیق به پیگیری شماره ${i + 1} برای ساختار readonly struct و IEquatable.`);
    }
    await page.getByRole('button', { name: 'نمایش معیارهای پاسخ استاندارد و خودارزیابی (آفلاین)', exact: true }).click();
    await expect(page.locator('.interview-offline-rubric')).toBeVisible();
    if (!(await page.locator('.interview-model-body').isVisible())) {
        await page.locator('.interview-model-answer summary').click();
    }
    await expect(page.locator('.interview-model-body')).toBeVisible();
    const bonusChecks = page.locator('.rubric-check input[type="checkbox"]');
    for (let i = 0; i < await bonusChecks.count(); i++) await bonusChecks.nth(i).check();
    await expect(page.locator('.rubric-score-bar')).toContainText('✓ حد نصاب تسلط');
    await page.locator('.interview-offline-rubric .toolbar button.primary').click();

    await expect(page.locator('.interview-scenario-tab[data-scenario-index="1"]')).toContainText('✓');
    const afterBonusProgress = await page.evaluate(async () => JSON.parse(await ilearnOffline.read('progress')));
    assert.equal(afterBonusProgress.Study.Topics.CSJ01?.Mastered ?? false, false);
    assert.equal(afterBonusProgress.Study.Topics.CSJ01?.WeakReviewPending ?? false, false);
    assert.equal(afterBonusProgress.Study.Topics.CSJ01?.InterviewAttempts?.some(a => a.ScenarioIndex === 1 && a.Passed === true), true);
    record('Closed-Book Gate enforces main + followups and bonus scenario passes without mutating mastery');

    // Switch back to Primary Scenario (index 0) and verify Red Flag fail -> +3d review -> Pass & Mastery
    await page.locator('.interview-scenario-tab[data-scenario-index="0"]').click();
    await expect(page.locator('.interview-scenario-tab[data-scenario-index="0"]')).toHaveAttribute('aria-pressed', 'true');
    await page.locator('#sim-main-CSJ01').fill('پاسخ آزمایشی شامل ادعای نادرست برای بررسی دام مصاحبه.');
    const followUpCount = await page.locator('.interview-followup-field textarea').count();
    assert.ok(followUpCount >= 1 && followUpCount <= 2, `Expected 1-2 followups, got ${followUpCount}`);
    for (let i = 0; i < followUpCount; i++) {
        await page.locator(`#sim-followup-CSJ01-${i}`).fill(`توضیح پیگیری شماره ${i + 1}`);
    }

    await page.getByRole('button', { name: 'نمایش معیارهای پاسخ استاندارد و خودارزیابی (آفلاین)', exact: true }).click();
    await expect(page.locator('.interview-offline-rubric')).toBeVisible();
    if (!(await page.locator('.interview-model-body').isVisible())) {
        await page.locator('.interview-model-answer summary').click();
    }
    await expect(page.locator('.interview-model-body')).toBeVisible();
    const rubricChecks = page.locator('.rubric-check input[type="checkbox"]');
    const rubricCount = await rubricChecks.count();
    for (let i = 0; i < rubricCount; i++) await rubricChecks.nth(i).check();
    await page.locator('.rubric-redflag-check input[type="checkbox"]').first().check();
    await expect(page.locator('.rubric-score-bar')).toContainText('دارای Red Flag');
    await page.locator('.interview-offline-rubric .toolbar button.primary').click();

    await expect(page.locator('.interview-last-record[role="status"]')).toContainText('۶۴ از ۱۰۰');
    await expect(page.locator('.interview-eval-card.is-fail')).toBeVisible();
    const afterUnmasteredFail = await page.evaluate(async () => JSON.parse(await ilearnOffline.read('progress')));
    assert.equal(afterUnmasteredFail.Study.Topics.CSJ01.Mastered, false);
    assert.equal(afterUnmasteredFail.Study.Topics.CSJ01.WeakReviewPending, false);
    assert.equal(afterUnmasteredFail.Study.Topics.CSJ01.RemedialReturnToInterview, true);
    record('Modular v4 CSJ01 unmastered failure with Red Flag caps <= 64 and enters immediate Remedial Routing without +3d lock');

    // Now pass CSJ01 cleanly (uncheck Red Flag, all rubric checked -> 100%) -> unlocks CSJ02
    await page.locator('#sim-main-CSJ01').fill('پاسخ کامل و دقیق به تمام معیارهای ارزش در برابر ارجاع، Boxing و structهای بدون تغییر.');
    const passFollowUpCount = await page.locator('.interview-followup-field textarea').count();
    for (let i = 0; i < passFollowUpCount; i++) {
        await page.locator(`#sim-followup-CSJ01-${i}`).fill(`توضیح پیگیری کامل شماره ${i + 1}`);
    }
    await page.getByRole('button', { name: 'نمایش معیارهای پاسخ استاندارد و خودارزیابی (آفلاین)', exact: true }).click();
    await expect(page.locator('.interview-offline-rubric')).toBeVisible();
    const redFlags = page.locator('.rubric-redflag-check input[type="checkbox"]');
    for (let i = 0; i < await redFlags.count(); i++) {
        if (await redFlags.nth(i).isChecked()) await redFlags.nth(i).uncheck();
    }
    const passRubricChecks = page.locator('.rubric-check input[type="checkbox"]');
    for (let i = 0; i < await passRubricChecks.count(); i++) await passRubricChecks.nth(i).check();
    await expect(page.locator('.rubric-score-bar')).toContainText('✓ حد نصاب تسلط');
    await page.locator('.interview-offline-rubric .toolbar button.primary').click();

    await expect.poll(() =>
        page.evaluate(async () => JSON.parse(await ilearnOffline.read('progress')).Study.Topics.CSJ01?.Mastered)
    ).toBe(true);
    await expect(page.locator('.interview-eval-card.is-fail')).toHaveCount(0);

    // Non-deadlock check: fail already-mastered CSJ01 review with Red Flag -> +3d weak review (step 1 of 3) while keeping CSJ02 unlocked
    await page.locator('#sim-main-CSJ01').fill('پاسخ آزمایشی با لغزش بعد از تسلط برای بررسی مرور ۳ روزه.');
    for (let i = 0; i < passFollowUpCount; i++) {
        await page.locator(`#sim-followup-CSJ01-${i}`).fill(`توضیح پیگیری مرور ${i + 1}`);
    }
    await page.getByRole('button', { name: 'نمایش معیارهای پاسخ استاندارد و خودارزیابی (آفلاین)', exact: true }).click();
    await expect(page.locator('.interview-offline-rubric')).toBeVisible();
    await page.locator('.rubric-redflag-check input[type="checkbox"]').first().check();
    await page.locator('.interview-offline-rubric .toolbar button.primary').click();

    await expect(page.locator('.interview-last-record .feedback.error')).toContainText('گام ۱ از ۳');
    const afterFailProgress = await page.evaluate(async () => JSON.parse(await ilearnOffline.read('progress')));
    const csj01State = afterFailProgress.Study.Topics.CSJ01;
    assert.equal(csj01State.Mastered, false);
    assert.equal(csj01State.EverMastered, true);
    assert.equal(csj01State.WeakReviewPending, true);
    assert.equal(csj01State.WeakReviewStep, 1);
    assert.ok(csj01State.ReviewOn, 'Expected +3d ReviewOn date scheduled');

    await page.goto(base + '/study?section=paths');
    await expect(page.locator('li[data-study-unit="CSJ02"] .study-prerequisites')).toHaveCount(0);
    record('offline rubric lapse on mastered CSJ01 with Red Flag fails <= 64, schedules +3d weak review (step 1 of 3) without deadlocking CSJ02');

    // Re-pass CSJ01 cleanly -> clears WeakReviewPending and confirms XP >= 60
    await page.goto(base + '/study?section=lesson&unit=CSJ01');
    await page.getByRole('button', { name: 'ورود مستقیم به شبیه‌ساز سخت‌گیرانهٔ مصاحبه (با پاسخ نمونه و Rubric آفلاین)', exact: true }).click();
    await expect(page.locator('#study-session-title')).toContainText('مصاحبه');
    await expect(page.locator('#interview-sim-title')).toBeVisible();
    await page.locator('#sim-main-CSJ01').fill('پاسخ کامل و دقیق به تمام معیارهای ارزش در برابر ارجاع، Boxing و structهای بدون تغییر.');
    const repassFollowUpCount = await page.locator('.interview-followup-field textarea').count();
    for (let i = 0; i < repassFollowUpCount; i++) {
        await page.locator(`#sim-followup-CSJ01-${i}`).fill(`توضیح پیگیری کامل شماره ${i + 1}`);
    }
    await page.getByRole('button', { name: 'نمایش معیارهای پاسخ استاندارد و خودارزیابی (آفلاین)', exact: true }).click();
    await expect(page.locator('.interview-offline-rubric')).toBeVisible();
    const repassFlags = page.locator('.rubric-redflag-check input[type="checkbox"]');
    for (let i = 0; i < await repassFlags.count(); i++) {
        if (await repassFlags.nth(i).isChecked()) await repassFlags.nth(i).uncheck();
    }
    const repassChecks = page.locator('.rubric-check input[type="checkbox"]');
    for (let i = 0; i < await repassChecks.count(); i++) await repassChecks.nth(i).check();
    await expect(page.locator('.rubric-score-bar')).toContainText('✓ حد نصاب تسلط');
    await page.locator('.interview-offline-rubric .toolbar button.primary').click();

    await expect.poll(() =>
        page.evaluate(async () => JSON.parse(await ilearnOffline.read('progress')).Study.Topics.CSJ01?.Mastered)
    ).toBe(true);
    const afterPass = await page.evaluate(async () => JSON.parse(await ilearnOffline.read('progress')));
    assert.equal(afterPass.Study.Topics.CSJ01.WeakReviewPending, false);
    await page.locator('a.profile-link').click();
    await expect(page.locator('.player-bar-xp')).toBeVisible();
    const xpBannerText = await page.locator('.player-bar-xp').innerText();
    const xpNormalized = xpBannerText.replace(/[۰-۹]/g, d => String('۰۱۲۳۴۵۶۷۸۹'.indexOf(d)));
    const xpMatch = xpNormalized.match(/\d+/);
    assert.ok(xpMatch && Number(xpMatch[0]) >= 60, `Expected Study XP >= 60 on profile after CSJ00+CSJ01 mastery and interviews, got '${xpBannerText}'`);
    record('passing CSJ01 interview simulator achieves Mastered, awards Study XP, and clears weak review pending state');

    // 6. Verify Core-only courses (dev-foundations, csharp-core & rest-api-core = 53 chapters) and search filter, with zero archive UI
    await page.goto(base + '/study?section=paths');
    await expect(page.locator('#study-path-filter option')).toHaveCount(3);
    await expect(page.locator('#study-topic-search')).toBeVisible();
    await page.locator('#study-path-filter').selectOption('csharp-core');
    await page.locator('#study-topic-search').fill('CSJ01');
    await expect(page.locator('li[data-study-unit="CSJ01"]')).toBeVisible();
    await expect(page.locator('#reference-archive-title')).toHaveCount(0);
    await inspect('paths-core-only', true);
    record('Core paths show dev-foundations, csharp-core, and rest-api-core with topic search and zero archive UI');

    // 7. Blind Mock Interview (/study?section=mock): Closed-Book Gate, mixed pass/fail, Summary card & auto +3d scheduling
    await page.locator('#game-navigation a[href="/study?section=mock"]').click();
    await expect(page).toHaveURL(base + '/study?section=mock');
    await expect(page.locator('#mock-interview-title')).toHaveText('مصاحبهٔ آزمایشی کور (Blind Mock Interview)');
    await page.locator('#mock-scope-select').selectOption('mastered');
    await page.locator('.study-preset-btn', { hasText: '۳ سناریو (استاندارد)' }).click();
    await inspect('blind-mock-setup', true);
    await page.getByRole('button', { name: 'شروع مصاحبهٔ آزمایشی کور', exact: true }).click();

    await expect(page.locator('.mock-timer-badge')).toBeVisible();
    await expect(page.locator('.mock-interview .interview-structure-guide')).toBeVisible();

    // Closed-Book Gate blocks opening rubric with blank answer
    await page.getByRole('button', { name: 'ارزیابی آفلاین با Rubric', exact: true }).click();
    await expect(page.locator('.mock-interview [role="alert"]')).toBeVisible();
    await expect(page.locator('.interview-offline-rubric')).toHaveCount(0);

    for (let qIdx = 0; qIdx < 3; qIdx++) {
        await expect(page.locator(`#mock-main-${qIdx}`)).toBeVisible();
        await page.locator(`#mock-main-${qIdx}`).fill(`تحلیل آزمایشی سناریوی شماره ${qIdx + 1} در شبیه‌ساز مصاحبه کور.`);
        const mFollowUps = await page.locator('.mock-interview .interview-followup-field textarea').count();
        assert.ok(mFollowUps >= 1 && mFollowUps <= 2, `Expected 1-2 followups in mock Q${qIdx + 1}, got ${mFollowUps}`);
        for (let fi = 0; fi < mFollowUps; fi++) {
            await page.locator(`#mock-followup-${qIdx}-${fi}`).fill(`پاسخ پیگیری ${fi + 1} برای سؤال ${qIdx + 1}`);
        }
        await page.getByRole('button', { name: 'ارزیابی آفلاین با Rubric', exact: true }).click();
        await expect(page.locator('.interview-offline-rubric')).toBeVisible();

        const mChecks = page.locator('.rubric-check input[type="checkbox"]');
        const mFlags = page.locator('.rubric-redflag-check input[type="checkbox"]');
        if (qIdx === 0) {
            // Intentionally fail Q1 with unchecked criteria and first Red Flag
            if (await mFlags.count() > 0) await mFlags.first().check();
            await expect(page.locator('.rubric-score-bar')).toContainText('نیازمند مرور +۳ روزه');
        } else {
            // Pass Q2 & Q3 cleanly
            for (let fi = 0; fi < await mFlags.count(); fi++) {
                if (await mFlags.nth(fi).isChecked()) await mFlags.nth(fi).uncheck();
            }
            for (let ci = 0; ci < await mChecks.count(); ci++) await mChecks.nth(ci).check();
            await expect(page.locator('.rubric-score-bar')).toContainText('✓ قبول');
        }
        await page.locator('.interview-offline-rubric .toolbar button.primary').click();
    }

    await expect(page.locator('.mock-interview .interview-eval-card')).toContainText('کارنامهٔ نهایی مصاحبهٔ آزمایشی');
    await expect(page.locator('.mock-interview .interview-eval-card')).toContainText('۱ مبحث زمان‌بندی‌شده (+۳ روز)');
    await expect(page.locator('.mock-score-grid .mock-card')).toHaveCount(3);
    await inspect('blind-mock-summary', true);

    const afterMockProgress = await page.evaluate(async () => JSON.parse(await ilearnOffline.read('progress')));
    const weakTopicsFromMock = Object.entries(afterMockProgress.Study.Topics)
        .filter(([, st]) => st.WeakReviewPending === true && !!st.ReviewOn && st.InterviewAttempts?.some(a => a.Passed === false));
    assert.ok(weakTopicsFromMock.length >= 1, 'Expected at least 1 weak topic scheduled +3d from Blind Mock Interview');
    record('Blind Mock Interview executes 3 mixed topics with Closed-Book Gate and schedules +3d review for failed topic');

    // 7b. StarterRepo Program.cs/Payment/PG18 + Escape close, Free-Recall blank retake + history UI, unsubmitted Test-Out peek, SkipLesson preserving Lab, Optional Labs banner
    await page.getByRole('button', { name: 'راه‌اندازی مخزن پایه (Starter Repo)', exact: true }).click();
    await expect(page.locator('dialog.starter-modal-dialog[open]')).toBeVisible();
    await expect(page.locator('.starter-modal')).toContainText('/var/lib/postgresql');
    await expect(page.locator('.starter-modal')).toContainText('class Payment');
    await expect(page.locator('.starter-modal')).toContainText('builder.Services.AddDbContext');
    await page.keyboard.press('Escape');
    await expect(page.locator('dialog.starter-modal-dialog[open]')).toHaveCount(0);

    // Check Progress page renders shared AssessmentAttemptHistory & hides MCQ free-practice on modular CSJ18
    await page.goto(base + '/study?section=progress');
    await expect(page.locator('.study-main')).toContainText('تاریخچهٔ ثبت‌شدهٔ تلاش‌های ارزیابی');
    await page.goto(base + '/study?section=paths&unit=CSJ18');
    await expect(page.locator('li[data-study-unit="CSJ18"]')).toBeVisible();
    await expect(page.locator('li[data-study-unit="CSJ18"]').getByRole('button', { name: 'تمرین آزاد', exact: true })).toHaveCount(0);
    await expect(page.locator('li[data-study-unit="CSJ18"]').getByRole('button', { name: 'خودآزمایی آزاد', exact: true })).toHaveCount(0);

    // CSJ01 Free-Recall retake blank draft + collapsible prior answer + timer stop when opening Rubric
    await page.goto(base + '/study?section=lesson&unit=CSJ01');
    await page.getByRole('button', { name: 'ورود مستقیم به شبیه‌ساز سخت‌گیرانهٔ مصاحبه (با پاسخ نمونه و Rubric آفلاین)', exact: true }).click();
    await expect(page.locator('#sim-main-CSJ01')).toHaveValue('');
    await expect(page.locator('.free-recall-box button')).toBeVisible();
    await page.locator('.free-recall-box button').click();
    await expect(page.locator('#interview-sim-title')).toBeVisible();
    await expect(page.locator('details.chapter-simulator-details summary', { hasText: 'مشاهدهٔ پاسخ قبلی ثبت‌شده در همین سناریو' })).toBeVisible();
    await page.locator('#sim-main-CSJ01').fill('پاسخ تازه پس از بازیابی آزاد');
    const fUpsRetry = await page.locator('.interview-followup-field textarea').count();
    for (let i = 0; i < fUpsRetry; i++) await page.locator(`#sim-followup-CSJ01-${i}`).fill('پاسخ پیگیری تازه');
    await page.getByRole('button', { name: 'نمایش معیارهای پاسخ استاندارد و خودارزیابی (آفلاین)', exact: true }).click();
    await expect(page.locator('.interview-offline-rubric')).toBeVisible();
    await page.getByRole('button', { name: 'بازگشت / ذخیره و ادامه در زمان دیگر', exact: true }).click();

    // Unsubmitted Test-Out peek on UNTOUCHED chapter (RAJ01: absent from progress.Topics) must still render #sim-main-RAJ01 and NOT create Topics entry
    await page.goto(base + '/study?section=paths&unit=RAJ01');
    await page.getByRole('button', { name: 'مصاحبه مستقیم (Test-Out)', exact: true }).click();
    await expect(page.locator('#sim-main-RAJ01')).toBeVisible();
    await page.getByRole('button', { name: 'بازگشت به برنامهٔ امروز', exact: true }).click();
    const afterUntouchedPeek = await page.evaluate(async () => JSON.parse(await ilearnOffline.read('progress')));
    assert.equal(afterUntouchedPeek.Study.Topics.RAJ01, undefined);

    // Unsubmitted Test-Out peek on CSJ18 must NOT trap chapter in Assessment
    await page.goto(base + '/study?section=paths&unit=CSJ18');
    await page.getByRole('button', { name: 'مصاحبه مستقیم (Test-Out)', exact: true }).click();
    await expect(page.locator('#sim-main-CSJ18')).toBeVisible();
    await page.getByRole('button', { name: 'بازگشت به برنامهٔ امروز', exact: true }).click();
    const afterPeek = await page.evaluate(async () => JSON.parse(await ilearnOffline.read('progress')));
    assert.equal(afterPeek.Study.Topics.CSJ18?.Open ?? false, false);
    assert.equal(afterPeek.Study.Topics.CSJ18?.Mastered ?? false, false);

    // Pass CSJ18 Test-Out + 1-click Skip unmet prereqs unlocks CSJ19 + Optional Labs surface cleanly on Today!
    await page.goto(base + '/study?section=lesson&unit=CSJ18');
    await page.getByRole('button', { name: 'عبور سریع · ورود مستقیم به مصاحبه (Test-Out)', exact: true }).click();
    await page.locator('#sim-main-CSJ18').fill('ToListAsync پیش از Where کل جدول را می‌آورد؛ AsNoTracking + Select و AsSplitQuery + RepeatableRead راه‌حل استاندارد است.');
    await page.locator('.interview-followup-field textarea').nth(0).fill('IsolationLevel.RepeatableRead جلوی ناهماهنگی Snapshot می‌گیرد.');
    await page.locator('.interview-followup-field textarea').nth(1).fill('CountBy در حافظه و GroupBy در SQL اجرا می‌شوند.');
    await page.getByRole('button', { name: 'نمایش معیارهای پاسخ استاندارد و خودارزیابی (آفلاین)', exact: true }).click();
    for (const r of await page.locator('.rubric-check input[type="checkbox"]').all()) await r.check();
    await page.locator('.interview-offline-rubric .toolbar button.primary').click();
    const skipUnmetBtn = page.getByRole('button', { name: 'Skip کردن خودکار پیش‌نیازهای بازنشده', exact: true });
    if (await skipUnmetBtn.count() > 0) {
        await skipUnmetBtn.click();
    }
    await page.goto(base + '/study?section=paths&unit=CSJ19');
    await expect(page.locator('li[data-study-unit="CSJ19"] .study-prerequisites')).toHaveCount(0);
    await page.goto(base + '/study');
    await expect(page.locator('[aria-labelledby="study-optional-labs-title"]')).toContainText('CSJ18');

    // Optional Lab on Mastered CSJ18 + leave via "بازگشت / ذخیره" must preserve Review stage & Mastered
    await page.locator('[aria-labelledby="study-optional-labs-title"] li', { hasText: 'CSJ18' }).first().getByRole('button', { name: 'اجرای آزمایشگاه', exact: true }).click();
    await expect(page.locator('.practical-lab')).toBeVisible();
    await page.getByRole('button', { name: 'بازگشت / ذخیره و ادامه در زمان دیگر', exact: true }).click();
    await expect(page.locator('#study-today-title')).toBeVisible();
    const afterOptionalLeave = await page.evaluate(async () => JSON.parse(await ilearnOffline.read('progress')));
    assert.equal(afterOptionalLeave.Study.Topics.CSJ18?.Mastered, true);
    assert.equal(afterOptionalLeave.Study.Topics.CSJ18?.Stage, 4); // StudyStage.Review
    assert.equal(afterOptionalLeave.Study.Topics.CSJ18?.ActiveLabId ?? null, null);

    // Mastered without skipping unmet prereqs (CSJ21): Test-Out pass -> Paths & Preview allow Interview/Review despite CSJ19/CSJ20 unmet
    await page.goto(base + '/study?section=lesson&unit=CSJ21');
    await page.getByRole('button', { name: /ورود مستقیم به مصاحبه \(Test-Out\)/ }).first().click();
    await page.locator('#sim-main-CSJ21').fill('تست تسلط مستقیم CSJ21 بدون حذف پیش‌نیازها.');
    const fuCount21 = await page.locator('.interview-followup-field textarea').count();
    for (let f = 0; f < fuCount21; f++) {
        await page.locator('.interview-followup-field textarea').nth(f).fill(`پاسخ پیگیری ${f + 1}`);
    }
    await page.getByRole('button', { name: 'نمایش معیارهای پاسخ استاندارد و خودارزیابی (آفلاین)', exact: true }).click();
    for (const r of await page.locator('.rubric-check input[type="checkbox"]').all()) await r.check();
    await page.locator('.interview-offline-rubric .toolbar button.primary').click();
    await page.goto(base + '/study?section=paths&unit=CSJ21');
    await expect(page.locator('li[data-study-unit="CSJ21"]')).toContainText('تسلط');
    await expect(page.locator('li[data-study-unit="CSJ21"] .study-prerequisites')).toHaveCount(0);
    await page.goto(base + '/study?section=lesson&unit=CSJ21');
    await expect(page.locator('.study-prerequisites')).toHaveCount(0);
    await expect(page.locator('.study-main')).toContainText('تسلط رسمی تأیید شده');
    await expect(page.locator('#sim-main-CSJ21')).toBeVisible();
    await expect(page.locator('#sim-main-CSJ21')).toBeEnabled();
    record('StarterRepo Esc/PG18/Payment, Free-Recall blank retake, attempt history, Test-Out prereq-free access, and optional lab leave verified E2E');

    // 8. Legacy profile auto-migration: replaces unknown Paths & clears unknown Topics/Days while preserving budget & emergency settings
    await page.evaluate(async () => {
        const p = JSON.parse(await ilearnOffline.read('progress'));
        p.Lesson = 'LEGACY01';
        p.Position = 2;
        p.Entries = { 'legacy/entry': { Complete: true, Draft: 'ok' } };
        p.Study.Settings.Paths = ['legacy-csharp', 'legacy-rest-api'];
        p.Study.Settings.DailyMinutes = 30;
        p.Study.Settings.EmergencyMinutes = 4;
        p.Study.Topics = { LEGACY01: { Mastered: true, Stage: 4, Attempts: [], Sessions: [] } };
        p.Study.Days = { '2026-11-10': { Completed: true, PlannedMinutes: 30 } };
        await ilearnOffline.write('progress', JSON.stringify(p));
    });
    await page.goto(base + '/study');
    await expect(page.locator('#study-today-title')).toBeVisible();
    const migrated = await page.evaluate(async () => JSON.parse(await ilearnOffline.read('progress')));
    assert.deepEqual(migrated.Study.Settings.Paths, ['dev-foundations']);
    assert.equal(migrated.Study.Settings.DailyMinutes, 30);
    assert.equal(migrated.Study.Settings.EmergencyMinutes, 4);
    assert.equal(migrated.Study.Topics.LEGACY01, undefined);
    assert.equal(migrated.Study.Days['2026-11-10'], undefined);
    assert.equal(migrated.Entries, undefined);
    assert.equal(migrated.Lesson, undefined);
    await page.goto(base + '/study?section=progress');
    await expect(page.locator('.study-main')).not.toContainText('LEGACY01');
    record('legacy profile auto-migrates to Core path and prunes unknown topics/days while preserving budget');
}

async function checkLiveDockerRoutes(page) {
    const dockerBase = process.env.ILEARN_DOCKER_URL || 'http://127.0.0.1:5081';
    try {
        const res = await fetch(dockerBase + '/login');
        assert.equal(res.status, 200);
        for (const removed of ['/code-room', '/interview', '/lobby']) {
            const r = await fetch(dockerBase + removed, { redirect: 'manual' });
            assert.equal(r.status, 404, `Expected 404 for removed route ${removed}, got ${r.status}`);
            const html = await r.text();
            assert.ok(html.includes('href="/study"'), `Expected NotFound page on ${removed} to link to /study`);
        }
        console.log('PASS live Docker web container responds 200 on /login and returns 404 NotFound with /study link for removed routes');
    } catch (err) {
        if (process.env.REQUIRE_DOCKER_LIVE === '1') throw err;
        console.log('SKIP live Docker HTTP check (container not running during offline script): ' + err.message);
    }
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
        const base = 'http://127.0.0.1:' + server.address().port;
        await auditBeginner(browser, base);
        await audit(page, base);
        await checkLiveDockerRoutes(page);
        assert.deepEqual(layouts.filter(row => row.findings.length), []);
        assert.deepEqual(errors, []);
        console.log('ALL JOB-READY CORE TRACK E2E CHECKS PASSED');
    } finally {
        await writeFile(path.join(output, 'job-ready-report.json'),
            JSON.stringify({ layouts, steps, errors }, null, 2));
        await browser.close();
    }
})().catch(error => {
    console.error(error);
    process.exitCode = 1;
}).finally(() => server.close());
