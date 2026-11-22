const { legacyFile, prepareQaCurriculum } = require('./curriculum-fixture.cjs');
const assert = require('node:assert/strict');
const { execFileSync, spawn } = require('node:child_process');
const { randomBytes } = require('node:crypto');
const { once } = require('node:events');
const fs = require('node:fs');
const { createServer } = require('node:net');
const { createServer: createHttpServer } = require('node:http');
const path = require('node:path');
const { chromium, expect } = require(process.env.PLAYWRIGHT_MODULE || 'E:/Products/RightPixel/src/rightpixel-web/node_modules/@playwright/test');
const mail = require('./test-smtp.cjs')();
const postgres = process.argv[3] === 'postgresql';
const subject = postgres ? 'postgresql' : 'sql-fundamentals';
const lessons = require(legacyFile(subject + '.json'));
const lesson = lessons.at(-1);
const reviews = [];
const model = postgres ? createHttpServer(async (request, response) => {
    try {
        assert.equal(request.url, '/api/v1/chat/completions');
        const chunks = [];
        for await (const chunk of request) chunks.push(chunk);
        const payload = JSON.parse(Buffer.concat(chunks).toString('utf8'));
        const review = JSON.parse(payload.messages[1].content);
        reviews.push(review);
        const evidence = review.studentAnswer.includes('SQLSTATE 42501');
        const content = JSON.stringify(evidence
            ? { score: 100, summary: 'پاسخ درست است.', issues: [], nextHint: 'مرحله بعد' }
            : { score: 60, summary: 'شواهد اجرای دو نشست را اضافه کن.', issues: [], nextHint: 'نتیجه را ثبت کن.' });
        response.writeHead(200, { 'content-type': 'application/json; charset=utf-8' });
        response.end(JSON.stringify({ choices: [{ message: { content } }] }));
    } catch {
        response.writeHead(400).end();
    }
}) : null;

const publish = path.resolve(process.argv[2] || 'artifacts/sql-web');
const pgBin = process.env.ILEARN_PG_BIN || 'C:/Program Files/PostgreSQL/18/bin';
const password = randomBytes(24).toString('hex');
const work = fs.mkdtempSync(path.resolve('artifacts', 'sql-web-qa-'));
const data = path.join(work, 'data');
const run = (command, args, env = process.env) => execFileSync(path.join(pgBin, command + '.exe'), args, {
    encoding: 'utf8', env, timeout: 30000, windowsHide: true,
    stdio: command === 'pg_ctl' ? 'ignore' : 'pipe'
})?.trim();
let app;
let browser;

