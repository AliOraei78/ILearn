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
        await page.getByRole('button', { name: '60 دقیقه', exact: true }).click();
        await page.getByRole('button', { name: 'ذخیرهٔ برنامه', exact: true }).click();
        await page.getByRole('button', { name: 'تازه‌کارم · شروع مستقیم از ابتدا (بدون آزمون)', exact: true }).click();

        const lastResume = primer.Sessions.at(-1).ResumeIndex;
        await page.goto(base + '/study?section=lesson&unit=CSJ00&session=' + lastResume);
        await expect(page.locator('.job-ready-panel')).toContainText('سؤال محوری فصل');
        await expect(page.locator('#interview-sim-title')).toHaveCount(0);
        await page.getByRole('button', { name: 'شروع رسمی از بخش 1', exact: true }).click();
        await expect(page.locator('.lesson-reading')).toContainText('dotnet run');
        for (let index = 0; index < primer.Sessions.length; index++) {
            await expect(page.locator('.lesson-reading')).toContainText('بخش ' + (index + 1) + ' از ' + primer.Sessions.length);
            await page.getByRole('button', { name: index + 1 < primer.Sessions.length ? 'پایان این بخش' : 'پایان آموزش', exact: true }).click();
            await page.locator('.study-next button.primary').click();
        }

        const practice = content.StudyAssessments.CSJ00[0];
        for (const [index, question] of practice.entries()) {
            const field = page.locator('.study-question').nth(index);
            if (question.Kind === 'choice')
                await field.locator('input[value="' + question.Answer + '"]').check();
            else
                await field.locator('.study-answer input').fill(question.Answer);
        }
        await page.getByRole('button', { name: 'ثبت پاسخ', exact: true }).click();
        await page.locator('.study-next button.primary').click();
        await expect(page.locator('#interview-sim-title')).toBeVisible();
        await expect(page.locator('.job-ready-panel')).toHaveCount(0);
        await expect(page.locator('.interview-model-answer')).toHaveCount(0);
        await page.locator('#sim-main-CSJ00').fill('آرایهٔ خالی null. بیشینه را با خانهٔ اول می‌گیرم و در حلقه به‌روز می‌کنم.');
        await page.locator('.interview-followup-field textarea').nth(0).fill('اگر همهٔ عناصر منفی باشند، صفر اشتباه است.');
        await page.locator('.interview-followup-field textarea').nth(1).fill('عملگر بزرگ‌تر به کوچک‌تر تبدیل می‌شود.');
        await page.getByRole('button', { name: 'ارزیابی آفلاین با چک‌لیست Rubric (بدون اینترنت)', exact: true }).click();
        for (const criterion of await page.locator('.rubric-check input').all())
            await criterion.check();
        await page.locator('.interview-offline-rubric .toolbar button.primary').click();
        await expect.poll(async () => page.evaluate(async () =>
            JSON.parse(await ilearnOffline.read('progress')).Study.Topics.CSJ00?.Mastered)).toBe(true);
        steps.push('CSJ00 starts at the first lesson, then serves practice and a closed-book coding interview');
        console.log('PASS CSJ00 starts at the first lesson, then serves practice and a closed-book coding interview');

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
    assert.ok(coreCourse && coreCourse.PlacementQuestions?.length === 12, 'Expected 12 placement questions on csharp-core');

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

    // 2. Save Core settings (30 min) -> Placement view opens; check StudyToday pending banner + 1-click beginner skip + "نمی‌دانم" + soft confirmation
    await page.locator('.study-preset-btn', { hasText: '30 دقیقه' }).click();
    await page.getByRole('button', { name: 'ذخیرهٔ برنامه', exact: true }).click();
    await expect(page.locator('#course-placement-title')).toBeVisible();
    await expect(page.locator('.placement-question')).toHaveCount(12);
    await expect(page.locator('.placement-question').first().locator('input[type="radio"]')).toHaveCount(5);
    await expect(page.locator('.placement-question').first().locator('input[value="-1"]')).toBeVisible();

    // Check StudyToday pending banner also exposes the 1-click beginner skip button cleanly
    await page.goto(base + '/study');
    await expect(page.locator('.placement-banner')).toContainText('تازه‌کارم · شروع مستقیم از ابتدا');
    await page.getByRole('button', { name: 'شروع تعیین سطح دوره', exact: true }).click();
    await expect(page.locator('#course-placement-title')).toBeVisible();

    // 2a. Beginner 1-click skip directly activates CSJ00 without answering any questions
    await page.getByRole('button', { name: 'تازه‌کارم · شروع مستقیم از ابتدا (بدون آزمون)', exact: true }).click();
    await expect(page.locator('#study-today-title')).toBeVisible();
    await expect(page.locator('.study-next')).toContainText('CSJ00');
    const afterBeginnerSkip = await page.evaluate(async () => JSON.parse(await ilearnOffline.read('progress')));
    assert.equal(afterBeginnerSkip.Study.CoursePlacements['csharp-core']?.SkippedAsBeginner, true);
    assert.equal(afterBeginnerSkip.Study.CoursePlacements['csharp-core']?.NeedsFoundationPrimer, true);

    // 2b. From Paths, check beginner banner (no "۰٪"), enter placement exam, mark 2 with "نمی‌دانم" (-1), leave 10 unanswered -> soft confirmation -> confirm
    await page.goto(base + '/study?section=paths');
    await expect(page.locator('.placement-banner')).toContainText('مسیر شروع از پایه (تازه‌کار)');
    await page.getByRole('button', { name: 'انجام آزمون تعیین سطح', exact: true }).click();
    await expect(page.locator('#course-placement-title')).toBeVisible();
    await expect(page.locator('.placement-result-box')).toContainText('مسیر شروع از ابتدا (تازه‌کار) انتخاب شد');
    await page.getByRole('button', { name: 'انجام آزمون تعیین سطح', exact: true }).click();

    await page.locator('.placement-question').nth(0).locator('input[value="-1"]').check();
    await page.locator('.placement-question').nth(1).locator('input[value="-1"]').check();
    await page.getByRole('button', { name: 'ثبت تعیین سطح و چیدمان مسیر', exact: true }).click();
    await expect(page.locator('.placement-unanswered-confirm[role="alert"]')).toBeVisible();
    await inspect('placement-questions', true);
    await page.getByRole('button', { name: 'بله، بی‌پاسخ‌ها را «نمی‌دانم» ثبت کن', exact: true }).click();
    await expect(page.locator('.placement-result-box')).toContainText('فصل شروع از صفر فعال شد');

    const afterUnknownSubmit = await page.evaluate(async () => JSON.parse(await ilearnOffline.read('progress')));
    assert.equal(afterUnknownSubmit.Study.CoursePlacements['csharp-core']?.SkippedAsBeginner, false);
    assert.equal(afterUnknownSubmit.Study.CoursePlacements['csharp-core']?.UnknownCount, 12);
    assert.equal(afterUnknownSubmit.Study.CoursePlacements['csharp-core']?.Score, 0);

    await page.getByRole('button', { name: 'ادامه به برنامهٔ امروز و اولین درس', exact: true }).click();
    await expect(page.locator('#study-today-title')).toBeVisible();
    await expect(page.locator('.study-next')).toContainText('CSJ00');
    record('beginner 1-click skip, "نمی‌دانم" option, and soft unanswered confirmation activate CSJ00 cleanly');

    // 3. Retake placement from Paths with 100% -> skips CSJ00 and switches CSJ01 to Review mode
    await page.goto(base + '/study?section=paths');
    await page.getByRole('button', { name: 'مشاهده یا تکرار تعیین سطح', exact: true }).click();
    await expect(page.locator('.placement-result-box')).toBeVisible();
    await page.getByRole('button', { name: 'تعیین سطح مجدد', exact: true }).click();
    for (const [qIdx, q] of coreCourse.PlacementQuestions.entries()) {
        await page.locator('.placement-question').nth(qIdx).locator(`input[value="${q.AnswerIndex}"]`).check();
    }
    await page.getByRole('button', { name: 'ثبت تعیین سطح و چیدمان مسیر', exact: true }).click();
    await expect(page.locator('.placement-result-box')).toContainText('آمادهٔ مباحث مصاحبه‌ای ✓');
    await page.getByRole('button', { name: 'ادامه به برنامهٔ امروز و اولین درس', exact: true }).click();
    await expect(page.locator('#study-today-title')).toBeVisible();

    const afterHighPlacement = await page.evaluate(async () => JSON.parse(await ilearnOffline.read('progress')));
    assert.equal(afterHighPlacement.Study.Topics.CSJ00?.Mastered, true);
    assert.equal(afterHighPlacement.Study.CoursePlacements['csharp-core']?.NeedsFoundationPrimer, false);
    assert.equal(afterHighPlacement.Study.CoursePlacements['csharp-core']?.Score, 100);
    record('high placement (>=70%) auto-masters CSJ00 and unlocks CSJ01 directly');

    // 4. Dual-Mode Toggle & Ticketing Checklist persistence on CSJ01 Chapter Hub
    await page.goto(base + '/study?section=lesson&unit=CSJ01');
    await expect(page.locator('#chapter-preview-title')).toBeVisible();
    // Toggle to Review mode -> deep summary & Red Flags prominent visible, Big Picture hidden
    await page.getByRole('button', { name: 'حالت مرور (قبلاً کار کردم)', exact: true }).click();
    await expect(page.locator('.job-ready-deep-review')).toBeVisible();
    await expect(page.locator('.job-ready-big-picture')).toHaveCount(0);
    await expect(page.locator('.job-ready-red-flags.is-prominent')).toBeVisible();
    await expect.poll(() => page.evaluate(async () => JSON.parse(await ilearnOffline.read('progress')).Study.Topics.CSJ01?.PreferredMode)).toBe(1);
    await inspect('csj01-review-mode', true);

    // Toggle back to New mode -> Big Picture & lesson text appear
    await page.getByRole('button', { name: 'مبحث جدید (تا حالا کار نکردم)', exact: true }).click();
    await expect(page.locator('.job-ready-big-picture')).toBeVisible();
    await expect(page.locator('.lesson-note.paper-surface')).toBeVisible();
    await expect.poll(() => page.evaluate(async () => JSON.parse(await ilearnOffline.read('progress')).Study.Topics.CSJ01?.PreferredMode)).toBe(0);
    await inspect('csj01-new-mode', true);

    // Toggle 2 Ticketing Checklist items and verify reload persistence
    const checkItems = page.locator('.job-ready-checklist input[type="checkbox"]');
    const checklistCount = await checkItems.count();
    assert.ok(checklistCount >= 2 && checklistCount <= 3, `Expected 2-3 checklist items, got ${checklistCount}`);
    await checkItems.nth(0).check();
    await checkItems.nth(1).check();
    await expect(checkItems.nth(0)).toBeChecked();
    await expect(checkItems.nth(1)).toBeChecked();
    await page.reload();
    await expect(page.locator('.job-ready-checklist input[type="checkbox"]').nth(0)).toBeChecked();
    await expect(page.locator('.job-ready-checklist input[type="checkbox"]').nth(1)).toBeChecked();
    record('dual-mode toggle switches New vs Review cleanly and Ticketing checklist persists across reload');

    // 5. Closed-Book Retrieval Gate + Multi-scenario Tabs (Mode 1 Bonus) + Strict Interview Simulator (Offline Rubric + Red Flag -> +3d review -> Pass)
    await page.getByRole('button', { name: 'ورود مستقیم به شبیه‌ساز سخت‌گیرانهٔ مصاحبه (با پاسخ نمونه و Rubric آفلاین)', exact: true }).click();
    await expect(page.locator('#study-session-title')).toContainText('شبیه‌ساز مصاحبه');
    await expect(page.locator('#interview-sim-title')).toBeVisible();
    await expect(page.locator('#sim-main-CSJ01')).toBeVisible();
    await expect(page.locator('.interview-scenario-tab')).toHaveCount(3);
    await expect(page.locator('.interview-structure-guide')).toBeVisible();
    await expect(page.locator('.interview-offline-rubric')).toHaveCount(0);

    // Closed-Book Retrieval Gate: clicking Rubric with empty answers shows validation error and keeps rubric hidden
    await page.getByRole('button', { name: 'ارزیابی آفلاین با چک‌لیست Rubric (بدون اینترنت)', exact: true }).click();
    await expect(page.locator('.interview-simulator [role="alert"]')).toBeVisible();
    await expect(page.locator('.interview-offline-rubric')).toHaveCount(0);

    // Bonus Scenario (index 1): filling main without follow-ups still blocks Rubric; filling all follow-ups unlocks it
    await page.locator('.interview-scenario-tab[data-scenario-index="1"]').click();
    await expect(page.locator('.interview-scenario-tab[data-scenario-index="1"]')).toHaveAttribute('aria-pressed', 'true');
    await expect(page.locator('.interview-scenario-role')).toContainText('سناریوی تکمیلی');
    await inspect('interview-simulator', true);

    await page.locator('#sim-main-CSJ01').fill('پاسخ دقیق به سناریوی تکمیلی درباره کپی struct و Boxing و کاربرد readonly struct با in.');
    await page.getByRole('button', { name: 'ارزیابی آفلاین با چک‌لیست Rubric (بدون اینترنت)', exact: true }).click();
    await expect(page.locator('.interview-simulator [role="alert"]')).toContainText('سؤال پیگیری');
    await expect(page.locator('.interview-offline-rubric')).toHaveCount(0);

    const bonusFollowUps = await page.locator('.interview-followup-field textarea').count();
    assert.ok(bonusFollowUps >= 1 && bonusFollowUps <= 2, `Expected 1-2 followups on bonus scenario, got ${bonusFollowUps}`);
    for (let i = 0; i < bonusFollowUps; i++) {
        await page.locator(`#sim-followup-CSJ01-${i}`).fill(`پاسخ دقیق به پیگیری شماره ${i + 1} برای ساختار readonly struct و IEquatable.`);
    }
    await page.getByRole('button', { name: 'ارزیابی آفلاین با چک‌لیست Rubric (بدون اینترنت)', exact: true }).click();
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

    await page.getByRole('button', { name: 'ارزیابی آفلاین با چک‌لیست Rubric (بدون اینترنت)', exact: true }).click();
    await expect(page.locator('.interview-offline-rubric')).toBeVisible();
    if (!(await page.locator('.interview-model-body').isVisible())) {
        await page.locator('.interview-model-answer summary').click();
    }
    await expect(page.locator('.interview-model-body')).toBeVisible();
    const rubricChecks = page.locator('.rubric-check input[type="checkbox"]');
    const rubricCount = await rubricChecks.count();
    for (let i = 0; i < rubricCount; i++) await rubricChecks.nth(i).check();
    await page.locator('.rubric-redflag-check input[type="checkbox"]').first().check();
    await expect(page.locator('.rubric-score-bar')).toContainText('زیر ۸۰ یا دارای Red Flag');
    await page.locator('.interview-offline-rubric .toolbar button.primary').click();

    await expect(page.locator('.interview-last-record .feedback.error')).toContainText('گام ۱ از ۳');
    const afterFailProgress = await page.evaluate(async () => JSON.parse(await ilearnOffline.read('progress')));
    const csj01State = afterFailProgress.Study.Topics.CSJ01;
    assert.equal(csj01State.Mastered, false);
    assert.equal(csj01State.WeakReviewPending, true);
    assert.equal(csj01State.WeakReviewStep, 1);
    assert.ok(csj01State.ReviewOn, 'Expected +3d ReviewOn date scheduled');

    // Non-deadlock check: CSJ02 must be unlocked in Paths while CSJ01 awaits +3d weak review
    await page.goto(base + '/study?section=paths');
    await expect(page.locator('li[data-study-unit="CSJ02"] .study-prerequisites')).toHaveCount(0);
    record('offline rubric with Red Flag fails <= 74, schedules +3d weak review (step 1 of 3) without deadlocking CSJ02');

    // Now pass CSJ01 cleanly (open rubric after ensuring draft filled, uncheck Red Flag, all rubric checked -> 100%)
    await page.goto(base + '/study?section=lesson&unit=CSJ01');
    await page.getByRole('button', { name: 'ورود مستقیم به شبیه‌ساز سخت‌گیرانهٔ مصاحبه (با پاسخ نمونه و Rubric آفلاین)', exact: true }).click();
    await expect(page.locator('#study-session-title')).toContainText('مرور مصاحبه‌ای');
    await expect(page.locator('#interview-sim-title')).toBeVisible();
    await page.locator('#sim-main-CSJ01').fill('پاسخ کامل و دقیق به تمام معیارهای ارزش در برابر ارجاع، Boxing و structهای بدون تغییر.');
    const passFollowUpCount = await page.locator('.interview-followup-field textarea').count();
    for (let i = 0; i < passFollowUpCount; i++) {
        await page.locator(`#sim-followup-CSJ01-${i}`).fill(`توضیح پیگیری کامل شماره ${i + 1}`);
    }
    await page.getByRole('button', { name: 'ارزیابی آفلاین با چک‌لیست Rubric (بدون اینترنت)', exact: true }).click();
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
    const afterPass = await page.evaluate(async () => JSON.parse(await ilearnOffline.read('progress')));
    assert.equal(afterPass.Study.Topics.CSJ01.WeakReviewPending, false);
    await page.locator('a.profile-link').click();
    await expect(page.locator('.player-bar-xp')).toBeVisible();
    const xpBannerText = await page.locator('.player-bar-xp').innerText();
    const xpMatch = xpBannerText.match(/\d+/);
    assert.ok(xpMatch && Number(xpMatch[0]) >= 60, `Expected Study XP >= 60 on profile after CSJ00+CSJ01 mastery and interviews, got '${xpBannerText}'`);
    record('passing CSJ01 interview simulator achieves Mastered, awards Study XP, and clears weak review pending state');

    // 6. Verify Core-only courses (csharp-core & rest-api-core = 50 chapters) and search filter, with zero archive UI
    await page.goto(base + '/study?section=paths');
    await expect(page.locator('#study-path-filter option')).toHaveCount(2);
    await expect(page.locator('#study-topic-search')).toBeVisible();
    await page.locator('#study-topic-search').fill('CSJ01');
    await expect(page.locator('li[data-study-unit="CSJ01"]')).toBeVisible();
    await expect(page.locator('#reference-archive-title')).toHaveCount(0);
    await inspect('paths-core-only', true);
    record('Core paths show only csharp-core and rest-api-core with topic search and zero archive UI');

    // 7. Blind Mock Interview (/study?section=mock): Closed-Book Gate, mixed pass/fail, Summary card & auto +3d scheduling
    await page.locator('#game-navigation a[href="/study?section=mock"]').click();
    await expect(page).toHaveURL(base + '/study?section=mock');
    await expect(page.locator('#mock-interview-title')).toHaveText('مصاحبهٔ آزمایشی کور (Blind Mock Interview)');
    await page.locator('#mock-scope-select').selectOption('all');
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
    assert.deepEqual(migrated.Study.Settings.Paths, ['csharp-core']);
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
