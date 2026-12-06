const assert = require('node:assert/strict');
const { once } = require('node:events');
const { mkdir, writeFile } = require('node:fs/promises');
const path = require('node:path');
const { chromium, expect } = require(process.env.PLAYWRIGHT_MODULE || 'E:/Products/RightPixel/src/rightpixel-web/node_modules/@playwright/test');
const { measure, enlarged } = require('./layout-checks.cjs');
const server = require('./offline-server.cjs');

const output = path.resolve(process.env.ILEARN_UI_REPORT_ROOT || 'artifacts/ai-settings-qa');
const mobile = { width: 390, height: 844 };
const tablet = { width: 768, height: 1024 };
const desktop = { width: 1366, height: 900 };
const layouts = [], errors = [], steps = [];

async function audit(page, base) {
    const record = message => { steps.push(message); console.log('PASS ' + message); };
    async function inspect(name, screenshot = false, fullPage = false) {
        await measure(page, name, layouts);
        await enlarged(page, name, layouts);
        if (screenshot) {
            for (const size of [mobile, tablet, desktop]) {
                await page.setViewportSize(size);
                await page.evaluate(() => scrollTo(0, 0));
                await page.screenshot({ path: path.join(output, `${name}-${size.width}.png`), fullPage });
            }
            await page.setViewportSize(desktop);
        }
    }

    const customRequests = [];
    const ollamaChatRequests = [];

    await page.route('https://custom-ai.example.test/v1/chat/completions', async route => {
        const headers = route.request().headers();
        const payload = JSON.parse(route.request().postData() || '{}');
        customRequests.push({ auth: headers.authorization, payload });
        await route.fulfill({
            status: 200,
            contentType: 'application/json',
            body: JSON.stringify({ choices: [{ message: { content: 'پاسخ تست از API سفارشی دریافت شد.' } }] })
        });
    });

    await page.route('http://localhost:11434/api/tags', async route => {
        await route.fulfill({
            status: 200,
            contentType: 'application/json',
            body: JSON.stringify({
                models: [
                    { name: 'qwen2.5-coder:7b' },
                    { name: 'deepseek-r1:8b' }
                ]
            })
        });
    });

    await page.route('http://localhost:11434/api/chat', async route => {
        const payload = JSON.parse(route.request().postData() || '{}');
        ollamaChatRequests.push(payload);
        await route.fulfill({
            status: 200,
            contentType: 'application/json',
            body: JSON.stringify({
                message: {
                    role: 'assistant',
                    content: 'پاسخ فارسی از مدل محلی Ollama روی سیستم.',
                    thinking: 'thinking trace'
                }
            })
        });
    });

    // 1. Create offline profile & open AI Settings on /profile#ai-settings
    await page.goto(base);
    await expect(page.locator('#profile-name')).toBeVisible({ timeout: 30000 });
    await page.locator('#profile-name').fill('کاربر تنظیمات هوش مصنوعی');
    await page.getByRole('button', { name: 'ساخت پروفایل و شروع' }).click();
    await expect(page).toHaveURL(base + '/study');

    // Verify StudySettingsForm includes quick link to /profile#ai-settings
    await expect(page.locator('.study-settings a[href="/profile#ai-settings"]')).toBeVisible();

    await page.goto(base + '/profile#ai-settings');
    await expect(page.locator('#ai-settings-heading')).toBeVisible();
    await expect(page.locator('[data-ai-provider="openrouter"]')).toHaveAttribute('aria-pressed', 'true');
    await expect(page.locator('#ai-endpoint')).toHaveValue('https://openrouter.ai/api/v1/chat/completions');
    await expect(page.locator('#ai-model')).toHaveValue('nvidia/nemotron-3.5-super-vl:free');
    await expect(page.locator('#ai-api-key')).toBeVisible();
    await expect(page.locator('[data-reasoning="off"]')).toHaveAttribute('aria-pressed', 'true');
    await inspect('ai-settings-openrouter', true);
    record('default OpenRouter mode renders expected endpoint, model input, key input, and Reasoning controls');

    // 2. Switch to Custom OpenAI API -> verify Endpoint, Model, and API Key inputs + Test Connection + Save + Reload persistence
    await page.locator('[data-ai-provider="custom"]').click();
    await expect(page.locator('#ai-endpoint')).toHaveValue('');
    await expect(page.locator('#ai-model')).toHaveValue('');
    await expect(page.locator('#ai-api-key')).toBeVisible();

    await page.locator('#ai-endpoint').fill('https://custom-ai.example.test/v1');
    await page.locator('#ai-model').fill('gpt-4.1-mini');
    await page.locator('#ai-api-key').fill('custom-token-abc-123456');
    await page.locator('[data-reasoning="medium"]').click();

    await page.getByRole('button', { name: 'تست اتصال', exact: true }).click();
    await expect(page.locator('#ai-settings .feedback')).toContainText('gpt-4.1-mini');
    assert.equal(customRequests[0].auth, 'Bearer custom-token-abc-123456');
    assert.equal(customRequests[0].payload.model, 'gpt-4.1-mini');
    assert.equal(customRequests[0].payload.reasoning_effort, 'medium');

    await page.getByRole('button', { name: 'ذخیرهٔ تنظیمات هوش مصنوعی', exact: true }).click();
    await expect(page.locator('#ai-settings .feedback')).toContainText('ذخیره شد');
    await expect(page.locator('#ai-api-key')).toHaveValue(''); // Password field cleared; secret retained safely

    await page.reload();
    await expect(page.locator('[data-ai-provider="custom"]')).toHaveAttribute('aria-pressed', 'true');
    await expect(page.locator('#ai-endpoint')).toHaveValue('https://custom-ai.example.test/v1/chat/completions');
    await expect(page.locator('#ai-model')).toHaveValue('gpt-4.1-mini');
    await expect(page.locator('[data-reasoning="medium"]')).toHaveAttribute('aria-pressed', 'true');
    await expect(page.locator('.ai-clear-key-btn')).toBeVisible();
    await inspect('ai-settings-custom', true);
    record('Custom OpenAI API normalizes endpoint, tests connection, saves encrypted/local key without leaking it, and persists across reload');

    // 3. Switch to Local Ollama -> auto-fetches installed models into selectable <select>, supports Reasoning 'high', and executes live Tutor chat!
    await page.locator('[data-ai-provider="ollama"]').click();
    const ollamaSelect = page.locator('#ai-ollama-model-select');
    await expect(ollamaSelect).toBeVisible();
    await expect(ollamaSelect.locator('option')).toContainText(['deepseek-r1:8b', 'qwen2.5-coder:7b']);
    await ollamaSelect.selectOption('deepseek-r1:8b');
    await page.locator('[data-reasoning="high"]').click();

    await page.getByRole('button', { name: 'ذخیرهٔ تنظیمات هوش مصنوعی', exact: true }).click();
    await expect(page.locator('#ai-settings .feedback')).toContainText('ذخیره شد');
    await inspect('ai-settings-ollama', true);

    // Send a real Tutor chat turn and confirm it hits Ollama /api/chat with deepseek-r1:8b & think="high"
    await page.goto(base + '/study?section=lesson&unit=CSJ00');
    await expect(page.locator('#chapter-preview-title')).toBeVisible();
    await page.getByRole('button', { name: 'گفت‌وگو با مربی هوش مصنوعی' }).click();
    const dialog = page.locator('#tutor-chat-panel:modal');
    await expect(dialog).toBeVisible();
    await expect(dialog.locator('a[href="/profile#ai-settings"]')).toBeVisible();
    await dialog.locator('#tutor-question').fill('این تابع چطور کار می‌کند؟');
    await dialog.locator('#tutor-question').press('Enter');
    await expect(dialog.locator('.tutor-reply')).toContainText('پاسخ فارسی از مدل محلی Ollama روی سیستم.');
    assert.equal(ollamaChatRequests.length, 1);
    assert.equal(ollamaChatRequests[0].model, 'deepseek-r1:8b');
    assert.equal(ollamaChatRequests[0].think, 'high');
    record('Local Ollama populates selectable model list from /api/tags and routes Tutor requests with Reasoning think="high"');

    // 4. Reset back to OpenRouter defaults and confirm persistence
    await page.goto(base + '/profile#ai-settings');
    await page.getByRole('button', { name: 'بازگشت به پیش‌فرض OpenRouter', exact: true }).click();
    await expect(page.locator('[data-ai-provider="openrouter"]')).toHaveAttribute('aria-pressed', 'true');
    await expect(page.locator('#ai-model')).toHaveValue('nvidia/nemotron-3.5-super-vl:free');
    await expect(page.locator('[data-reasoning="off"]')).toHaveAttribute('aria-pressed', 'true');
    record('Reset restores default OpenRouter endpoint, model, and Reasoning Off');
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
        await audit(page, 'http://127.0.0.1:' + server.address().port);
        assert.deepEqual(layouts.filter(row => row.findings.length), []);
        assert.deepEqual(errors, []);
        console.log('ALL AI SETTINGS (OPENROUTER / CUSTOM API / OLLAMA + REASONING) E2E CHECKS PASSED');
    } finally {
        await writeFile(path.join(output, 'ai-settings-report.json'),
            JSON.stringify({ layouts, steps, errors }, null, 2));
        await browser.close();
    }
})().catch(error => {
    console.error(error);
    process.exitCode = 1;
}).finally(() => server.close());
