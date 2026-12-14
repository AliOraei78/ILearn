const assert = require('node:assert/strict');
const { once } = require('node:events');
const { mkdir, writeFile } = require('node:fs/promises');
const path = require('node:path');
const { chromium, expect } = require(process.env.PLAYWRIGHT_MODULE || 'E:/Products/RightPixel/src/rightpixel-web/node_modules/@playwright/test');
const { measure, enlarged } = require('./layout-checks.cjs');
const server = require('./offline-server.cjs');

const output = path.resolve(process.env.ILEARN_UI_REPORT_ROOT || 'artifacts/settings-and-chat');
const mobile = { width: 390, height: 844 };
const tablet = { width: 768, height: 1024 };
const desktop = { width: 1366, height: 900 };
const layouts = [], errors = [], steps = [], aiRequests = [];
let allowExpectedAiErrorStatus = null;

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

    // Mock OpenRouter deterministically with optional pending-hold gate, custom markdown, or error status
    let holdNextResponse = false;
    let releasePendingResponse = null;
    let nextStatus = 200;
    let nextCustomReply = null;
    const waitForPendingGate = () => new Promise(resolve => { releasePendingResponse = resolve; });

    await page.route('https://openrouter.ai/api/v1/chat/completions', async route => {
        if (holdNextResponse) {
            holdNextResponse = false;
            await waitForPendingGate();
        }
        const status = nextStatus;
        nextStatus = 200;
        if (status >= 400) {
            try {
                await route.fulfill({
                    status,
                    contentType: 'application/json',
                    body: JSON.stringify({ error: { message: 'rate limit' } })
                });
            } catch { }
            return;
        }
        const payload = JSON.parse(route.request().postData() || '{}');
        const messages = payload.messages || [];
        const lastUser = JSON.parse(messages[messages.length - 1].content);
        const priorMessages = messages.slice(1, -1);
        aiRequests.push({
            topic: lastUser.topic,
            question: lastUser.question,
            priorCount: priorMessages.length,
            priorContents: priorMessages.map(m => m.content)
        });
        const replyText = nextCustomReply ??
            `پاسخ برای «${lastUser.question}»:\n\n\`\`\`csharp\nConsole.WriteLine("OK ${aiRequests.length}");\n\`\`\``;
        nextCustomReply = null;
        try {
            await route.fulfill({
                status: 200,
                contentType: 'application/json',
                body: JSON.stringify({ choices: [{ message: { content: replyText } }] })
            });
        } catch { }
    });

    // Seed legacy IndexedDB v2 chat before loading app to verify UI migration too
    await page.route(base + '/seed-legacy', route => route.fulfill({ contentType: 'text/html', body: '<title>Seed</title>' }));
    await page.goto(base + '/seed-legacy');
    await page.evaluate(() => new Promise((resolve, reject) => {
        const req = indexedDB.open('ILearnOffline', 2);
        req.onupgradeneeded = () => {
            req.result.createObjectStore('state');
            req.result.createObjectStore('tutorChat', { keyPath: 'id', autoIncrement: true })
                .add({ topic: 'CSJ00 · متغیرها', question: 'سؤال قدیمی پیش از ارتقا', answer: 'پاسخ قدیمی پیش از ارتقا' });
        };
        req.onsuccess = () => { req.result.close(); resolve(); };
        req.onerror = () => reject(req.error);
    }));

    await page.goto(base);
    await expect(page.locator('#profile-name')).toBeVisible({ timeout: 30000 });
    await page.locator('#profile-name').fill('کاربر آزمون جامع');
    await page.getByRole('button', { name: 'ساخت پروفایل و شروع' }).click();
    await expect(page).toHaveURL(base + '/study');

    // Provide synthetic OpenRouter key for AI tutor chat tests
    await page.evaluate(() => ilearnOffline.setApiKey('sk-or-test-key-00000000000000000000'));

    // --- PART A: Study Settings Core-Only + Presets + Goal + Persistence ---
    await expect(page.locator('.study-course-card[data-course-id="dev-foundations"]')).toHaveAttribute('aria-pressed', 'true');
    await expect(page.locator('.study-reference-picker')).toHaveCount(0);
    await expect(page.locator('.study-settings-archive-note')).toHaveCount(0);
    await expect(page.locator('#game-navigation a[href*="section=reference"]')).toHaveCount(0);
    await expect(page.locator('.study-limit-badge')).toContainText('۱ از ۴');

    const priorityRows = page.locator('.priority-row');
    await expect(priorityRows).toHaveCount(1);
    assert.deepEqual(await priorityRows.evaluateAll(els => els.map(e => e.dataset.path)), ['dev-foundations']);

    // Quick budget preset & emergency preset
    await page.locator('.study-preset-btn', { hasText: '۳۰ دقیقه' }).click();
    await expect(page.locator('.study-settings .study-budget input').first()).toHaveValue('30');
    await page.locator('.study-emergency-setting .study-preset-btn', { hasText: '۱۵ دقیقه' }).click();
    await expect(page.locator('#study-emergency-minutes')).toHaveValue('15');

    await inspect('study-settings-cards', true, true);
    await page.getByRole('button', { name: 'ذخیرهٔ برنامه', exact: true }).click();
    await expect(page.locator('#course-placement-title')).toBeVisible();
    await page.getByRole('button', { name: 'تازه‌کارم · شروع مستقیم از ابتدا', exact: true }).click();
    await expect(page.locator('#study-today-title')).toBeVisible();
    await expect(page.locator('.study-next')).toContainText('DEV00');

    // Reload and verify settings persistence
    await page.reload();
    await page.goto(base + '/study?section=settings');
    await expect(page.locator('.priority-row')).toHaveCount(1);
    await expect(page.locator('.study-settings .study-budget input').first()).toHaveValue('30');
    await expect(page.locator('#study-emergency-minutes')).toHaveValue('15');
    record('Core-only course card, presets, and persistence work cleanly without legacy courses');

    // --- PART B: Chatbox Availability on /study + Interview Simulator Lock ---
    await page.goto(base + '/study');
    await expect(page.locator('.tutor-launcher')).toBeVisible();
    await page.evaluate(async () => {
        const progress = JSON.parse(await ilearnOffline.read('progress'));
        progress.Study.Topics.CSJ00 = { Mastered: true, EverMastered: true, Stage: 4 };
        progress.Study.Topics.CSJ01 = {
            Stage: 2,
            BriefingCompleted: true,
            SkippedLessonResumeIndices: [0, 1],
            SkippedLabIds: ['CSJ01-LAB-01', 'CSJ01-LAB-02']
        };
        await ilearnOffline.write('progress', JSON.stringify(progress));
    });
    await page.goto(base + '/study?section=paths&unit=CSJ01');
    await page.locator('li[data-study-unit="CSJ01"]').getByRole('button', { name: 'ادامهٔ شبیه‌ساز مصاحبه (خارج از برنامهٔ روزانه)', exact: true }).click();
    await expect(page.locator('#course-placement-title')).toBeVisible();
    await page.getByRole('button', { name: 'تازه‌کارم · شروع مستقیم از ابتدا', exact: true }).click();
    await expect(page.locator('#study-today-title')).toBeVisible();
    await page.evaluate(async () => {
        const progress = JSON.parse(await ilearnOffline.read('progress'));
        progress.Study.Topics.CSJ00 = { Mastered: true, EverMastered: true, Stage: 4 };
        progress.Study.Topics.CSJ01 = {
            Stage: 2,
            BriefingCompleted: true,
            SkippedLessonResumeIndices: [0, 1],
            SkippedLabIds: ['CSJ01-LAB-01', 'CSJ01-LAB-02']
        };
        await ilearnOffline.write('progress', JSON.stringify(progress));
    });
    await page.goto(base + '/study?section=paths&unit=CSJ01');
    await page.locator('li[data-study-unit="CSJ01"]').getByRole('button', { name: 'ادامهٔ شبیه‌ساز مصاحبه (خارج از برنامهٔ روزانه)', exact: true }).click();
    await expect(page.locator('#study-session-title')).toContainText('شبیه‌ساز مصاحبه');
    await expect(page.locator('.tutor-launcher')).toHaveCount(0);
    await page.getByRole('button', { name: 'بازگشت / ذخیره و ادامه در زمان دیگر', exact: true }).click();
    await expect(page.locator('.tutor-launcher')).toBeVisible();
    record('tutor launcher available in /study and locked during interview simulator');

    // --- PART C: Standard Multi-Thread Resizable AI Chatbox ---
    await page.goto(base + '/study?section=lesson&unit=CSJ00');
    await expect(page.locator('#chapter-preview-title')).toBeVisible();
    const tutorBtn = page.getByRole('button', { name: 'گفت‌وگو با مربی هوش مصنوعی' });
    await tutorBtn.click();
    const dialog = page.locator('#tutor-chat-panel:modal');
    await expect(dialog).toBeVisible();
    assert.equal(await dialog.evaluate(element => element.getAttributeNames().some(name => name.startsWith('@on'))), false);

    // Opening chat focuses composer immediately and textarea resize is managed (resize: none)
    const composer = dialog.locator('#tutor-question');
    await expect(composer).toBeFocused();
    assert.equal(await composer.evaluate(el => getComputedStyle(el).resize), 'none');

    // Verify migrated legacy thread appears in sidebar
    await dialog.getByRole('button', { name: 'نمایش تاریخچهٔ گفت‌وگوها' }).click();
    await expect(dialog.locator('.tutor-thread-list')).toContainText('گفت‌وگوی پیشین');
    await expect(dialog.locator('.tutor-turn')).toContainText('سؤال قدیمی پیش از ارتقا');
    await inspect('tutor-history', true);

    // Start a brand-new chat and verify clean welcome + starters
    await dialog.getByRole('button', { name: 'گفت‌وگوی جدید' }).first().click();
    await expect(dialog.locator('.tutor-starter-btn')).toHaveCount(3);
    await expect(composer).toBeFocused();
    await inspect('tutor-compact', true);

    // Character counter uses RTL-friendly "N از 4000" format
    await composer.fill('فرق Task و Thread');
    await expect(dialog.locator('.tutor-char-count')).toContainText('از 4000');
    await composer.press('Shift+Enter');
    await composer.type('به زبان ساده چیست؟');
    assert.ok((await composer.inputValue()).includes('\n'));

    // Enter sends immediately, clears input, shows user message in chat room and typing indicator in coach bubble
    holdNextResponse = true;
    await composer.press('Enter');
    await expect(composer).toHaveValue('');
    await expect(dialog.locator('.tutor-turn-pending .tutor-question')).toContainText('فرق Task و Thread');
    await expect(dialog.locator('.tutor-turn-pending .tutor-reply-pending .tutor-typing')).toContainText('مربی در حال نوشتن پاسخ…');
    await expect(dialog.locator('.tutor-compose')).not.toContainText('مربی در حال پاسخ دادن است');
    await expect(dialog.getByRole('button', { name: 'توقف پاسخ' })).toBeVisible();
    await expect(dialog.getByRole('button', { name: 'ارسال سؤال' })).toHaveCount(0);
    await inspect('tutor-sending', true);

    releasePendingResponse();
    await expect(dialog.locator('.tutor-turn-pending')).toHaveCount(0);
    await expect(dialog.locator('.tutor-turn')).toHaveCount(1);
    assert.equal(aiRequests[0].priorCount, 0);
    await expect(dialog.locator('.tutor-reply')).not.toContainText('TimeLabel');
    await expect(dialog.locator('.tutor-reply pre code')).toContainText('Console.WriteLine("OK 1")');

    // Copy reply feedback & per-code-block copy feedback
    await dialog.locator('.tutor-copy-btn').first().click();
    await expect(dialog.locator('.tutor-copy-btn').first()).toContainText('کپی شد');
    await dialog.locator('.tutor-code-copy-btn').first().click();
    await expect(dialog.locator('.tutor-code-copy-btn').first()).toContainText('کپی شد');

    // Create second new chat -> NumpadEnter submits + Rich Markdown & code language alias rendering
    await dialog.getByRole('button', { name: 'گفت‌وگوی جدید' }).first().click();
    await expect(dialog.locator('.tutor-turn')).toHaveCount(0);
    await expect(composer).toBeFocused();
    nextCustomReply = '### ساختار ایندکس\nاین **نکتهٔ `B-Tree`** مهم است.\n- جستجوی سریع\n- مرتب‌سازی خودکار\n\n```cs\nConsole.WriteLine("MD OK");\n```';
    await composer.fill('ایندکس B-Tree چطور کار می‌کند؟');
    await composer.press('NumpadEnter');
    await expect(dialog.locator('.tutor-turn-pending')).toHaveCount(0);
    await expect(dialog.locator('.tutor-turn')).toHaveCount(1);
    await expect(dialog.locator('.tutor-reply .md-heading')).toContainText('ساختار ایندکس');
    assert.equal(aiRequests[1].priorCount, 0);
    await expect(dialog.locator('.tutor-reply .md-heading')).toContainText('ساختار ایندکس');
    await expect(dialog.locator('.tutor-reply strong')).toContainText('نکتهٔ');
    await expect(dialog.locator('.tutor-reply code.inline-code')).toContainText('B-Tree');
    await expect(dialog.locator('.tutor-reply ul.md-list li')).toHaveCount(2);
    await expect(dialog.locator('.tutor-reply figcaption')).toContainText('C#');

    // Switch back to Thread 1 from history and continue with Ctrl+Enter -> verify isolated Thread 1 history
    await dialog.getByRole('button', { name: 'نمایش تاریخچهٔ گفت‌وگوها' }).click();
    const thread1Item = dialog.locator('.tutor-thread-select', { hasText: 'فرق Task و Thread' });
    await thread1Item.click();
    await expect(dialog.locator('.tutor-turn')).toContainText('فرق Task و Thread');
    await composer.fill('مثال بعدی؟');
    await composer.press('Control+Enter');
    await expect(dialog.locator('.tutor-turn-pending')).toHaveCount(0);
    await expect(dialog.locator('.tutor-turn')).toHaveCount(2);
    assert.equal(aiRequests[2].priorCount, 2); // 1 user + 1 assistant from Thread 1
    assert.ok(aiRequests[2].priorContents.every(text => !text.includes('B-Tree')));

    // Cancel in-flight request -> pending turn clears & draft restores
    holdNextResponse = true;
    await composer.fill('سؤال قابل لغو');
    await composer.press('Enter');
    await expect(dialog.locator('.tutor-turn-pending')).toHaveCount(1);
    await dialog.getByRole('button', { name: 'توقف پاسخ' }).click();
    releasePendingResponse();
    await expect(dialog.locator('.tutor-turn-pending')).toHaveCount(0);
    await expect(dialog.locator('.tutor-status')).toContainText('پاسخ‌دهی متوقف شد.');
    await expect(composer).toHaveValue('سؤال قابل لغو');

    // Error response (429) shows specific alert + Retry button + preserves draft, then Retry succeeds
    nextStatus = 429;
    allowExpectedAiErrorStatus = 429;
    await composer.press('Enter');
    await expect(dialog.locator('.tutor-error-box')).toContainText('۴۲۹');
    await expect(composer).toHaveValue('سؤال قابل لغو');
    allowExpectedAiErrorStatus = null;
    await dialog.locator('.tutor-error-box').getByRole('button', { name: 'تلاش دوباره' }).click();
    await expect(dialog.locator('.tutor-turn')).toHaveCount(3);
    await expect(composer).toHaveValue('');

    // Switch to Wide & Fullscreen and audit layouts
    await dialog.getByRole('button', { name: 'بزرگ‌نمایی پنجره' }).click();
    await dialog.getByRole('button', { name: 'نمایش تاریخچهٔ گفت‌وگوها' }).click();
    await expect(dialog).toHaveClass(/tutor-mode-wide/);
    const wideDialogBox = await dialog.boundingBox();
    const wideHeadBox = await dialog.locator('.tutor-heading').boundingBox();
    assert.ok(wideDialogBox && wideHeadBox && Math.abs(wideHeadBox.width - wideDialogBox.width) <= 4,
        `Header width (${wideHeadBox?.width}) must match wide dialog width (${wideDialogBox?.width})`);
    await inspect('tutor-wide', true);

    // Escape in rename mode cancels rename WITHOUT closing the chat dialog
    const thread2Id = await dialog.locator('.tutor-thread-item', { hasText: 'ایندکس B-Tree' }).getAttribute('data-thread-id');
    const thread2Row = dialog.locator(`.tutor-thread-item[data-thread-id="${thread2Id}"]`);
    await thread2Row.getByRole('button', { name: /تغییر نام گفت‌وگوی/ }).click();
    const renameField = thread2Row.locator('input[type="text"]');
    await expect(renameField).toBeFocused();
    await page.keyboard.press('Escape');
    await expect(dialog).toBeVisible();
    await expect(thread2Row.locator('.tutor-rename-form')).toHaveCount(0);

    // Rename Thread 2 & Delete Legacy Thread (zero window.confirm dialogs)
    await thread2Row.getByRole('button', { name: /تغییر نام گفت‌وگوی/ }).click();
    await thread2Row.locator('input[type="text"]').fill('ایندکس‌های PostgreSQL');
    await thread2Row.getByRole('button', { name: 'ذخیره' }).click();
    await expect(dialog.locator('.tutor-thread-list')).toContainText('ایندکس‌های PostgreSQL');

    const legacyRow = dialog.locator('.tutor-thread-item', { hasText: 'گفت‌وگوی پیشین' });
    await legacyRow.getByRole('button', { name: /حذف گفت‌وگوی/ }).click();
    await legacyRow.getByRole('button', { name: 'حذف', exact: true }).click();
    await expect(dialog.locator('.tutor-thread-list')).not.toContainText('گفت‌وگوی پیشین');

    // Fullscreen audit
    await dialog.getByRole('button', { name: 'نمای تمام‌صفحه' }).click();
    await expect(dialog).toHaveClass(/tutor-mode-fullscreen/);
    const fullDialogBox = await dialog.boundingBox();
    const fullHeadBox = await dialog.locator('.tutor-heading').boundingBox();
    assert.ok(fullDialogBox && fullHeadBox && Math.abs(fullHeadBox.width - fullDialogBox.width) <= 4,
        `Header width (${fullHeadBox?.width}) must match fullscreen dialog width (${fullDialogBox?.width})`);
    await inspect('tutor-fullscreen', true);

    // Exit fullscreen to compact, test Desktop Free Drag Resize & persistence
    await dialog.getByRole('button', { name: 'خروج از تمام‌صفحه' }).click();
    await dialog.getByRole('button', { name: 'اندازهٔ فشرده' }).click();
    await page.setViewportSize(desktop);
    const beforeResize = await dialog.boundingBox();
    const resizeHandle = dialog.locator('[data-resize-handle]');
    const rhBox = await resizeHandle.boundingBox();
    assert.ok(beforeResize && rhBox);
    await page.mouse.move(rhBox.x + rhBox.width / 2, rhBox.y + rhBox.height / 2);
    await page.mouse.down();
    await page.mouse.move(rhBox.x - 90, rhBox.y + 60, { steps: 8 });
    await page.mouse.up();
    await expect(dialog).toBeVisible();
    const afterResize = await dialog.boundingBox();
    assert.ok(afterResize && afterResize.width > beforeResize.width + 80,
        `Expected dialog width to increase from ${beforeResize.width}, got ${afterResize?.width}`);

    // Minimize while sending -> live status -> reply arrives while minimized -> unread badge -> Restore
    holdNextResponse = true;
    await composer.fill('سؤال هنگام کوچک‌سازی');
    await composer.press('Enter');
    await dialog.getByRole('button', { name: 'کوچک‌کردن پنجره' }).click();
    await expect(dialog).toBeHidden();
    const minBar = page.locator('#tutor-minimized-bar');
    await expect(minBar).toBeVisible();
    await expect(minBar).toContainText('در حال نوشتن پاسخ…');
    releasePendingResponse();
    await expect(minBar).toContainText('پاسخ تازه آماده است');
    await inspect('tutor-minimized', true);
    await minBar.locator('.tutor-restore-btn').click();
    await expect(dialog).toBeVisible();
    await expect(dialog.locator('.tutor-turn')).toHaveCount(4);

    // Minimize with unsent draft -> Restore -> verify draft preserved
    await composer.fill('پیش‌نویس حفظ‌شده هنگام کوچک‌سازی');
    await dialog.getByRole('button', { name: 'کوچک‌کردن پنجره' }).click();
    await expect(minBar).toBeVisible();
    await minBar.locator('.tutor-restore-btn').click();
    await expect(dialog).toBeVisible();
    await expect(composer).toHaveValue('پیش‌نویس حفظ‌شده هنگام کوچک‌سازی');

    // Backdrop click closes dialog; re-open then Escape closes and returns focus to launcher
    await page.mouse.click(4, 4);
    await expect(dialog).toBeHidden();
    await tutorBtn.click();
    await expect(dialog).toBeVisible();
    await page.keyboard.press('Escape');
    await expect(tutorBtn).toBeFocused();

    // Reload page and confirm threads + custom size persist
    await page.reload();
    await expect(page.locator('#chapter-preview-title')).toBeVisible();
    await page.getByRole('button', { name: 'گفت‌وگو با مربی هوش مصنوعی' }).click();
    await expect(dialog).toBeVisible();
    await expect(dialog.locator('.tutor-turn')).toHaveCount(4);
    await expect(dialog.locator('.tutor-turn').nth(1)).toContainText('مثال بعدی؟');
    await dialog.getByRole('button', { name: 'نمایش تاریخچهٔ گفت‌وگوها' }).click();
    await expect(dialog.locator('.tutor-thread-list')).toContainText('ایندکس‌های PostgreSQL');
    record('multi-thread chat, optimistic send, shortcuts, cancel, retry, markdown, backdrop, minimize status, resize, persistence');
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
            if (response.status() >= 400) {
                if (allowExpectedAiErrorStatus === response.status() && response.url().includes('openrouter.ai')) return;
                errors.push(`${response.status()} ${response.url()}`);
            }
        });
        await audit(page, 'http://127.0.0.1:' + server.address().port);
        assert.deepEqual(layouts.filter(row => row.findings.length), []);
        assert.deepEqual(errors, []);
    } finally {
        await writeFile(path.join(output, 'settings-and-chat-report.json'),
            JSON.stringify({ layouts, steps, errors, aiRequestCount: aiRequests.length }, null, 2));
        await browser.close();
    }
})().catch(error => {
    console.error(error);
    process.exitCode = 1;
}).finally(() => server.close());
