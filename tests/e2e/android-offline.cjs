const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { execFileSync } = require('node:child_process');
const { chromium, expect } = require(process.env.PLAYWRIGHT_MODULE || 'E:/Products/RightPixel/src/rightpixel-web/node_modules/@playwright/test');

const adb = process.env.ILEARN_ADB || 'C:/Users/ASUS/AppData/Local/Android/Sdk/platform-tools/adb.exe';
const serial = 'emulator-5556', app = 'ir.ilearn.offline', base = 'https://appassets.androidplatform.net';
const output = path.resolve(process.env.ILEARN_UI_REPORT_ROOT || 'artifacts/android-qa');
const run = (...args) => execFileSync(adb, ['-s', serial, ...args], { encoding: 'utf8', timeout: 15000, windowsHide: true }).trim();
const back = () => run('shell', 'input', 'keyevent', 'KEYCODE_BACK');

async function nativeControl(pattern) {
    let control;
    await expect.poll(() => {
        run('shell', 'uiautomator', 'dump', '/sdcard/ilearn-qa-ui.xml');
        control = run('shell', 'cat', '/sdcard/ilearn-qa-ui.xml')
            .match(/<node\b[^>]*>/g)?.find(node => pattern.test(node));
        return !!control;
    }, { timeout: 15000 }).toBe(true);
    return control;
}

