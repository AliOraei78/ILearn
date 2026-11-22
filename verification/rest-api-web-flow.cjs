// Test the published Blazor Server app with disposable PostgreSQL and local SMTP.
const { legacyFile, prepareQaCurriculum } = require('./curriculum-fixture.cjs');
const assert = require('node:assert/strict');
const { execFileSync, spawn } = require('node:child_process');
const { randomBytes } = require('node:crypto');
const { once } = require('node:events');
const path = require('node:path');
const { chromium, expect } = require(process.env.PLAYWRIGHT_MODULE || 'E:/Products/RightPixel/src/rightpixel-web/node_modules/@playwright/test');
const openChallenges = require('./teaching-navigation.cjs');
const lessons = require(legacyFile('rest-api.json'));
const mail = require('./test-smtp.cjs')();

const publish = path.resolve(process.argv[2] || 'artifacts/rest-api-web');
const postgresImage = process.env.ILEARN_TEST_POSTGRES_IMAGE || 'postgres:18-alpine';
const container = 'ilearn-rest-qa-' + process.pid + '-' + randomBytes(4).toString('hex');
const password = randomBytes(24).toString('hex');
const docker = (args, env = process.env) => execFileSync('docker', args, {
    encoding: 'utf8', env, windowsHide: true, timeout: 20000
}).trim();
let started = false;
let app;
let browser;

(async () => {
    docker(['run', '--pull=never', '--rm', '-d', '--name', container, '-p', '127.0.0.1::5432',
        '-e', 'POSTGRES_DB=ilearn_rest_qa', '-e', 'POSTGRES_PASSWORD', postgresImage],
        { ...process.env, POSTGRES_PASSWORD: password });
    started = true;
    const hostPort = docker(['port', container, '5432/tcp']).match(/127\.0\.0\.1:(\d+)/)?.[1];
    assert.ok(hostPort);
    const ready = ['exec', container, 'pg_isready', '-h', '127.0.0.1', '-U', 'postgres', '-d', 'ilearn_rest_qa'];
    await expect.poll(() => {
        try { return docker(ready).includes('accepting connections'); }
        catch { return false; }
    }, { timeout: 15000 }).toBe(true);

    const connectionString = `Host=127.0.0.1;Port=${hostPort};Database=ilearn_rest_qa;Username=postgres;Password=${password};GssEncryptionMode=Disable`;
    prepareQaCurriculum(connectionString);
    mail.server.on('connection', socket => socket.on('error', () => {}));
    mail.server.listen(0, '127.0.0.1');
    await once(mail.server, 'listening');
    const runtime = path.resolve('.tools/dotnet/dotnet.exe');
    app = spawn(runtime, ['ILearn.dll', '--urls', 'http://127.0.0.1:0', '--contentRoot', publish], {
        cwd: publish, windowsHide: true,
        env: {
            ...process.env, ASPNETCORE_ENVIRONMENT: 'Production', DOTNET_ENVIRONMENT: 'Production',
            Security__AllowLocalHttp: 'true', Auth__CodeKey: randomBytes(32).toString('base64'),
            ConnectionStrings__ILearn: connectionString,
            EmailSettings__Host: '127.0.0.1', EmailSettings__Port: String(mail.server.address().port),
            EmailSettings__EnableSsl: 'false', EmailSettings__UserName: '', EmailSettings__Password: '', EmailSettings__FromEmail: 'qa@example.test'
        }
    });
    let output = '';
    app.stdout.on('data', chunk => output += chunk);
    app.stderr.on('data', chunk => output += chunk);
    app.on('error', error => output += error.message);
    const address = () => output.match(/Now listening on: (http:\/\/127\.0\.0\.1:\d+)/)?.[1];
    await expect.poll(address, { timeout: 15000 }).toBeTruthy();
    const base = address();

    browser = await chromium.launch({ channel: 'chrome', headless: true });
    const page = await browser.newPage({ viewport: { width: 1366, height: 900 } });
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    const button = name => page.getByRole('button', { name, exact: true });
    const solve = require('./offline-solve.cjs')(page, expect);
    await page.goto(base + '/register');
    await page.getByLabel('نام بازیکن', { exact: true }).fill('آزمون مسیر REST API');
    await page.getByLabel('ایمیل', { exact: true }).fill('rest-api-qa@example.test');
    await button('ارسال کد تأیید').click();
    await expect(page).toHaveURL(/\/verify$/);
    await expect.poll(() => mail.messages.at(-1)?.code).toBeTruthy();
    await page.locator('#code').fill(mail.messages.at(-1).code);
    await button('تأیید ایمیل و ادامه').click();
    await expect(page).toHaveURL(/\/set-password$/);
    const temporaryPassword = 'RestQa-' + randomBytes(20).toString('hex') + '!';
    await page.getByLabel('رمز تازه', { exact: true }).fill(temporaryPassword);
    await page.getByLabel('تکرار رمز تازه', { exact: true }).fill(temporaryPassword);
    await button('ذخیره رمز').click();
    await expect(page).toHaveURL(/\/study$/);
    await page.goto(base + '/lobby');

    await page.getByRole('button', { name: /REST API \(ASP\.NET Core Web API\)/ }).click();
    await page.locator('#phase-filter').selectOption('0');
    await expect(page.locator('.chapters>li')).toHaveCount(42);
    await page.locator('#chapter-search').fill('API040');
    await page.getByRole('button', { name: /^API040 / }).click();
    await openChallenges(page, expect);
    const capstone = lessons.find(lesson => lesson.Id === 'API040');
    await solve(capstone.Activities[0]);
    await page.reload();
    await expect(page.locator('.work > div.feedback[role=status]')).toContainText('درست بود.');
    const activity = capstone.Activities.at(-1);
    await page.getByRole('navigation', { name: 'چالش‌های جلسه' })
        .getByRole('button', { name: `${capstone.Activities.length}. ${activity.Title}`, exact: true }).click();
    await expect(page.locator('#activity-title')).toHaveText(activity.Title);
    await button('پاسخ کامل').click();
    await expect(page.locator('[data-reference-file="Books.cs"] pre')).toContainText('DbUpdateConcurrencyException');
    await expect(page.locator('[data-reference-file="Loans.cs"] pre')).toContainText('RequireAuthorization');
    await page.goto(base + '/code-room?subject=rest-api&chapter=API040');
    await expect(page.locator('#code-problem-title')).toContainText(activity.Title);
    await page.goto(base + '/lobby?view=chapters');
    await page.locator('#phase-filter').selectOption('0');
    await expect(page.locator('.chapters:not(.archive-chapters)>li')).toHaveCount(123);
    await expect(page.locator('.archive-chapters>li')).toHaveCount(10);

    const progress = docker(['exec', container, 'psql', '-U', 'postgres', '-d', 'ilearn_rest_qa', '-Atc',
        "SELECT data #>> '{Entries,rest-api/API040/constraints,Complete}' FROM progress"]);
    assert.equal(progress, 'true');
    assert.deepEqual(errors, []);
    console.log('PASS published Blazor Server, 42 REST API units, PostgreSQL progress and capstone references');
})().catch(error => { console.error(error); process.exitCode = 1; }).finally(async () => {
    try {
        if (browser) await browser.close();
        if (app && app.exitCode === null && app.signalCode === null) {
            const stopped = once(app, 'exit');
            app.kill();
            await stopped;
        }
        if (mail.server.listening) mail.server.close();
    } finally {
        if (started) docker(['stop', container]);
    }
});
