const assert = require('node:assert/strict');
const { randomBytes } = require('node:crypto');
const { execFileSync, spawn } = require('node:child_process');
const { once } = require('node:events');
const path = require('node:path');
const { chromium, expect } = require(process.env.PLAYWRIGHT_MODULE || 'E:/Products/RightPixel/src/rightpixel-web/node_modules/@playwright/test');
const mail = require('./test-smtp.cjs')();
mail.server.on('connection', socket => socket.on('error', error => {
    if (error.code !== 'ECONNRESET') console.error(error);
}));

const port = process.env.ILEARN_QA_PG_PORT;
const database = process.env.ILEARN_QA_DATABASE;
const user = process.env.ILEARN_QA_PG_USER || 'ilearn';
assert.match(port ?? '', /^\d+$/);
assert.match(database ?? '', /^curriculum_qa_[a-z0-9_]+$/);
const pgBin = process.env.ILEARN_PG_BIN || 'C:/Program Files/PostgreSQL/18/bin';
const sql = statement => execFileSync(path.join(pgBin, 'psql.exe'),
    ['-h', '127.0.0.1', '-p', port, '-U', user, '-d', database, '-v', 'ON_ERROR_STOP=1', '-Atq'],
    { input: statement + ';\n', encoding: 'utf8', env: { ...process.env, PGCLIENTENCODING: 'UTF8' }, windowsHide: true }).trim();
const publish = path.resolve(process.env.ILEARN_QA_WEB_ROOT || 'artifacts/curriculum-web-app');