(async () => {
    const pwfile = path.join(work, 'password');
    fs.writeFileSync(pwfile, password + '\n', { flag: 'wx' });
    try {
        run('initdb', ['-D', data, '-U', 'postgres', '--auth=scram-sha-256', '--encoding=UTF8', '--locale=C', '--pwfile=' + pwfile]);
    } finally {
        fs.unlinkSync(pwfile);
    }
    const portProbe = createServer();
    portProbe.listen(0, '127.0.0.1');
    await once(portProbe, 'listening');
    const port = portProbe.address().port;
    await new Promise(resolve => portProbe.close(resolve));
    run('pg_ctl', ['-D', data, '-l', path.join(work, 'postgres.log'), '-o', '-h 127.0.0.1 -p ' + port, '-w', 'start']);

    const connectionString = `Host=127.0.0.1;Port=${port};Database=postgres;Username=postgres;Password=${password};GssEncryptionMode=Disable`;
    prepareQaCurriculum(connectionString);
    mail.server.on('connection', socket => socket.on('error', () => {}));
    mail.server.listen(0, '127.0.0.1');
    await once(mail.server, 'listening');
    if (model) {
        model.listen(0, '127.0.0.1');
        await once(model, 'listening');
    }
    app = spawn(path.resolve('.tools/dotnet/dotnet.exe'), ['ILearn.dll', '--urls', 'http://127.0.0.1:0', '--contentRoot', publish], {
        cwd: publish, windowsHide: true,
        env: {
            ...process.env, ASPNETCORE_ENVIRONMENT: 'Production', DOTNET_ENVIRONMENT: 'Production',
            Security__AllowLocalHttp: 'true', Auth__CodeKey: randomBytes(32).toString('base64'),
            ConnectionStrings__ILearn: connectionString,
            EmailSettings__Host: '127.0.0.1', EmailSettings__Port: String(mail.server.address().port),
            EmailSettings__EnableSsl: 'false', EmailSettings__UserName: '', EmailSettings__Password: '', EmailSettings__FromEmail: 'qa@example.test',
            ...(model && {
                OpenRouter__ApiKey: 'local-model-fixture',
                OpenRouter__Url: 'http://127.0.0.1:' + model.address().port + '/api/v1/chat/completions'
            })
        }
    });
    let output = '';
    app.stdout.on('data', chunk => output += chunk);
    app.stderr.on('data', chunk => output += chunk);
    const address = () => {
        if (app.exitCode !== null) throw new Error(output.replaceAll(password, '[test password]'));
        return output.match(/Now listening on: (http:\/\/127\.0\.0\.1:\d+)/)?.[1];
    };
    await expect.poll(address, { timeout: 15000 }).toBeTruthy();

    browser = await chromium.launch({ channel: 'chrome', headless: true });
    const page = await browser.newPage({ viewport: { width: 1366, height: 900 } });
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    const button = name => page.getByRole('button', { name, exact: true });
    const solve = require('./offline-solve.cjs')(page, expect);
    await page.goto(address() + '/register');
    await page.getByLabel('نام بازیکن', { exact: true }).fill('آزمون فصل SQL');
    await page.getByLabel('ایمیل', { exact: true }).fill('sql-qa@example.test');
    await button('ارسال کد تأیید').click();
    await expect(page).toHaveURL(/\/verify$/);
    await expect.poll(() => mail.messages.at(-1)?.code).toBeTruthy();
    await page.locator('#code').fill(mail.messages.at(-1).code);
    await button('تأیید ایمیل و ادامه').click();
    await expect(page).toHaveURL(/\/set-password$/);
    const temporaryPassword = 'SqlQa-' + randomBytes(20).toString('hex') + '!';
    await page.getByLabel('رمز تازه', { exact: true }).fill(temporaryPassword);
    await page.getByLabel('تکرار رمز تازه', { exact: true }).fill(temporaryPassword);
    await button('ذخیره رمز').click();
    await expect(page).toHaveURL(/\/study$/);
    await page.goto(base + '/lobby');

    await page.getByRole('button', { name: postgres ? /^PostgreSQL/ : /مبانی SQL/ }).click();
    await page.locator('#phase-filter').selectOption('0');
    await expect(page.locator('.chapters>li')).toHaveCount(lessons.length);
    await page.locator('#chapter-search').fill(lesson.Id);
    await page.getByRole('button', { name: new RegExp('^' + lesson.Id) }).click();
    await expect(page.locator('#teaching-session-title')).toHaveText(lesson.Sessions[0].Title);
    await require('./teaching-navigation.cjs')(page, expect);
    await solve(lesson.Activities[0]);
    await page.getByRole('navigation', { name: 'چالش‌های جلسه' })
        .getByRole('button', { name: `3. ${lesson.Activities[2].Title}`, exact: true }).click();
    await expect(page.locator('#activity-title')).toHaveText(lesson.Activities[2].Title);
    await button('پاسخ کامل').click();
    await expect(page.locator('#reference-code')).toHaveText(lesson.Activities.at(-1).SolutionCode);
    if (postgres) await expect(page.locator('[data-reference-file="verification.txt"] pre')).toContainText('42501');
    await button('بستن پاسخ کامل').click();
    const reference = lesson.Activities[2].SolutionCode;
    const draft = postgres ? reference + '\n-- A: 7; B: NULL; one loan, one event; SQLSTATE 42501.' : reference;
    if (postgres) {
        await page.locator('#draft').fill(reference);
        await button('بررسی پاسخ با هوش مصنوعی').click();
        await expect(page.getByText('شواهد اجرای دو نشست را اضافه کن.', { exact: false })).toBeVisible();
        assert.equal(reviews.length, 1);
        await page.locator('#draft').fill(draft);
        await button('بررسی پاسخ با هوش مصنوعی').click();
        await expect(page.getByText('پاسخ درست است.', { exact: false })).toBeVisible();
        assert.equal(reviews.length, 2);
        assert.equal(reviews[0].technology, 'PostgreSQL 18');
        assert.equal(reviews[0].lessonId, lesson.Id);
        assert.ok(reviews[0].referenceFiles['verification.txt'].includes('42501'));
    } else {
        await solve(lesson.Activities[2]);
    }
    await page.reload();
    await expect(page.locator('#draft')).toHaveValue(draft);

    const saved = run('psql', ['-h', '127.0.0.1', '-p', String(port), '-U', 'postgres', '-d', 'postgres', '-Atc',
        `SELECT data #>> '{Entries,${subject}/${lesson.Id}/workshop,Complete}' FROM progress`],
    { ...process.env, PGPASSWORD: password });
    assert.equal(saved, 'true');
    assert.deepEqual(errors, []);
    console.log(`PASS published web host, ${subject} chapter, final workshop and persisted PostgreSQL progress`);
})().catch(error => {
    console.error(String(error).replaceAll(password, '[test password]'));
    process.exitCode = 1;
}).finally(async () => {
    if (browser) await browser.close();
    if (app && app.exitCode === null && app.signalCode === null) {
        const exited = once(app, 'exit');
        app.kill();
        await exited;
    }
    mail.server.close();
    if (model?.listening) model.close();
    if (fs.existsSync(path.join(data, 'postmaster.pid'))) run('pg_ctl', ['-D', data, '-w', '-m', 'fast', 'stop']);
});
