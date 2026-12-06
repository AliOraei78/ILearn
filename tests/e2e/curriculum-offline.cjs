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
        await expect(page.locator('.study-course-card[data-course-id="csharp-core"]')).toHaveAttribute('aria-pressed', 'true');
        await page.getByRole('button', { name: 'ذخیرهٔ برنامه', exact: true }).click();
        await expect(page.locator('#course-placement-title')).toBeVisible();
        await page.getByRole('button', { name: 'تازه‌کارم · شروع مستقیم از ابتدا (بدون آزمون)', exact: true }).click();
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

        const csj00Workshop = firstChapter.Activities.find(activity => activity.Id === 'workshop');
        assert.match(csj00Workshop.Hint, /TryGetValue/);
        await page.goto(base + '/study?section=lesson&unit=CSJ00&session=2');
        const workshop = page.locator('details.study-question[data-activity-kind="workshop"]').filter({ hasText: csj00Workshop.Title });
        await workshop.locator('summary').first().click();
        await expect(workshop.getByText(/GetStatus\(statuses, 101\)/).first()).toBeVisible();
        await expect(workshop.getByText('پاسخ و معیار بررسی', { exact: true })).toHaveCount(0);
        await workshop.getByText('راهنما', { exact: true }).click();
        await expect(workshop.getByText('TryGetValue', { exact: false }).first()).toBeVisible();
        await workshop.locator('textarea').fill(csj00Workshop.SolutionCode);
        await workshop.getByRole('button', { name: 'مقایسه با پاسخ مرجع' }).click();
        await expect(workshop.getByText('پاسخ و معیار بررسی', { exact: true })).toBeVisible();
        console.log('PASS workshop guidance, starter contract preview, and free reference comparison');

        const activity = firstChapter.Activities.find(item => item.Kind === 'choice' && firstChapter.Sessions[0].ActivityIds.includes(item.Id));
        assert.ok(activity);
        await page.goto(base + '/study?section=lesson&unit=CSJ00&session=0');
        const options = page.locator(`input[name="guided-${activity.Id}"]`);
        const free = page.locator('details.study-question').filter({ has: options });
        await free.locator('summary').first().click();
        const check = free.getByRole('button', { name: 'بررسی انتخاب' });
        await expect(check).toBeDisabled();
        const beforePractice = await page.evaluate(() => ilearnOffline.read('progress'));
        await expect(free.getByText('پاسخ و معیار بررسی', { exact: true })).toHaveCount(0);
        const wrong = activity.Options.findIndex((_, index) => !activity.Answers.includes(String(index)));
        await options.nth(wrong).check();
        await check.click();
        const wrongHintSnippet = activity.OptionHints[wrong].replace(/`/g, '').slice(0, 18);
        await expect(free.getByRole('status')).toContainText(wrongHintSnippet);
        await expect(free.locator('details').filter({
            has: page.getByText('پاسخ و معیار بررسی', { exact: true })
        })).not.toHaveAttribute('open');
        for (const answer of activity.Answers) await options.nth(Number(answer)).check();
        await check.click();
        await expect(free.getByRole('status')).toHaveText('درست بود.');
        assert.equal(await page.evaluate(() => ilearnOffline.read('progress')), beforePractice);
        console.log('PASS free choice practice gives diagnostic feedback without changing progress');

        const chapter = base + '/study?section=paths&unit=CSJ00';
        const startLesson = () => page.getByRole('button', { name: /^(?:شروع درس|شروع رسمی(?: \(خارج از برنامهٔ روزانه\))?|ادامهٔ آموزش(?: \(خارج از برنامهٔ روزانه\))?)$/ }).click();
        const saved = () => page.evaluate(async () => JSON.parse(await ilearnOffline.read('progress')).Study.Topics.CSJ00);
        const transfer = firstChapter.Activities.find(item => item.Id === 'primer-class-stack-choice');
        assert.ok(transfer.ContentVersion > 0);
        for (let part = 0; part < 4; part++) {
            if (part === 3) {
                await page.evaluate(async ({ actId, priorVersion }) => {
                    const progress = JSON.parse(await ilearnOffline.read('progress'));
                    progress.Study.Topics.CSJ00.GuidedResponses[actId] = {
                        Draft: '', Choices: ['1'], Checked: true, ContentVersion: priorVersion
                    };
                    await ilearnOffline.write('progress', JSON.stringify(progress));
                }, { actId: transfer.Id, priorVersion: transfer.ContentVersion - 1 });
            }
            await page.goto(chapter);
            await startLesson();
            if (part === 0) {
                const practice = page.locator('details.study-question').filter({ hasText: 'تمرین کوتاه' });
                const draft = 'Console.WriteLine(5 + 2);';
                await practice.locator('summary').first().click();
                await expect(practice.getByText('پاسخ و معیار بررسی', { exact: true })).toHaveCount(0);
                await expect(practice.getByRole('button', { name: 'ذخیره و دیدن پاسخ مرجع' })).toBeDisabled();
                await practice.locator('textarea').fill(draft);
                await page.getByRole('button', { name: 'بازگشت / ذخیره و ادامه در زمان دیگر', exact: true }).click();
                await expect(page).toHaveURL(/\/study$/);
                await page.goto(chapter);
                await startLesson();
                await practice.locator('summary').first().click();
                await expect(practice.locator('textarea')).toHaveValue(draft);
                await practice.getByRole('button', { name: 'ذخیره و دیدن پاسخ مرجع' }).click();
                await expect(practice.getByText('پاسخ و معیار بررسی', { exact: true })).toBeVisible();
                await expect.poll(async () => (await saved()).GuidedResponses['section-practice/0']?.Checked).toBe(true);
                console.log('PASS section practice captures the attempt before showing reference and restores draft');
            }
            if (part === 3) {
                const exercise = page.locator(`details.study-question`).filter({ has: page.locator(`input[name="guided-${transfer.Id}"]`) });
                await exercise.locator('summary').first().click();
                const verify = exercise.getByRole('button', { name: 'بررسی انتخاب' });
                await expect(verify).toBeDisabled();
                await exercise.locator(`input[name="guided-${transfer.Id}"][value="${transfer.Answers[0]}"]`).check();
                await verify.click();
                await expect(exercise.getByRole('status')).toHaveText('درست بود.');
                await expect.poll(async () => (await saved()).GuidedResponses[transfer.Id]?.ContentVersion).toBe(transfer.ContentVersion);
                console.log('PASS revised exercise ignores older saved selection and stores new answer version');
            }
            await page.getByRole('button', { name: part === 3 ? 'پایان آموزش' : 'پایان این بخش', exact: true }).click();
            await expect(page).toHaveURL(/\/study$/);
        }

        const normText = value => value.replace(/`/g, '').replace(/\s+/g, ' ').trim();
        async function solveQuestions(questions, wrong = false) {
            for (const [index, question] of questions.entries()) {
                const field = page.locator('fieldset.study-question').nth(index);
                const kind = question.Kind || (question.Options ? 'choice' : 'number');
                if (kind === 'choice') {
                    const answer = wrong ? String((Number(question.Answer) + 1) % question.Options.length) : question.Answer;
                    await field.locator(`input[value="${answer}"]`).check();
                } else if (kind === 'multi-choice') {
                    const correctSet = question.Answer.split(',');
                    if (wrong) {
                        const wrongIdx = String((Number(correctSet[0]) + 1) % question.Options.length);
                        await field.locator(`input[value="${wrongIdx}"]`).check();
                    } else {
                        for (const ans of correctSet) await field.locator(`input[value="${ans}"]`).check();
                    }
                } else if (kind === 'bug-line') {
                    const lineCount = (question.Code || '').split(/\r?\n/).length;
                    const answer = wrong ? String((Number(question.Answer) % lineCount) + 1) : question.Answer;
                    await field.locator(`input[value="${answer}"]`).check();
                } else if (kind === 'order') {
                    await expect(field.locator('.order-item .order-text').first()).toBeVisible({ timeout: 15000 });
                    if (wrong) {
                        await field.getByRole('button', { name: 'تأیید همین ترتیب', exact: true }).click();
                    } else {
                        const wanted = question.Answer.split(',').map(i => normText(question.Options[Number(i)]));
                        for (let targetPos = 0; targetPos < wanted.length; targetPos++) {
                            while (true) {
                                const texts = await field.locator('.order-item .order-text').allInnerTexts();
                                const currentPos = texts.findIndex(t => normText(t) === wanted[targetPos]);
                                assert.ok(currentPos >= targetPos, `Assessment order item missing: ${wanted[targetPos]}`);
                                if (currentPos === targetPos) break;
                                await field.getByRole('button', { name: `انتقال مورد ${currentPos + 1} به بالا`, exact: true }).click();
                            }
                        }
                    }
                } else if (kind === 'code-fix') {
                    await field.locator('textarea').fill(wrong ? 'INVALID_SYNTAX();' : question.Answer);
                } else {
                    await field.locator('input, textarea').first().fill(wrong ? 'INVALID_INPUT' : question.Answer);
                }
            }
        }

        const bank = content.StudyAssessments.CSJ00;
        async function answerStage(label, expectedQuestions, wrong = false, targetUrl = chapter, candidateBank = null) {
            await page.goto(targetUrl);
            const continueBtn = page.getByRole('button', { name: new RegExp('^ادامهٔ ' + label + '(?: \\(خارج از برنامهٔ روزانه\\))?$') });
            await expect(continueBtn).toBeVisible({ timeout: 15000 });
            await continueBtn.click();
            let questions = expectedQuestions;
            if (candidateBank) {
                const firstFieldText = normText(await page.locator('fieldset.study-question').first().innerText());
                const matched = candidateBank.find(v => firstFieldText.includes(normText(v[0].Prompt.split('\n')[0])));
                if (matched) questions = matched;
            }
            await solveQuestions(questions, wrong);
            await page.getByRole('button', { name: 'ثبت پاسخ', exact: true }).click();
            const review = page.getByRole('region', { name: 'بازخورد پاسخ‌ها' });
            await expect(review).toBeVisible({ timeout: 15000 });
            if (!wrong) await expect(page).toHaveURL(/\/study$/);
            await expect(review.locator('details')).toHaveCount(questions.length);
            await expect(review.locator('details[open]')).toHaveCount(wrong ? questions.length : 0);
            return review;
        }

        // First fail CSJ00[0] practice to verify OptionHints diagnostic feedback, then pass CSJ00[1] (choice + bug-line)
        const practiceReview = await answerStage('تمرین', bank[0], true, chapter, bank);
        const firstWrongIdx = (Number(bank[0][0].Answer) + 1) % bank[0][0].Options.length;
        await expect(practiceReview).toContainText(normText(bank[0][0].OptionHints[firstWrongIdx]).slice(0, 20));
        await answerStage('تمرین', bank[1], false, chapter, bank);

        // CSJ00 Stage 2 serves Closed-Book Coding Interview Simulator -> complete offline rubric to earn Mastery
        await page.goto(chapter);
        await page.getByRole('button', { name: /^ادامهٔ شبیه‌ساز مصاحبه(?: \(خارج از برنامهٔ روزانه\))?$/ }).click();
        await expect(page.locator('#interview-sim-title')).toBeVisible({ timeout: 15000 });
        await page.locator('#sim-main-CSJ00').fill('آرایهٔ خالی را بررسی می‌کنم و مقدار بیشینه را با عنصر اول مقداردهی می‌کنم.');
        const followUpAreas = page.locator('.interview-followup-field textarea');
        for (let fi = 0; fi < await followUpAreas.count(); fi++)
            await followUpAreas.nth(fi).fill('پاسخ دقیق به سؤال تکمیلی مصاحبه برای ثبت تسلط.');
        await page.getByRole('button', { name: 'ارزیابی آفلاین با چک‌لیست Rubric (بدون اینترنت)', exact: true }).click();
        for (const criterion of await page.locator('.rubric-check input').all())
            await criterion.check();
        await page.locator('.interview-offline-rubric .toolbar button.primary').click();
        await expect.poll(async () => (await saved()).Mastered).toBe(true);
        console.log('PASS OptionHints feedback, bug-line practice, closed-book interview simulator, and CSJ00 mastery');

        // Verify independent quiz variants (code-blank on CSJ00[2] and code-fix on CSJ00[3]) via free retake
        await page.goto(chapter);
        await page.getByRole('button', { name: 'آزمون مجدد آزاد', exact: true }).click();
        for (const variantIdx of [0, 1]) {
            const pickVariantBtn = page.locator('.study-variant-picker button').nth(variantIdx);
            await pickVariantBtn.click();
            await solveQuestions(bank[2 + variantIdx], false);
            await page.getByRole('button', { name: 'ثبت و بررسی پاسخ', exact: true }).click();
            await expect(page.locator('.study-main .feedback').first()).toContainText('100 از ۱۰۰');
        }
        console.log('PASS independent assessment variants (code-blank and code-fix) grade deterministically');

        // Seed CSJ01 mastered to verify official CSJ02 guided order exercise and workshop textarea draft resume
        await page.evaluate(async () => {
            const progress = JSON.parse(await ilearnOffline.read('progress'));
            progress.Study.Topics.CSJ01 = { Stage: 4, Mastered: true, Attempts: [], Sessions: [] };
            await ilearnOffline.write('progress', JSON.stringify(progress));
        });
        const csj02 = content.Lessons.find(x => x.Id === 'CSJ02');
        const csj02Url = base + '/study?section=paths&unit=CSJ02';
        await page.goto(csj02Url);
        await startLesson();
        await page.getByRole('button', { name: 'پایان این بخش', exact: true }).click();
        await expect(page).toHaveURL(/\/study$/);
        await page.goto(csj02Url);
        await startLesson();

        const orderActivity = csj02.Activities.find(a => a.Kind === 'order');
        const guidedOrder = page.locator('details.study-question[data-activity-kind="order"]').filter({ hasText: orderActivity.Title }).first();
        await guidedOrder.locator('summary').first().click();
        for (let targetPos = 0; targetPos < orderActivity.Answers.length; targetPos++) {
            const wantText = normText(orderActivity.Options[Number(orderActivity.Answers[targetPos])]);
            while (true) {
                const texts = await guidedOrder.locator('.order-item .order-text').allInnerTexts();
                const currentPos = texts.findIndex(t => normText(t) === wantText);
                assert.ok(currentPos >= targetPos, `Order item not found at >= ${targetPos}: ${wantText}`);
                if (currentPos === targetPos) break;
                await guidedOrder.getByRole('button', { name: `انتقال مورد ${currentPos + 1} به بالا`, exact: true }).click();
            }
        }
        await guidedOrder.getByRole('button', { name: 'بررسی پاسخ', exact: true }).click();
        await expect(guidedOrder.getByRole('status')).toHaveText('درست بود.');
        const savedCsj02 = () => page.evaluate(async () => JSON.parse(await ilearnOffline.read('progress')).Study.Topics.CSJ02);
        await expect.poll(async () => (await savedCsj02()).GuidedResponses[orderActivity.Id]?.Checked).toBe(true);

        const csj02Workshop = csj02.Activities.find(a => a.Kind === 'workshop');
        const guidedWorkshop = page.locator('details.study-question[data-activity-kind="workshop"]').filter({ hasText: csj02Workshop.Title }).first();
        await guidedWorkshop.locator('summary').first().click();
        await guidedWorkshop.locator('textarea').fill(csj02Workshop.SolutionCode);
        await guidedWorkshop.getByRole('button', { name: 'ذخیره و دیدن پاسخ مرجع', exact: true }).click();
        await expect.poll(async () => (await savedCsj02()).GuidedResponses[csj02Workshop.Id]?.Checked).toBe(true);
        const editedDraft = 'public sealed record TenantTicketKey(string Tenant, int TicketId);';
        await guidedWorkshop.locator('textarea').fill(editedDraft);
        await page.getByRole('button', { name: 'بازگشت / ذخیره و ادامه در زمان دیگر', exact: true }).click();
        await expect(page).toHaveURL(/\/study$/);
        await page.goto(csj02Url);
        await startLesson();
        await guidedWorkshop.locator('summary').first().click();
        await expect(guidedWorkshop.locator('textarea')).toHaveValue(editedDraft);
        assert.equal((await savedCsj02()).Mastered, false);
        console.log('PASS study session order exercise and workshop textarea draft resume from IndexedDB');

        // Verify remaining guided interactive kinds (match, bug-line, fill-blank, repair, explain)
        const testGuidedKind = async (lessonId, sessionIndex, kind, solve) => {
            const ch = content.Lessons.find(x => x.Id === lessonId);
            const act = ch.Activities.find(x => x.Kind === kind && ch.Sessions[sessionIndex].ActivityIds.includes(x.Id));
            assert.ok(act, `Missing guided ${kind} in ${lessonId}[${sessionIndex}]`);
            await page.goto(base + `/study?section=lesson&unit=${lessonId}&session=${sessionIndex}`);
            const box = page.locator(`details.study-question[data-activity-kind="${act.Kind}"]`).first();
            await box.locator('summary').first().click();
            await solve(box, act);
        };
        await testGuidedKind('CSJ02', 0, 'match', async (box, act) => {
            for (const pair of act.Answers) {
                const [r] = pair.split(':');
                await box.locator(`#match-${act.Id}-${r}`).selectOption(pair);
            }
            await box.getByRole('button', { name: 'بررسی پاسخ', exact: true }).click();
            await expect(box.getByRole('status')).toHaveText('درست بود.');
        });
        await testGuidedKind('CSJ01', 1, 'bug-line', async (box, act) => {
            await box.locator(`input[name="guided-${act.Id}"][value="${act.Answers[0]}"]`).check();
            await box.getByRole('button', { name: 'بررسی پاسخ', exact: true }).click();
            await expect(box.getByRole('status')).toHaveText('درست بود.');
        });
        await testGuidedKind('CSJ01', 0, 'fill-blank', async (box, act) => {
            await box.locator('input').fill(act.Solution);
            await box.getByRole('button', { name: 'بررسی پاسخ', exact: true }).click();
            await expect(box.getByRole('status')).toHaveText('درست بود.');
        });
        await testGuidedKind('CSJ03', 0, 'repair', async (box, act) => {
            await box.getByRole('button', { name: 'شروع از کد مسئله', exact: true }).click();
            await expect(box.locator('textarea')).toHaveValue(act.Code);
            await box.locator('textarea').fill(act.SolutionCode);
            await box.getByRole('button', { name: 'مقایسه با پاسخ مرجع', exact: true }).click();
            await expect(box.getByRole('status')).toContainText('هم‌خوانی دارد');
        });
        await testGuidedKind('CSJ01', 1, 'explain', async (box, act) => {
            await box.locator('textarea').fill(act.Solution);
            await box.getByRole('button', { name: 'مقایسه با پاسخ مرجع', exact: true }).click();
            await expect(box.getByText('پاسخ و معیار بررسی', { exact: true })).toBeVisible();
        });
        console.log('PASS guided match, bug-line, fill-blank, repair, and explain exercises render and grade deterministically');

        // Verify multi-choice (CSJ05[0]) and order (CSJ16[0]) assessment kinds via free practice
        for (const [unitId, qs] of [['CSJ05', content.StudyAssessments.CSJ05[0]], ['CSJ16', content.StudyAssessments.CSJ16[0]]]) {
            await page.goto(base + `/study?section=practice&unit=${unitId}`);
            await expect(page.locator('.study-session')).toContainText(unitId, { timeout: 15000 });
            await expect(page.locator('fieldset.study-question').first()).toBeVisible({ timeout: 15000 });
            await solveQuestions(qs, false);
            await page.getByRole('button', { name: 'ثبت و بررسی پاسخ', exact: true }).click();
            await expect(page.getByRole('region', { name: 'بازخورد پاسخ‌ها' })).toBeVisible({ timeout: 15000 });
            await expect(page.locator('.study-main .feedback').first()).toContainText('100 از ۱۰۰');
        }
        console.log('PASS multi-choice and order question kinds grade cleanly end-to-end');

        // Verify zero archive links and Core Paths exposes only csharp-core & rest-api-core
        await expect(page.locator('#game-navigation a[href*="section=reference"]')).toHaveCount(0);
        await page.goto(base + '/study?section=paths');
        await expect(page.locator('#study-path-filter')).toBeVisible({ timeout: 30000 });
        const actualPaths = await page.locator('#study-path-filter option').evaluateAll(els => els.map(e => e.value));
        assert.deepEqual(actualPaths, ['csharp-core', 'rest-api-core']);
        await page.locator('#study-path-filter').selectOption('csharp-core');
        await expect(page.locator('li[data-study-unit="CSJ01"]')).toBeVisible();
        await page.locator('#study-path-filter').selectOption('rest-api-core');
        await expect(page.locator('li[data-study-unit="RAJ01"]')).toBeVisible();
        console.log('PASS Core paths expose only csharp-core and rest-api-core without archive navigation');

        const longerAnswer = 'پاسخ تشریحی '.repeat(20);
        await page.evaluate(async answer => {
            const progress = JSON.parse(await ilearnOffline.read('progress'));
            const topic = progress.Study.Topics.CSJ00;
            topic.Draft = [answer];
            topic.InterviewAttempts[0].MainAnswer = answer;
            await ilearnOffline.write('progress', JSON.stringify(progress));
        }, longerAnswer);
        await page.goto(base + '/profile');
        const exportFile = page.waitForEvent('download');
        await page.getByRole('button', { name: 'ذخیره فایل پشتیبان' }).click();
        const exported = JSON.parse(await readFile(await (await exportFile).path(), 'utf8'));
        assert.equal(exported.Progress.Study.Topics.CSJ00.Draft[0], longerAnswer);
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
        assert.deepEqual(await page.evaluate(async () => JSON.parse(await ilearnOffline.read('progress'))), exported.Progress);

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
        const restored = await page.evaluate(async () => JSON.parse(await ilearnOffline.read('progress')));
        assert.equal(restored.Revision, exported.Progress.Revision + 1);
        assert.deepEqual(restored.Study, exported.Progress.Study);
        console.log('PASS backup validates current study state, preserves long answers, and restores over corrupt local progress');
        assert.deepEqual(errors, []);
    } finally {
        await browser.close();
    }
})().catch(error => { console.error(error); process.exitCode = 1; })
    .finally(() => server.close());
