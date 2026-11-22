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
    page.on('pageerror', error => console.error(error));
    page.on('console', message => { if (['error', 'warning'].includes(message.type())) console.error(message.text()); });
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
        assert.match(buildWorkshop.Hint, /فایل رو آماده می‌کنه/);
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
        const guided = page.locator('details.study-question').filter({ hasText: 'ترتیب مراحل' }).first();
        await guided.locator('summary').first().click();
        await guided.locator('textarea').fill('اول پروژه را ذخیره و سپس دستور ساخت و اجرا را اجرا می‌کنم.');
        await guided.getByRole('button', { name: 'ذخیره و دیدن پاسخ مرجع' }).click();
        await expect.poll(async () => (await saved()).GuidedResponses['guided-constraints']?.Checked).toBe(true);
        await guided.locator('textarea').fill('رفتن به پوشه و ذخیرهٔ برنامه پیش از ساخت لازم است.');
        await page.getByRole('button', { name: 'ذخیره و ادامه در زمان دیگر', exact: true }).click();
        await expect(page).toHaveURL(/\/study$/);
        await page.goto(chapter);
        await startLesson();
        await guided.locator('summary').first().click();
        await expect(guided.locator('textarea')).toHaveValue('رفتن به پوشه و ذخیرهٔ برنامه پیش از ساخت لازم است.');
        assert.equal((await saved()).Mastered, false);
        console.log('PASS study session draft resumes from IndexedDB and guided feedback does not grant independent mastery');

        await page.getByRole('button', { name: 'پایان آموزش', exact: true }).click();
        await expect(page).toHaveURL(/\/study$/);
        const bank = content.StudyAssessments.R001;
        async function answerStage(label, questions, wrong = false) {
            await page.goto(chapter);
            await page.getByRole('button', { name: 'ادامهٔ ' + label, exact: true }).click();
            for (const [index, question] of questions.entries()) {
                const field = page.locator('fieldset.study-question').nth(index);
                if (question.Options) {
                    const answer = wrong ? (Number(question.Answer) + 1) % question.Options.length : question.Answer;
                    await field.locator(`input[value="${answer}"]`).check();
                }
                else await field.locator('input').fill(wrong ? '999999' : question.Answer);
            }
            await page.getByRole('button', { name: 'ثبت پاسخ', exact: true }).click();
            await expect(page).toHaveURL(/\/study$/);
            const review = page.getByRole('region', { name: 'بازخورد پاسخ‌ها' });
            await expect(review.locator('details')).toHaveCount(questions.length);
            await expect(review.locator('details[open]')).toHaveCount(wrong ? questions.length : 0);
        }
        await answerStage('تمرین', bank[0]);
        await answerStage('آزمون مستقل', bank[2], true);
        assert.equal((await saved()).Mastered, false);
        await answerStage('تمرین اصلاحی', bank[1]);
        await answerStage('آزمون مستقل', bank[3]);
        assert.equal((await saved()).Mastered, true);
        console.log('PASS practice, independent failure, focused recovery, and mastery on a fresh assessment');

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
    } finally {
        await browser.close();
    }
})().catch(error => { console.error(error); process.exitCode = 1; })
    .finally(() => server.close());