(async () => {
    mail.server.listen(0, '127.0.0.1');
    await once(mail.server, 'listening');
    const app = spawn('dotnet', ['ILearn.dll', '--urls', 'http://127.0.0.1:0', '--contentRoot', publish], {
        cwd: publish, windowsHide: true,
        env: { ...process.env, ASPNETCORE_ENVIRONMENT: 'Production', Security__AllowLocalHttp: 'true',
            Auth__CodeKey: randomBytes(32).toString('base64'),
            ConnectionStrings__ILearn: process.env.ILEARN_QA_POSTGRES || `Host=127.0.0.1;Port=${port};Database=${database};Username=${user};GssEncryptionMode=Disable`,
            EmailSettings__Host: '127.0.0.1', EmailSettings__Port: String(mail.server.address().port),
            EmailSettings__EnableSsl: 'false', EmailSettings__FromEmail: 'qa@example.test' }
    });
    let output = '', browser;
    app.stdout.on('data', data => output += data);
    app.stderr.on('data', data => output += data);
    app.on('error', error => output += error.message);
    const address = () => output.match(/Now listening on: (http:\/\/127\.0\.0\.1:\d+)/)?.[1];
    try {
        await expect.poll(address, { timeout: 20000 }).toBeTruthy();
        const base = address();
        browser = await chromium.launch({ channel: 'chrome', headless: true });
        const page = await browser.newPage();
        const errors = [];
        page.on('pageerror', error => errors.push(error.message));
        const click = name => page.getByRole('button', { name, exact: true }).click();
        const email = `curriculum-${Date.now()}@example.test`;
        await page.goto(base + '/register');
        await page.getByLabel('نام بازیکن', { exact: true }).fill('آزمون دیتابیس آموزشگاه');
        await page.getByLabel('ایمیل', { exact: true }).fill(email);
        await click('ارسال کد تأیید');
        await expect(page).toHaveURL(/\/verify$/);
        await expect.poll(() => mail.messages.at(-1)?.code).toBeTruthy();
        await page.locator('#code').fill(mail.messages.at(-1).code);
        await click('تأیید ایمیل و ادامه');
        await expect(page).toHaveURL(/\/set-password$/);
        await page.getByLabel('رمز تازه', { exact: true }).fill('Curriculum-local-QA-2026!');
        await page.getByLabel('تکرار رمز تازه', { exact: true }).fill('Curriculum-local-QA-2026!');
        await click('ذخیره رمز');
        await expect(page).toHaveURL(/\/study$/);
        await click('ذخیرهٔ برنامه');
        await expect.poll(() => sql(`SELECT p.data->'Study'->'Settings'->>'DailyMinutes' FROM progress p JOIN profiles a ON a.id = p.profile_id WHERE a.email = '${email}'`)).toBe('15');

        await page.goto(base + '/study?section=paths&unit=R001');
        await click('شروع درس');
        const practice = page.locator('details.study-question').filter({ hasText: 'تمرین کوتاه' });
        await practice.locator('summary').first().click();
        await expect(practice.getByText('پاسخ و معیار بررسی', { exact: true })).toHaveCount(0);
        await practice.locator('textarea').fill('پوشه MusicLab ساخته شد.');
        await practice.getByRole('button', { name: 'ذخیره و دیدن پاسخ مرجع' }).click();
        await expect(practice.getByText('پاسخ و معیار بررسی', { exact: true })).toBeVisible();
        await expect.poll(() => sql(`SELECT p.data->'Study'->'Topics'->'R001'->'GuidedResponses'->'section-practice/0'->>'Checked'
            FROM progress p JOIN profiles a ON a.id = p.profile_id WHERE a.email = '${email}'`)).toBe('true');
        await click('ذخیره و ادامه در زمان دیگر');
        await page.goto(base + '/interview?question=C053-02');
        await expect(page.getByRole('link', { name: 'مرور درس و مثال مرتبط' }))
            .toHaveAttribute('href', '/study?section=lesson&unit=R049&session=2');

        const old = '/lobby?lesson=R001&view=intro&session=1';
        await page.goto(base + old);
        await expect(page).toHaveURL(/\/study\?section=lesson&unit=R001&session=0$/);
        const sessionTitle = page.locator('[aria-labelledby="chapter-preview-title"] h3').first();
        const original = sql("SELECT title FROM curriculum_sessions WHERE chapter_id = 'R001' AND resume_index = 0");
        await expect(sessionTitle).toHaveText(original);
        await expect(page.getByText(/ابزار ساخت و اجرای پروژه هم از مجموعه‌ای/)).toBeVisible();
        const changed = 'بازخوانی جلسه از PostgreSQL';
        const templateTitle = sql("SELECT title FROM curriculum_code_templates WHERE id = 'implement'");
        const changedTemplate = 'قالب کُد روم از PostgreSQL';
        const template = page.locator('#code-template option[value="implement"]');
        await page.goto(base + '/code-room');
        await expect(template).toHaveText(templateTitle);
        await page.goto(base + old);
        assert.ok(original && original !== changed);
        sql(`BEGIN;
            UPDATE curriculum_sessions SET title = '${changed}' WHERE chapter_id = 'R001' AND resume_index = 0;
            UPDATE curriculum_code_templates SET title = '${changedTemplate}' WHERE id = 'implement';
            COMMIT`);
        try {
            await expect.poll(async () => {
                await page.reload();
                await sessionTitle.waitFor({ timeout: 10000 });
                return (await sessionTitle.textContent())?.trim();
            }, { timeout: 45000, intervals: [2000] }).toBe(changed);
            await page.goto(base + '/code-room');
            await expect(template).toHaveText(changedTemplate);
        } finally {
            sql(`BEGIN;
                UPDATE curriculum_sessions SET title = '${original.replaceAll("'", "''")}' WHERE chapter_id = 'R001' AND resume_index = 0;
                UPDATE curriculum_code_templates SET title = '${templateTitle.replaceAll("'", "''")}' WHERE id = 'implement';
                COMMIT`);
        }
        assert.deepEqual(errors, []);
        console.log('PASS PostgreSQL-backed session and Code Room template, saved plan, and live refresh after a database edit');
    } catch (error) {
        console.error(output);
        throw error;
    } finally {
        await browser?.close();
        if (app.exitCode === null && app.kill()) await once(app, 'exit');
        mail.server.close();
    }
})().catch(error => { console.error(error); process.exitCode = 1; });
