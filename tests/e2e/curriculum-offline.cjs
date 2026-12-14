const assert = require('node:assert/strict');
const { once } = require('node:events');
const { readFile } = require('node:fs/promises');
const { gunzipSync } = require('node:zlib');
const { chromium, expect } = require(process.env.PLAYWRIGHT_MODULE || 'E:/Products/RightPixel/src/rightpixel-web/node_modules/@playwright/test');
const server = require('./offline-server.cjs');

(async () => {
    server.listen(0, '127.0.0.1');
    await once(server, 'listening');
    const base = `http://127.0.0.1:${server.address().port}`;
    const browser = await chromium.launch({ channel: 'chrome', headless: true });
    const page = await browser.newPage();
    const errors = [];
    let allowExpected404 = false;
    page.on('pageerror', error => { console.error(error); errors.push(error.message); });
    page.on('console', message => {
        const text = message.text();
        if (message.type() === 'error') {
            console.error(text);
            if (!(allowExpected404 && text.includes('404'))) errors.push(text);
        }
        else if (message.type() === 'warning') console.error(text);
    });
    try {
        await page.route(base + '/seed', route => route.fulfill({ contentType: 'text/html', body: '<title>QA</title>' }));
        await page.goto(base + '/seed');
        await page.evaluate(() => new Promise((resolve, reject) => {
            const request = indexedDB.open('ILearnOffline', 2);
            request.onupgradeneeded = () => {
                request.result.createObjectStore('state').put('saved', 'qa-progress');
                request.result.createObjectStore('tutorChat', { keyPath: 'id', autoIncrement: true })
                    .add({ topic: 'QA', question: 'saved question', answer: 'saved answer' });
            };
            request.onsuccess = () => { request.result.close(); resolve(); };
            request.onerror = () => reject(request.error);
        }));
        await page.goto(base);
        await expect(page.locator('#profile-name')).toBeVisible({ timeout: 30000 });
        const packResponse = await fetch(base + '/curriculum.pack');
        assert.ok(packResponse.ok);
        const content = JSON.parse(gunzipSync(Buffer.from(await packResponse.arrayBuffer()))).Content;
        assert.deepEqual(await page.evaluate(async () => {
            const pack = await ilearnOffline.readCurriculum();
            const threads = await ilearnOffline.listChatThreads(1);
            const turns = threads.length ? await ilearnOffline.readThreadTurns(threads[0].id, null, 1) : [];
            return [pack.version.length, pack.bytes instanceof Uint8Array, await ilearnOffline.read('qa-progress'),
                turns[0]?.answer];
        }), [64, true, 'saved', 'saved answer']);

        await page.locator('#profile-name').fill('آزمون ذخیرهٔ آموزشی');
        await page.getByRole('button', { name: 'ساخت پروفایل و شروع' }).click();
        await expect(page).toHaveURL(/\/study$/);
        await expect(page.locator('.study-course-card[data-course-id="dev-foundations"]')).toHaveAttribute('aria-pressed', 'true');
        await page.locator('.study-course-card[data-course-id="csharp-core"]').click();
        await page.locator('.study-course-card[data-course-id="dev-foundations"]').click();
        await expect(page.locator('.study-course-card[data-course-id="csharp-core"]')).toHaveAttribute('aria-pressed', 'true');
        await page.getByRole('button', { name: 'ذخیرهٔ برنامه', exact: true }).click();
        await expect(page.locator('#course-placement-title')).toBeVisible();
        await page.getByRole('button', { name: 'تازه‌کارم · شروع مستقیم از ابتدا', exact: true }).click();
        await expect(page.getByRole('heading', { name: /^امروز/ })).toBeVisible();

        const exports = /\/curriculum\.(pack|version)(?:\?|$)/;
        allowExpected404 = true;
        await page.route(exports, route => route.fulfill({ status: 404 }));
        const firstChapter = content.Lessons.find(chapter => chapter.Id === 'CSJ00');
        const first = firstChapter.Sessions[0];
        await page.goto(base + '/study?section=lesson&unit=CSJ00&session=0');
        await expect(page.getByText(first.Title, { exact: true }).first()).toBeVisible({ timeout: 30000 });
        for (const removed of ['/code-room', '/interview', '/lobby']) {
            await page.goto(base + removed);
            await expect(page.getByRole('heading', { name: 'این صفحه پیدا نشد' })).toBeVisible();
            await expect(page.locator('a[href="/study"]')).toBeVisible();
        }
        await page.goto(base + '/study?section=lesson&unit=CSJ00&session=0');
        await page.unroute(exports);
        allowExpected404 = false;
        console.log('PASS IndexedDB v2 upgrade, Core bootstrap, removed route NotFound, and reload with unavailable export');

        const installedVersion = await page.evaluate(async () => (await ilearnOffline.readCurriculum()).version);
        await page.route(exports, route => route.fulfill({ body: route.request().url().includes('.version') ? 'a'.repeat(64) : 'invalid pack' }));
        await page.reload();
        await expect(page.getByText(first.Title, { exact: true }).first()).toBeVisible({ timeout: 30000 });
        assert.equal(await page.evaluate(async () => (await ilearnOffline.readCurriculum()).version), installedVersion);
        await page.unroute(exports);
        console.log('PASS invalid export leaves the installed curriculum intact');

        await page.goto(base + '/study?section=lesson&unit=CSJ01&session=1');
        await expect(page.locator('#chapter-preview-title')).toBeVisible();
        await expect(page.locator('.lesson-reading h3').first()).toContainText('Boxing');
        console.log('PASS direct Core lesson session navigation renders cleanly');

        assert.equal(firstChapter.Activities.length, 0);
        assert.equal(content.Courses.some(c => (c.PlacementQuestions?.length || 0) > 0), false);
        assert.equal(content.StudyAssessments ?? null, null);
        assert.equal(content.Lessons.reduce((n, l) => n + (l.PracticalLabs?.length || 0), 0), 136);
        await page.goto(base + '/study?section=lesson&unit=CSJ00&session=0');
        await expect(page.locator('.lesson-part-practice')).toHaveCount(0);
        await expect(page.locator('.study-main')).toContainText('CSJ00-LAB-01');
        await expect(page.locator('.study-main')).toContainText('CSJ00-LAB-02');
        console.log('PASS pure Modular v4 pack (53 chapters, 136 PRIMM labs, 0 MCQs) renders cleanly');

        const chapter = base + '/study?section=paths&unit=CSJ00';
        const saved = () => page.evaluate(async () => JSON.parse(await ilearnOffline.read('progress')).Study.Topics.CSJ00);

        // Complete CSJ00 ChapterBriefing, Lessons 0..1, test leave/resume PRIMM checkpoint draft in IndexedDB on CSJ00-LAB-01, then complete CSJ00 + Interview
        await page.goto(chapter);
        await page.locator('li[data-study-unit="CSJ00"]').getByRole('button', { name: /^(?:شروع رسمی|ادامهٔ رسمی|ادامهٔ معارفه|شروع درس)/ }).click();
        await expect(page.locator('.chapter-briefing')).toBeVisible();
        await page.getByRole('button', { name: 'شروع درس اول فصل', exact: true }).click();
        await expect(page.locator('.chapter-briefing')).toHaveCount(0);

        let guard = 0, testedLabLeave = false;
        while (guard++ < 20) {
            if (await page.locator('#interview-sim-title').isVisible().catch(() => false))
                break;
            if (await page.locator('.practical-lab').isVisible().catch(() => false)) {
                const draftText = 'پیش‌بینی تقسیم صحیح int روی decimal در قیمت تخفیف ShopCore';
                const logDraft = 'بررسی CSJ00Lab01Tests در ShopCore انجام شد';
                if (!testedLabLeave) {
                    testedLabLeave = true;
                    await expect(page.locator('.lab-primm-locked')).toBeVisible();
                    await page.locator('.is-primm-predict textarea').fill(draftText);
                    await expect(page.locator('.lab-primm-locked')).toHaveCount(0);
                    await expect(page.locator('.lab-primm-stage.is-investigate')).toBeVisible();
                    await expect(page.locator('.lab-primm-stage.is-modify')).toBeVisible();
                    await expect(page.locator('.lab-primm-stage.is-make')).toBeVisible();
                    await page.locator('.lab-checkpoints input[type="checkbox"]').first().check();
                    await page.locator('.lab-field textarea').last().fill(logDraft);
                    await page.getByRole('button', { name: 'بازگشت / ذخیره و ادامه در زمان دیگر', exact: true }).click();
                    await expect(page).toHaveURL(/\/study$/);
                    // Resume from Today (regular or empty-diagnosis bonus/continue) and verify IndexedDB restored Predict + Checkpoint + ReadmeLog
                    await page.locator('.study-next button.primary, .study-empty-diagnosis button.primary').first().click();
                    await expect(page.locator('.is-primm-predict textarea')).toHaveValue(draftText);
                    await expect(page.locator('.lab-field textarea').last()).toHaveValue(logDraft);
                } else {
                    await page.locator('.is-primm-predict textarea').fill(draftText);
                }
                const labHeading = await page.locator('#study-session-title').innerText();
                for (const cb of await page.locator('.lab-checkpoints input[type="checkbox"]').all())
                    await cb.check();
                await page.getByRole('button', { name: 'تکمیل آزمایشگاه و ادامه', exact: true }).click();
                await expect.poll(async () =>
                    (await page.locator('#interview-sim-title').isVisible().catch(() => false)) ||
                    (await page.locator('#study-today-title').isVisible().catch(() => false)) ||
                    ((await page.locator('#study-session-title').innerText().catch(() => '')) !== labHeading)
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
        assert.ok(testedLabLeave, 'Expected CSJ00-LAB-01 leave/resume checkpoint cycle to run');

        await expect(page.locator('#interview-sim-title')).toBeVisible({ timeout: 15000 });
        await page.locator('#sim-main-CSJ00').fill('از decimal برای قیمت و TryGetValue برای خواندن ایمن دیکشنری استفاده می‌کنم.');
        const followUpAreas = page.locator('.interview-followup-field textarea');
        for (let fi = 0; fi < await followUpAreas.count(); fi++)
            await followUpAreas.nth(fi).fill('پاسخ دقیق به سؤال تکمیلی مصاحبه برای ثبت تسلط.');
        await page.getByRole('button', { name: 'نمایش معیارهای پاسخ استاندارد و خودارزیابی (آفلاین)', exact: true }).click();
        for (const criterion of await page.locator('.rubric-check input').all())
            await criterion.check();
        await page.locator('.interview-offline-rubric .toolbar button.primary').click();
        await expect.poll(async () => (await saved()).Mastered).toBe(true);
        console.log('PASS Modular v4 briefing, PRIMM lab draft restore from IndexedDB, closed-book interview, and CSJ00 mastery');

        // Seed CSJ01 mastered to verify CSJ02 Modular v4 navigation and non-premature mastery
        await page.evaluate(async () => {
            const progress = JSON.parse(await ilearnOffline.read('progress'));
            progress.Study.Topics.CSJ01 = { Stage: 4, Mastered: true, EverMastered: true, Attempts: [], Sessions: [] };
            await ilearnOffline.write('progress', JSON.stringify(progress));
        });
        const csj02Url = base + '/study?section=paths&unit=CSJ02';
        await page.goto(csj02Url);
        await page.locator('li[data-study-unit="CSJ02"]').getByRole('button', { name: /^(?:شروع رسمی|ادامهٔ رسمی|ادامهٔ معارفه|شروع درس)/ }).click();
        await expect(page.locator('.chapter-briefing')).toBeVisible();
        await page.getByRole('button', { name: 'شروع درس اول فصل', exact: true }).click();
        await expect(page.locator('.chapter-briefing')).toHaveCount(0);
        const csj02State = await page.evaluate(async () => JSON.parse(await ilearnOffline.read('progress')).Study.Topics.CSJ02);
        assert.equal(csj02State.Mastered, false);
        assert.equal(csj02State.BriefingCompleted, true);
        console.log('PASS CSJ02 Modular v4 progression persists cleanly without premature mastery');

        // Verify zero archive links and Core Paths exposes only csharp-core & rest-api-core
        await expect(page.locator('#game-navigation a[href*="section=reference"]')).toHaveCount(0);
        await page.goto(base + '/study?section=paths');
        await expect(page.locator('#study-path-filter')).toBeVisible({ timeout: 30000 });
        const actualPaths = await page.locator('#study-path-filter option').evaluateAll(els => els.map(e => e.value));
        assert.deepEqual(actualPaths, ['dev-foundations', 'csharp-core', 'rest-api-core']);
        await page.locator('#study-path-filter').selectOption('dev-foundations');
        await expect(page.locator('li[data-study-unit="DEV00"]')).toBeVisible();
        await page.locator('#study-path-filter').selectOption('csharp-core');
        await expect(page.locator('li[data-study-unit="CSJ01"]')).toBeVisible();
        await page.locator('#study-path-filter').selectOption('rest-api-core');
        await expect(page.locator('li[data-study-unit="RAJ01"]')).toBeVisible();
        console.log('PASS Core paths expose dev-foundations, csharp-core, and rest-api-core without archive navigation');

        const longerAnswer = 'پاسخ تشریحی '.repeat(20);
        const seedLab = {
            ChapterId: 'CSJ18',
            LabId: 'CSJ18-LAB-01',
            Status: 'InProgress',
            CompletedOnce: false,
            CurrentStep: 1,
            PredictAnswer: 'پیش‌بینی آزمایش',
            CompletedCheckpoints: ['predict'],
            SpentSeconds: 90,
            RemainingEstimatedMinutes: 10,
            ReadmeLogDraft: 'یادداشت',
            StartedAt: '2026-12-06T10:00:00Z',
            CompletedAt: null,
            UpdatedAt: '2026-12-06T10:05:00Z'
        };
        const seedAttempt = {
            Id: '11111111-1111-4111-8111-111111111111',
            ChapterId: 'CSJ00',
            ScenarioOrder: 0,
            AttemptMode: 'Official',
            EvaluationMode: 'offline-rubric',
            MainAnswer: longerAnswer,
            FollowUpAnswers: ['پاسخ اول'],
            CheckedRubricIndices: [0],
            TriggeredRedFlagIndices: [],
            Score: 80,
            PassThreshold: 70,
            Passed: true,
            MissedCriteria: [],
            RoutedLessonResumeIndices: [],
            RoutedLabIds: [],
            CreatedAt: '2026-12-06T10:00:00Z'
        };
        await page.evaluate(async ({ answer, lab, attempt }) => {
            const bundle = JSON.parse(await ilearnOffline.loadProgressWithStores());
            const loaded = JSON.parse(bundle.ProgressJson);
            const topic = loaded.Study.Topics.CSJ00;
            topic.Draft = [answer];
            topic.InterviewAttempts[0].MainAnswer = answer;
            await ilearnOffline.saveProgressWithStores(
                JSON.stringify(loaded),
                JSON.stringify([lab]),
                JSON.stringify([attempt]));
        }, { answer: longerAnswer, lab: seedLab, attempt: seedAttempt });
        await page.goto(base + '/profile');
        const exportFile = page.waitForEvent('download');
        await page.getByRole('button', { name: 'ذخیره فایل پشتیبان' }).click();
        const exported = JSON.parse(await readFile(await (await exportFile).path(), 'utf8'));
        assert.equal(exported.Version, 1);
        assert.equal(exported.Progress.Version, 3);
        assert.equal(exported.Progress.Study.Topics.CSJ00.Draft[0], longerAnswer);
        assert.equal(exported.Progress.Study.LabProgress['CSJ18-LAB-01']?.PredictAnswer, 'پیش‌بینی آزمایش');
        // Append-only IndexedDB store preserves prior official CSJ00 attempt plus newly appended seedAttempt
        assert.equal(exported.Progress.Study.AssessmentAttempts?.length, 2);
        assert.ok(exported.Progress.Study.AssessmentAttempts?.some(a => a.Id === '11111111-1111-4111-8111-111111111111'));
        const file = page.locator('#backup-file');
        const chooseBackup = backup => file.setInputFiles({
            name: 'ILearn-backup.json', mimeType: 'application/json', buffer: Buffer.from(JSON.stringify(backup))
        });
        const restore = page.getByRole('button', { name: 'جایگزینی سیو با پشتیبان' });
        const malformed = structuredClone(exported);
        malformed.Progress.Study.Topics.CSJ00.InterviewAttempts = null;
        await chooseBackup(malformed);
        await expect(page.getByRole('alert').filter({ hasText: 'فایل پشتیبان معتبر نیست' })).toBeVisible();
        await expect(restore).toHaveCount(0);
        const readRehydrated = () => page.evaluate(async () => {
            const b = JSON.parse(await ilearnOffline.loadProgressWithStores());
            const p = JSON.parse(b.ProgressJson);
            if (b.Labs?.length) p.Study.LabProgress = Object.fromEntries(b.Labs.map(x => [x.LabId, x]));
            if (b.Attempts?.length) p.Study.AssessmentAttempts = b.Attempts;
            return p;
        });
        assert.deepEqual(await readRehydrated(), exported.Progress);

        await page.evaluate(() => ilearnOffline.write('progress', '{corrupted'));
        await page.reload();
        await expect(page.getByRole('alert').filter({ hasText: 'سیو محلی باز نشد' })).toBeVisible();
        await chooseBackup(exported);
        await expect(restore).toBeVisible();
        await page.getByRole('button', { name: 'انصراف', exact: true }).click();
        await expect(file).toHaveValue('');
        assert.equal(await page.evaluate(() => ilearnOffline.read('progress')), '{corrupted');
        await chooseBackup(exported);
        await expect(restore).toBeVisible();
        await Promise.all([page.waitForEvent('framenavigated'), restore.click()]);
        await expect(page.locator('#profile-name')).toHaveValue(exported.Profile.Name);
        const restored = await readRehydrated();
        assert.equal(restored.Revision, exported.Progress.Revision + 1);
        assert.deepEqual(restored.Study, exported.Progress.Study);
        console.log('PASS backup validates current study state, preserves long answers, and restores over corrupt local progress');
        assert.deepEqual(errors, []);
    } finally {
        await browser.close();
    }
})().catch(error => { console.error(error); process.exitCode = 1; })
    .finally(() => server.close());
