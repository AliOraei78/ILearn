const assert = require('node:assert/strict');
const { once } = require('node:events');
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
            return [pack.version.length, pack.bytes instanceof Uint8Array, await ilearnOffline.read('qa-progress'),
                (await ilearnOffline.readChat(null, 1))[0].answer];
        }), [64, true, 'saved', 'saved answer']);

        await page.locator('#profile-name').fill('آزمون ذخیرهٔ آموزشی');
        await page.getByRole('button', { name: 'ساخت پروفایل و شروع' }).click();
        await expect(page).toHaveURL(/\/study$/);
        await page.getByRole('button', { name: 'ذخیرهٔ برنامه', exact: true }).click();
        await expect(page.getByRole('heading', { name: /^امروز/ })).toBeVisible();
        const exports = /\/curriculum\.(pack|version)(?:\?|$)/;
        allowExpected404 = true;
        await page.route(exports, route => route.fulfill({ status: 404 }));
        const first = content.Lessons.find(chapter => chapter.Id === 'R001').Sessions[0];
        await page.goto(base + '/lobby?lesson=R001&view=intro');
        await expect(page.getByText(first.Title, { exact: true }).first()).toBeVisible({ timeout: 30000 });
        await expect(page).toHaveURL(/\/study\?section=lesson&unit=R001&session=0$/);
        await page.goto(base + '/code-room');
        await expect(page.locator('#code-template option[value="implement"]'))
            .toHaveText(content.CodeTemplates.find(template => template.Id === 'implement').Title);
        await page.goto(base + '/study?section=lesson&unit=R001&session=0');
        await page.unroute(exports);
        allowExpected404 = false;
        console.log('PASS IndexedDB v2 upgrade, content bootstrap, and session reload with unavailable export');

        const installedVersion = await page.evaluate(async () => (await ilearnOffline.readCurriculum()).version);
        await page.route(exports, route => route.fulfill({ body: route.request().url().includes('.version') ? 'a'.repeat(64) : 'invalid pack' }));
        await page.reload();
        await expect(page.getByText(first.Title, { exact: true }).first()).toBeVisible({ timeout: 30000 });
        assert.equal(await page.evaluate(async () => (await ilearnOffline.readCurriculum()).version), installedVersion);
        await page.unroute(exports);
        console.log('PASS invalid export leaves the installed curriculum intact');

        await page.goto(base + '/code-room?exercise=' + encodeURIComponent('code-room/csharp/R008/complete-even-condition'));
        await page.getByText('مثال حل‌شده پیش از تمرین', { exact: true }).click();
        await expect(page.locator('code').getByText('6:6', { exact: true })).toBeVisible();
        await page.goto(base + '/interview?question=C053-02');
        const preparation = page.getByRole('link', { name: 'مرور درس و مثال مرتبط' });
        await expect(preparation).toHaveAttribute('href', '/study?section=lesson&unit=R049&session=2');
        await preparation.click();
        await expect(page.locator('.lesson-reading h3')).toContainText('capture');
        console.log('PASS code room worked example and interview preparation open before answering');

        const seats = content.Lessons.find(chapter => chapter.Id === 'R012');
        const reservation = seats.Activities.find(activity => activity.Id === 'workshop');
        const seatPart = seats.Sessions.find(part => part.ActivityIds.includes(reservation.Id));
        await page.goto(base + `/study?section=lesson&unit=R012&session=${seatPart.ResumeIndex}`);
        const seatPractice = page.locator('details.study-question').filter({ hasText: reservation.Title });
        await seatPractice.locator('summary').first().click();
        await expect(seatPractice.getByText(/False,5,5/).first()).toBeVisible();
        await expect(seatPractice.getByText('پاسخ و معیار بررسی', { exact: true })).toHaveCount(0);
        await seatPractice.locator('textarea').fill(reservation.SolutionCode);
        await seatPractice.getByRole('button', { name: 'مقایسه با پاسخ مرجع' }).click();
        await expect(seatPractice.getByText('پاسخ و معیار بررسی', { exact: true })).toBeVisible();
        await page.goto(base + '/code-room?exercise=' + encodeURIComponent('code-room/csharp/R012/workshop'));
        await expect(page.locator('.code-room-question')).toContainText('False,5,5');
        console.log('PASS public contract examples appear before reference in both workshop views');

        const firstChapter = content.Lessons.find(chapter => chapter.Id === 'R001');
        const buildWorkshop = firstChapter.Activities.find(activity => activity.Id === 'workshop-02');
        assert.match(buildWorkshop.Hint, /فایل را آماده می‌کند/);
        await page.goto(base + '/study?section=lesson&unit=R001&session=3');
        const workshop = page.locator('details.study-question').filter({ hasText: buildWorkshop.Title });
        await workshop.locator('summary').first().click();
        await workshop.getByText('راهنما', { exact: true }).click();
        await expect(workshop.getByText(buildWorkshop.Hint, { exact: true })).toBeVisible();
        console.log('PASS workshop guidance comes from the revised curriculum export');

        const activity = firstChapter.Activities.find(item => item.Kind === 'choice' && firstChapter.Sessions[3].ActivityIds.includes(item.Id));
        assert.ok(activity);
        const options = page.locator(`input[name="guided-${activity.Id}"]`);
        const free = page.locator('details.study-question').filter({ has: options });
        await free.locator('summary').first().click();
        const check = free.getByRole('button', { name: 'بررسی انتخاب' });
        await expect(check).toBeDisabled();
        const beforePractice = await page.evaluate(() => ilearnOffline.read('progress'));
        const reference = free.getByText('پاسخ و معیار بررسی', { exact: true });
        await expect(reference).toHaveCount(0);
        const wrong = activity.Options.findIndex((_, index) => !activity.Answers.includes(String(index)));
        await options.nth(wrong).check();
        await check.click();
        await expect(free.getByRole('status')).toContainText(activity.OptionHints[wrong]);
        await expect(free.locator('details').filter({
            has: page.getByText('پاسخ و معیار بررسی', { exact: true })
        })).not.toHaveAttribute('open');
        for (const answer of activity.Answers) await options.nth(Number(answer)).check();
        await check.click();
        await expect(free.getByRole('status')).toHaveText('درست بود.');
        assert.equal(await page.evaluate(() => ilearnOffline.read('progress')), beforePractice);
        console.log('PASS free choice practice gives feedback without changing progress');

        const chapter = base + '/study?section=paths&unit=R001';
        const startLesson = () => page.getByRole('button', { name: /^(شروع درس|ادامهٔ آموزش)$/ }).click();
        const saved = () => page.evaluate(async () => JSON.parse(await ilearnOffline.read('progress')).Study.Topics.R001);
        const transfer = firstChapter.Activities.find(item => item.Id === 'observe');
        assert.ok(transfer.ContentVersion > 0 && transfer.Code === '');
        for (let part = 0; part < 3; part++) {
            if (part === 2) {
                await page.evaluate(async (priorVersion) => {
                    const progress = JSON.parse(await ilearnOffline.read('progress'));
                    progress.Study.Topics.R001.GuidedResponses.observe = {
                        Draft: '', Choices: ['1'], Checked: true, ContentVersion: priorVersion
                    };
                    await ilearnOffline.write('progress', JSON.stringify(progress));
                }, transfer.ContentVersion - 1);
            }
            await page.goto(chapter);
            await startLesson();
            if (part === 0) {
                const practice = page.locator('details.study-question').filter({ hasText: 'تمرین کوتاه' });
                const draft = 'در مسیر MusicLab هستم.';
                await practice.locator('summary').first().click();
                await expect(practice.getByText('پاسخ و معیار بررسی', { exact: true })).toHaveCount(0);
                await expect(practice.getByRole('button', { name: 'ذخیره و دیدن پاسخ مرجع' })).toBeDisabled();
                await practice.locator('textarea').fill(draft);
                await page.getByRole('button', { name: 'ذخیره و ادامه در زمان دیگر' }).click();
                await expect(page).toHaveURL(/\/study$/);
                await page.goto(chapter);
                await startLesson();
                await practice.locator('summary').first().click();
                await expect(practice.locator('textarea')).toHaveValue(draft);
                await practice.getByRole('button', { name: 'ذخیره و دیدن پاسخ مرجع' }).click();
                await expect(practice.getByText('پاسخ و معیار بررسی', { exact: true })).toBeVisible();
                await expect.poll(async () => (await saved()).GuidedResponses['section-practice/0']?.Checked).toBe(true);
                console.log('PASS section practice captures the attempt before showing the reference and restores its draft');
            }
            if (part === 2) {
                const exercise = page.locator('details.study-question').filter({ hasText: transfer.Title });
                await exercise.locator('summary').first().click();
                await expect(exercise.getByText(transfer.Prompt, { exact: true })).toBeVisible();
                const verify = exercise.getByRole('button', { name: 'بررسی انتخاب' });
                await expect(verify).toBeDisabled();
                await exercise.getByRole('radio').nth(Number(transfer.Answers[0])).check();
                await verify.click();
                await expect(exercise.getByRole('status')).toHaveText('درست بود.');
                await expect.poll(() => page.evaluate(async () =>
                    JSON.parse(await ilearnOffline.read('progress')).Study.Topics.R001.GuidedResponses.observe.ContentVersion
                )).toBe(transfer.ContentVersion);
                console.log('PASS revised exercise ignores an older saved selection and stores its new answer version');
            }
            await page.getByRole('button', { name: 'پایان این بخش', exact: true }).click();
            await expect(page).toHaveURL(/\/study$/);
        }
        await page.goto(chapter);
        await startLesson();
        const orderActivity = firstChapter.Activities.find(a => a.Id === 'guided-constraints');
        const guidedOrder = page.locator('details.study-question[data-activity-kind="order"]').filter({ hasText: orderActivity.Title }).first();
        await guidedOrder.locator('summary').first().click();
        const normText = value => value.replace(/`/g, '').replace(/\s+/g, ' ').trim();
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
        await expect.poll(async () => (await saved()).GuidedResponses['guided-constraints']?.Checked).toBe(true);

        const guidedExplain = page.locator('details.study-question').filter({ hasText: buildWorkshop.Title }).first();
        await guidedExplain.locator('summary').first().click();
        await guidedExplain.locator('textarea').fill('اول با dotnet build پروژه را می‌سازیم و با dotnet run هم می‌سازیم و هم اجرا می‌کنیم.');
        await guidedExplain.getByRole('button', { name: 'ذخیره و دیدن پاسخ مرجع', exact: true }).click();
        await expect.poll(async () => (await saved()).GuidedResponses['workshop-02']?.Checked).toBe(true);
        await guidedExplain.locator('textarea').fill('رفتن به پوشه و ذخیرهٔ برنامه پیش از ساخت لازم است.');
        await page.getByRole('button', { name: 'ذخیره و ادامه در زمان دیگر', exact: true }).click();
        await expect(page).toHaveURL(/\/study$/);
        await page.goto(chapter);
        await startLesson();
        await guidedExplain.locator('summary').first().click();
        await expect(guidedExplain.locator('textarea')).toHaveValue('رفتن به پوشه و ذخیرهٔ برنامه پیش از ساخت لازم است.');
        assert.equal((await saved()).Mastered, false);
        console.log('PASS study session order exercise and textarea draft resume from IndexedDB');

        // Verify remaining guided interactive kinds (match, bug-line, fill-blank, repair)
        const testGuidedKind = async (lessonId, sessionIndex, activityId, solve) => {
            const ch = content.Lessons.find(x => x.Id === lessonId);
            const act = ch.Activities.find(x => x.Id === activityId);
            await page.goto(base + `/study?section=lesson&unit=${lessonId}&session=${sessionIndex}`);
            const box = page.locator(`details.study-question[data-activity-kind="${act.Kind}"]`).filter({ hasText: act.Title }).first();
            await box.locator('summary').first().click();
            await solve(box, act);
        };
        await testGuidedKind('R005', 1, 'guided-groups', async (box, act) => {
            for (const pair of act.Answers) {
                const [r] = pair.split(':');
                await box.locator(`#match-${act.Id}-${r}`).selectOption(pair);
            }
            await box.getByRole('button', { name: 'بررسی پاسخ', exact: true }).click();
            await expect(box.getByRole('status')).toHaveText('درست بود.');
        });
        await testGuidedKind('R019', 1, 'guided-decide', async (box, act) => {
            await box.locator(`input[name="guided-${act.Id}"][value="${act.Answers[0]}"]`).check();
            await box.getByRole('button', { name: 'بررسی پاسخ', exact: true }).click();
            await expect(box.getByRole('status')).toHaveText('درست بود.');
        });
        await testGuidedKind('R002', 2, 'workshop-02', async (box, act) => {
            await box.locator('input').fill(act.Solution);
            await box.getByRole('button', { name: 'بررسی پاسخ', exact: true }).click();
            await expect(box.getByRole('status')).toHaveText('درست بود.');
        });
        await testGuidedKind('R002', 2, 'guided-repair', async (box, act) => {
            await box.getByRole('button', { name: 'شروع از کد مسئله', exact: true }).click();
            await expect(box.locator('textarea')).toHaveValue(act.Code);
            await box.locator('textarea').fill(act.SolutionCode);
            await box.getByRole('button', { name: 'مقایسه با پاسخ مرجع', exact: true }).click();
            await expect(box.getByRole('status')).toContainText('هم‌خوانی دارد');
        });
        console.log('PASS guided match, bug-line, fill-blank, and repair exercises render and grade deterministically');

        await page.goto(chapter);
        await startLesson();
        await page.getByRole('button', { name: 'پایان آموزش', exact: true }).click();
        await expect(page).toHaveURL(/\/study$/);
        const bank = content.StudyAssessments.R001;
        async function answerStage(label, expectedQuestions, wrong = false, targetUrl = chapter, candidateBank = null) {
            await page.goto(targetUrl);
            const continueBtn = page.getByRole('button', { name: 'ادامهٔ ' + label, exact: true });
            await expect(continueBtn).toBeVisible({ timeout: 15000 });
            await continueBtn.click();
            let questions = expectedQuestions;
            if (candidateBank) {
                const firstFieldText = normText(await page.locator('fieldset.study-question').first().innerText());
                const matched = candidateBank.find(v => firstFieldText.includes(normText(v[0].Prompt.split('\n')[0])));
                if (matched) questions = matched;
            }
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
                    await field.locator('input').fill(wrong ? '999999' : question.Answer);
                }
            }
            await page.getByRole('button', { name: 'ثبت پاسخ', exact: true }).click();
            const review = page.getByRole('region', { name: 'بازخورد پاسخ‌ها' });
            await expect(review).toBeVisible({ timeout: 15000 });
            if (!wrong) await expect(page).toHaveURL(/\/study$/);
            await expect(review.locator('details')).toHaveCount(questions.length);
            await expect(review.locator('details[open]')).toHaveCount(wrong ? questions.length : 0);
            return review;
        }

        // First fail R001[0] choice practice once to verify OptionHints diagnostic feedback renders
        const practiceReview = await answerStage('تمرین', bank[0], true, chapter, bank);
        const firstWrongIdx = (Number(bank[0][0].Answer) + 1) % bank[0][0].Options.length;
        await expect(practiceReview).toContainText(normText(bank[0][0].OptionHints[firstWrongIdx]));
        await answerStage('تمرین', bank[1], false, chapter, bank);
        await answerStage('آزمون مستقل', bank[2], true, chapter, bank);
        assert.equal((await saved()).Mastered, false);
        await answerStage('تمرین اصلاحی', bank[0], false, chapter, bank);
        await answerStage('آزمون مستقل', bank[3], false, chapter, bank);
        assert.equal((await saved()).Mastered, true);
        console.log('PASS OptionHints feedback, practice, order+code-blank, bug-line+choice, and mastery');

        // Verify multi-choice, code-fix, bug-line (via R002) and text (via R014)
        await page.evaluate(async () => {
            const progress = JSON.parse(await ilearnOffline.read('progress'));
            progress.Study.Topics.R002 = { Stage: 2 };
            await ilearnOffline.write('progress', JSON.stringify(progress));
        });
        const r002Bank = content.StudyAssessments.R002;
        const r002Url = base + '/study?section=paths&unit=R002';
        await answerStage('آزمون مستقل', r002Bank[2], true, r002Url);
        await answerStage('تمرین اصلاحی', r002Bank[1], false, r002Url);
        await answerStage('آزمون مستقل', r002Bank[3], false, r002Url);
        assert.equal(await page.evaluate(async () => JSON.parse(await ilearnOffline.read('progress')).Study.Topics.R002?.Mastered), true);

        const r014 = content.Lessons.find(x => x.Id === 'R014');
        const r014Prereqs = new Set(r014.Prerequisites);
        for (const p of r014Prereqs) {
            for (const dep of content.Lessons.find(x => x.Id === p).Prerequisites) r014Prereqs.add(dep);
        }
        await page.evaluate(async ids => {
            const progress = JSON.parse(await ilearnOffline.read('progress'));
            for (const id of ids) progress.Study.Topics[id] = { Mastered: true };
            progress.Study.Topics.R014 = { Stage: 2 };
            await ilearnOffline.write('progress', JSON.stringify(progress));
        }, [...r014Prereqs]);
        await answerStage('آزمون مستقل', content.StudyAssessments.R014[2], false, base + '/study?section=paths&unit=R014');
        assert.equal(await page.evaluate(async () => JSON.parse(await ilearnOffline.read('progress')).Study.Topics.R014?.Mastered), true);
        console.log('PASS all 8 assessment kinds (multi-choice, code-fix, code-blank, order, bug-line, text, choice, number) grade live');

        // Verify Code Room all 5 subjects & Interview all 4 subjects
        await page.goto(base + '/code-room');
        for (const subj of ['csharp', 'rest-api', 'sql-fundamentals', 'postgresql', 'redis']) {
            await expect(page.locator(`#code-subject option[value="${subj}"]`)).toHaveCount(1);
        }
        await page.locator('#code-subject').selectOption('postgresql');
        await expect(page.locator('.code-room-source code')).toBeVisible();
        await page.getByText('مثال حل‌شده پیش از تمرین', { exact: true }).click();
        await expect(page.locator('main pre code').first()).toBeVisible();

        await page.goto(base + '/interview');
        for (const subj of ['csharp', 'rest-api', 'sql-fundamentals', 'postgresql']) {
            await expect(page.locator(`#interview-subject option[value="${subj}"]`)).toHaveCount(1);
            await page.locator('#interview-subject').selectOption(subj);
            await expect(page.locator('#interview-progress')).toContainText('سؤال');
            await expect(page.getByRole('link', { name: 'مرور درس و مثال مرتبط' })).toBeVisible();
            const ansSummary = page.locator('details summary').filter({ hasText: 'پاسخ مرجع' }).first();
            await ansSummary.click();
            await expect(ansSummary.locator('..').locator('.summary')).toBeVisible();
            await expect(page.locator('details summary').filter({ hasText: 'منابع این سؤال' })).toBeVisible();
        }
        console.log('PASS Code Room 5 subjects and Interview 4 subjects with rubric and prep links');

        const subject = content.Lessons.find(lesson => lesson.Id === 'R063');
        const prerequisites = new Set(subject.Prerequisites);
        for (const prerequisite of prerequisites) {
            for (const dependency of content.Lessons.find(lesson => lesson.Id === prerequisite).Prerequisites)
                prerequisites.add(dependency);
        }
        await page.evaluate(async ids => {
            const progress = JSON.parse(await ilearnOffline.read('progress'));
            progress.Study.Settings.DailyMinutes = 120;
            for (const id of ids) progress.Study.Topics[id] = { Mastered: true };
            progress.Study.Topics.R063 = { Stage: 2 };
            await ilearnOffline.write('progress', JSON.stringify(progress));
        }, [...prerequisites]);
        await page.goto(base + '/study?section=paths&unit=R063');
        await page.getByRole('button', { name: 'ادامهٔ آزمون مستقل', exact: true }).click();
        const independent = content.StudyAssessments.R063[2];
        assert.ok(independent[0].ContentVersion > 0);
        await expect(page.getByRole('button', { name: 'راهنمای بعدی' })).toHaveCount(0);
        const revisedFields = page.locator('fieldset.study-question');
        await expect(revisedFields.first().locator('pre code')).toContainText('ThenByDescending');
        for (const [index, item] of independent.entries())
            await revisedFields.nth(index).locator('input').fill(item.Answer.replace(/\d/g, digit => '۰۱۲۳۴۵۶۷۸۹'[Number(digit)]).replaceAll(',', '،'));
        await page.getByRole('button', { name: 'ثبت پاسخ', exact: true }).click();
        await expect.poll(() => page.evaluate(async () =>
            JSON.parse(await ilearnOffline.read('progress')).Study.Topics.R063.Attempts[0]?.Score)).toBe(100);
        console.log('PASS revised independent LINQ assessment renders and grades Persian output');
        assert.deepEqual(errors, []);
    } finally {
        await browser.close();
    }
})().catch(error => { console.error(error); process.exitCode = 1; })
    .finally(() => server.close());