function tap(control) {
    const [, left, top, right, bottom] = control.match(/bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"/).map(Number);
    run('shell', 'input', 'tap', String(Math.round((left + right) / 2)), String(Math.round((top + bottom) / 2)));
}

async function verifyProfileLayout(page) {
    const session = await page.context().newCDPSession(page);
    try {
        for (const { width, height, fontSize } of [
            { width: 320, height: 568, fontSize: '' },
            { width: 390, height: 740, fontSize: '' },
            { width: 740, height: 390, fontSize: '' },
            { width: 320, height: 568, fontSize: '200%' }
        ]) {
            await session.send('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: true });
            const layout = await page.evaluate(async size => {
                document.documentElement.style.fontSize = size;
                await document.fonts.ready;
                const controls = [...document.querySelectorAll('main button, main .button-link, main input')];
                return {
                    rtl: document.documentElement.dir === 'rtl',
                    width: innerWidth,
                    overflow: document.documentElement.scrollWidth > innerWidth + 1,
                    clipped: controls.filter(control => {
                        const { left, right, height } = control.getBoundingClientRect();
                        return left < -1 || right > innerWidth + 1 || height < 43;
                    }).map(control => control.textContent.trim() || control.id)
                };
            }, fontSize);
            assert.deepEqual(layout, { rtl: true, width, overflow: false, clipped: [] });
        }
    } finally {
        await page.evaluate(() => { document.documentElement.style.fontSize = ''; });
        await session.send('Emulation.clearDeviceMetricsOverride');
        await session.detach();
    }
    await page.locator('#ai-settings').scrollIntoViewIfNeeded();
    await page.screenshot({ path: path.join(output, 'profile.png') });
}

async function verifyAi(page) {
    const originalSettings = await page.evaluate(() => ilearnOffline.read('aiSettings'));
    await page.evaluate(() => ilearnOffline.write('aiSettings', JSON.stringify({
        Provider: 'custom', Endpoint: 'https://custom-ai.example.test/v1/chat/completions', Model: 'old-model', Reasoning: 'high'
    })));
    await page.reload();
    const panel = page.locator('#ai-settings');
    const connection = panel.getByRole('button', { name: 'تست اتصال' });
    const key = panel.locator('#ai-api-key');
    await expect(key).toBeVisible({ timeout: 30000 });
    await expect(panel.locator('[data-ai-provider], #ai-endpoint, #ai-model, [data-reasoning]')).toHaveCount(0);
    await expect(panel).toContainText('nvidia/nemotron-3.5-super-vl:free');
    const originalKey = await page.evaluate(() => ILearnAndroid.getApiKey());
    const endpoint = 'https://openrouter.ai/api/v1/chat/completions';
    const requests = [];
    try {
        await page.route(endpoint, async route => {
            const payload = route.request().postDataJSON();
            requests.push({ model: payload.model, provider: payload.provider, reasoning: payload.reasoning });
            await route.fulfill({
                headers: { 'access-control-allow-origin': base },
                json: { choices: [{ message: { content: 'آماده' } }] }
            });
        });
        if (originalKey) await panel.getByRole('button', { name: 'حذف کلید اختصاصی' }).click();
        await connection.click();
        await expect(panel.getByRole('alert')).toContainText('ابتدا کلید OpenRouter را وارد کن');
        await key.fill('invalid-test-key');
        await panel.getByRole('button', { name: 'ذخیرهٔ کلید' }).click();
        await expect(panel.getByRole('alert')).toContainText('کلید API معتبر نیست');
        assert.equal(requests.length, 0);
        await key.fill('sk-or-v1-ilearn-qa-synthetic-only');
        await panel.getByRole('button', { name: 'ذخیرهٔ کلید' }).click();
        await expect(panel.getByRole('status')).toContainText('کلید ذخیره شد');
        await page.reload();
        await expect(panel.getByRole('button', { name: 'حذف کلید اختصاصی' })).toBeVisible({ timeout: 30000 });
        await connection.click();
        await expect(panel.getByRole('status')).toContainText('با موفقیت برقرار شد');
        assert.deepEqual(requests, [{
            model: 'nvidia/nemotron-3.5-super-vl:free',
            provider: { allow_fallbacks: false, require_parameters: true, max_price: { prompt: 0, completion: 0, request: 0 } },
            reasoning: { enabled: false }
        }]);
        await panel.getByRole('link', { name: 'دریافت کلید از OpenRouter' }).click({ noWaitAfter: true });
        await nativeControl(/text="باز کردن مرورگر"/);
        back();
        assert.equal(new URL(page.url()).origin, base);
    } finally {
        await page.unroute(endpoint);
        await page.evaluate(value => ILearnAndroid.setApiKey(value), originalKey);
        await page.evaluate(value => ilearnOffline.write('aiSettings', value), originalSettings);
    }
    console.log('PASS Android AI offers the fixed free model, validates keys, and sends the expected request to a fixture');
}

async function verifyNativeBackup(page) {
    const name = 'ILearn-qa-' + Date.now() + '.json';
    const pathOnDevice = '/sdcard/Download/' + name;
    const fileOnHost = path.join(output, 'android-backup.json');
    const restore = page.getByRole('button', { name: 'جایگزینی سیو با پشتیبان' });

    await page.getByRole('button', { name: 'ذخیره فایل پشتیبان' }).click();
    tap(await nativeControl(/resource-id="android:id\/title".*class="android.widget.EditText"/));
    run('shell', 'input', 'keyevent', 'KEYCODE_MOVE_END', ...Array(18).fill('KEYCODE_DEL'));
    run('shell', 'input', 'text', name);
    tap(await nativeControl(/resource-id="android:id\/button1".*class="android.widget.Button"/));
    await expect.poll(() => {
        try { run('shell', 'test', '-s', pathOnDevice); return true; }
        catch { return false; }
    }).toBe(true);
    run('pull', pathOnDevice, fileOnHost);
    const backup = JSON.parse(fs.readFileSync(fileOnHost, 'utf8'));
    assert.equal(backup.Format, 'ILearn.Offline');
    assert.ok(!fs.readFileSync(fileOnHost, 'utf8').includes('sk-or-v1-ilearn-qa-synthetic-only'));
    try {
        await page.evaluate(() => ilearnOffline.write('progress', '{corrupted'));
        await page.reload();
        await expect(page.getByRole('alert').filter({ hasText: 'سیو محلی باز نشد' })).toBeVisible({ timeout: 30000 });
        await page.locator('#backup-file').click();
        tap(await nativeControl(new RegExp('text="' + name.replace('.', '\\.') + '"')));
        await expect(restore).toBeVisible();
        await Promise.all([page.waitForEvent('framenavigated'), restore.click()]);
        await expect(page.locator('#profile-name')).toHaveValue(backup.Profile.Name, { timeout: 30000 });
        const restored = await page.evaluate(async () => JSON.parse(await ilearnOffline.read('progress')));
        assert.deepEqual(restored, { ...backup.Progress, Revision: backup.Progress.Revision + 1 });
    } finally {
        await page.evaluate(async progress => {
            if (await ilearnOffline.read('progress') === '{corrupted')
                await ilearnOffline.write('progress', JSON.stringify(progress));
        }, backup.Progress);
    }
    console.log('PASS Android file picker exports and restores a backup over an unreadable save');
}

(async () => {
    fs.mkdirSync(output, { recursive: true });
    assert.equal(run('shell', 'getprop', 'ro.kernel.qemu'), '1');
    assert.match(run('shell', 'dumpsys', 'package', app), /\bDEBUGGABLE\b/);
    assert.equal(run('shell', 'settings', 'get', 'global', 'airplane_mode_on'), '1');
    assert.match(run('shell', 'dumpsys', 'connectivity'), /Active default network: none/);
    const pid = run('shell', 'pidof', app);
    run('forward', 'tcp:9223', 'localabstract:webview_devtools_remote_' + pid);
    const browser = await chromium.connectOverCDP('http://127.0.0.1:9223', { noDefaults: true });
    const errors = [];
    try {
        const page = browser.contexts()[0].pages()[0];
        page.on('pageerror', error => errors.push(error.message));
        page.on('console', message => {
            if (message.type() === 'error' && message.text().includes('Unhandled exception'))
                errors.push(message.text());
        });
        await page.goto(base + '/profile');
        const profile = page.locator('#profile-name');
        await expect(profile).toBeVisible({ timeout: 30000 });
        const newProfile = page.getByRole('button', { name: 'ساخت پروفایل و شروع' });
        if (await newProfile.isVisible()) {
            await profile.fill('آزمون اندروید');
            await page.locator('#profile-avatar').selectOption('avatar-07');
            await newProfile.click();
            await expect(page).toHaveURL(base + '/study');
            await page.goto(base + '/profile');
        }
        await expect(page.locator('#ai-api-key')).toBeVisible();
        await verifyProfileLayout(page);
        console.log('PASS profile fits portrait, landscape and enlarged text in Android WebView');
        await verifyAi(page);
        if (!await page.evaluate(async () => JSON.parse(await ilearnOffline.read('progress'))?.Study?.Settings)) {
            await page.goto(base + '/study?section=settings');
            await expect(page.locator('[data-course-id="dev-foundations"]')).toHaveAttribute('aria-pressed', 'true', { timeout: 30000 });
            await page.locator('[data-course-id="csharp-core"]').click();
            await page.locator('[data-course-id="dev-foundations"]').click();
            await expect(page.locator('[data-course-id="csharp-core"]')).toHaveAttribute('aria-pressed', 'true', { timeout: 30000 });
            await page.getByRole('button', { name: 'ذخیرهٔ برنامه', exact: true }).click();
            await expect(page.locator('#course-placement-title')).toBeVisible();
            await page.getByRole('button', { name: 'تازه‌کارم · شروع مستقیم از ابتدا', exact: true }).click();
            await expect(page.getByRole('heading', { name: /^امروز/ })).toBeVisible();
            console.log('PASS Android starts the current C# core plan through course placement');
        }
        await page.goto(base + '/study?section=lesson&unit=CSJ00');
        await expect(page.locator('#chapter-preview-title')).toBeVisible({ timeout: 30000 });
        await expect(page.locator('.study-reader .study-day-heading .learning-text').nth(1).locator('bdi[dir=ltr]')).toHaveText('C#');
        await expect(page.locator('.job-ready-panel')).toContainText('سؤال محوری فصل');
        const lessonUrl = page.url();
        const menu = page.locator('.sidebar-toggle');
        await menu.click();
        await expect(menu).toHaveAttribute('aria-expanded', 'true');
        back();
        await expect(menu).toHaveAttribute('aria-expanded', 'false');
        await expect(page).toHaveURL(lessonUrl);
        await page.getByRole('button', { name: 'گفت‌وگو با مربی هوش مصنوعی' }).click();
        const tutor = page.locator('#tutor-chat-panel[open]');
        await expect(tutor).toBeVisible();
        await page.evaluate(() => document.activeElement.blur());
        back();
        await expect(tutor).toHaveCount(0);
        await expect(page).toHaveURL(lessonUrl);
        await page.screenshot({ path: path.join(output, 'lesson.png') });
        console.log('PASS Android Back dismisses the menu and tutor without leaving the lesson');
        await page.goto(base + '/profile');
        await verifyNativeBackup(page);
        assert.deepEqual(errors, []);
    } finally {
        await browser.close();
        run('forward', '--remove', 'tcp:9223');
    }
})().catch(error => { console.error(error); process.exitCode = 1; });
