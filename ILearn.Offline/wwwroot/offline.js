document.getElementById('offline-reload')?.addEventListener('click', () => location.reload());
window.ilearnOffline = (() => {
    let database;
    const open = () => database ||= new Promise((resolve, reject) => {
        const request = indexedDB.open('ILearnOffline', 4);
        request.onupgradeneeded = event => {
            const db = request.result;
            const tx = request.transaction;
            if (event.oldVersion === 0) db.createObjectStore('state');
            if (event.oldVersion < 2) db.createObjectStore('tutorChat', { keyPath: 'id', autoIncrement: true });
            if (event.oldVersion < 3) db.createObjectStore('curriculum');
            if (event.oldVersion < 4) {
                const threads = db.createObjectStore('tutorThreads', { keyPath: 'id' });
                threads.createIndex('byUpdatedAt', 'updatedAt');
                const chat = tx.objectStore('tutorChat');
                if (!chat.indexNames.contains('byThread')) chat.createIndex('byThread', 'threadId');
                const legacyId = '00000000-0000-4000-8000-000000000001';
                const nowIso = new Date().toISOString();
                let count = 0;
                let lastTopic = '';
                const cursorReq = chat.openCursor();
                cursorReq.onsuccess = () => {
                    const cursor = cursorReq.result;
                    if (!cursor) {
                        if (count > 0) {
                            threads.put({
                                id: legacyId,
                                title: 'گفت‌وگوی پیشین',
                                topic: lastTopic || 'مربی هوش مصنوعی',
                                createdAt: nowIso,
                                updatedAt: nowIso,
                                turnCount: count
                            });
                        }
                        return;
                    }
                    const value = cursor.value;
                    if (!value.threadId) {
                        count++;
                        if (value.topic) lastTopic = value.topic;
                        cursor.update({
                            ...value,
                            threadId: legacyId,
                            createdAt: value.createdAt || nowIso
                        });
                    }
                    cursor.continue();
                };
            }
        };
        request.onblocked = () => {
            database = undefined;
            reject(new Error('برای به‌روزرسانی فضای ذخیره، تب‌های دیگر برنامه را ببند.'));
        };
        request.onsuccess = () => {
            const db = request.result;
            db.onversionchange = () => { db.close(); database = undefined; };
            resolve(db);
        };
        request.onerror = () => { database = undefined; reject(new Error('فضای ذخیرهٔ دستگاه باز نشد.')); };
    });
    async function transaction(mode, action, storeName = 'state') {
        const db = await open();
        return new Promise((resolve, reject) => {
            const tx = db.transaction(storeName, mode);
            let result, failure;
            tx.oncomplete = () => resolve(result);
            tx.onabort = tx.onerror = () => reject(failure || new Error('ذخیره انجام نشد؛ فضای دستگاه را بررسی کن.'));
            const primaryStore = Array.isArray(storeName) ? tx.objectStore(storeName[0]) : tx.objectStore(storeName);
            action(primaryStore, value => result = value, message => { failure = new Error(message); tx.abort(); }, tx);
        });
    }
    const read = key => transaction('readonly', (store, done) => {
        const request = store.get(key);
        request.onsuccess = () => done(request.result ?? null);
    });
    const write = (key, value) => transaction('readwrite', store => store.put(value, key));
    const readCurriculum = () => transaction('readonly', (store, done) => {
        const request = store.get('current');
        request.onsuccess = () => done(request.result ?? null);
    }, 'curriculum');
    const writeCurriculum = (version, bytes) => transaction('readwrite',
        store => store.put({ version, bytes }, 'current'), 'curriculum');
    async function fetchCurriculum(cachedVersion) {
        const controller = new AbortController();
        const timeout = setTimeout(() => controller.abort(), 10000);
        const fetchAsset = async path => {
            const response = await fetch(new URL(path, document.baseURI), { cache: 'no-store', signal: controller.signal });
            if (!response.ok) throw new Error('Offline curriculum export is unavailable.');
            return response;
        };
        try {
            const version = (await (await fetchAsset('curriculum.version')).text()).trim();
            if (!/^[0-9a-f]{64}$/.test(version)) throw new Error('Invalid offline curriculum version.');
            if (version === cachedVersion) return null;
            const response = await fetchAsset(`curriculum.pack?v=${version}`);
            return { version, bytes: new Uint8Array(await response.arrayBuffer()) };
        } finally {
            clearTimeout(timeout);
        }
    }
    const showCurriculumError = () => {
        document.getElementById('curriculum-status').textContent = 'محتوای آموزشی باز نشد. بستهٔ آفلاین یا فضای ذخیرهٔ دستگاه را بررسی کن.';
    };
    const readChat = (before, count) => transaction('readonly', (store, done) => {
        const turns = [];
        const request = store.openCursor(before === null ? null : IDBKeyRange.upperBound(before, true), 'prev');
        request.onsuccess = () => {
            const cursor = request.result;
            if (!cursor || turns.length === count) return done(turns);
            turns.push(cursor.value);
            cursor.continue();
        };
    }, 'tutorChat');
    const appendChat = (topic, question, answer) => transaction('readwrite', (store, done) => {
        const request = store.add({ topic, question, answer });
        request.onsuccess = () => done(request.result);
    }, 'tutorChat');
    const listChatThreads = limit => transaction('readonly', (store, done) => {
        const request = store.getAll();
        request.onsuccess = () => {
            const rows = (request.result || [])
                .sort((a, b) => (b.updatedAt || '').localeCompare(a.updatedAt || '') || String(b.id).localeCompare(String(a.id)))
                .slice(0, limit);
            done(rows);
        };
    }, 'tutorThreads');
    const getChatThread = threadId => transaction('readonly', (store, done) => {
        const request = store.get(threadId);
        request.onsuccess = () => done(request.result ?? null);
    }, 'tutorThreads');
    const createChatThread = (id, title, topic) => transaction('readwrite', (store, done) => {
        const now = new Date().toISOString();
        const thread = { id, title, topic, createdAt: now, updatedAt: now, turnCount: 0 };
        const request = store.add(thread);
        request.onsuccess = () => done(thread);
    }, 'tutorThreads');
    const renameChatThread = (threadId, title) => transaction('readwrite', (store, done) => {
        const getReq = store.get(threadId);
        getReq.onsuccess = () => {
            if (!getReq.result) return done(false);
            store.put({ ...getReq.result, title });
            done(true);
        };
    }, 'tutorThreads');
    const deleteChatThread = threadId => transaction('readwrite', (_, done, _abort, tx) => {
        const threads = tx.objectStore('tutorThreads');
        const chat = tx.objectStore('tutorChat');
        const getReq = threads.get(threadId);
        getReq.onsuccess = () => {
            if (!getReq.result) return done(false);
            threads.delete(threadId);
            const cursorReq = chat.index('byThread').openCursor(IDBKeyRange.only(threadId));
            cursorReq.onsuccess = () => {
                const cursor = cursorReq.result;
                if (!cursor) return done(true);
                cursor.delete();
                cursor.continue();
            };
        };
    }, ['tutorThreads', 'tutorChat']);
    const readThreadTurns = (threadId, before, count) => transaction('readonly', (store, done) => {
        const request = store.index('byThread').getAll(IDBKeyRange.only(threadId));
        request.onsuccess = () => {
            const rows = (request.result || [])
                .filter(item => before === null || item.id < before)
                .sort((a, b) => b.id - a.id)
                .slice(0, count);
            done(rows);
        };
    }, 'tutorChat');
    const appendThreadTurn = (threadId, topic, question, answer) => transaction('readwrite', (_, done, abort, tx) => {
        const threads = tx.objectStore('tutorThreads');
        const chat = tx.objectStore('tutorChat');
        const getReq = threads.get(threadId);
        getReq.onsuccess = () => {
            const thread = getReq.result;
            if (!thread) { abort('گفت‌وگو پیدا نشد.'); return; }
            const now = new Date().toISOString();
            threads.put({ ...thread, updatedAt: now, turnCount: (thread.turnCount || 0) + 1 });
            const addReq = chat.add({ threadId, topic, question, answer, createdAt: now });
            addReq.onsuccess = () => done({ id: addReq.result, createdAt: now });
        };
    }, ['tutorThreads', 'tutorChat']);
    const saveProgress = json => transaction('readwrite', (store, done, abort) => {
        const progress = JSON.parse(json);
        const request = store.get('progress');
        request.onsuccess = () => {
            const current = request.result ? JSON.parse(request.result) : { Revision: 0 };
            if (progress.Revision !== current.Revision) {
                abort('سیو در صفحهٔ دیگری تغییر کرده؛ این صفحه را دوباره باز کن. نوشتهٔ ذخیره‌نشده را اول کپی کن.');
                return;
            }
            progress.Revision++;
            store.put(JSON.stringify(progress), 'progress');
            done(progress.Revision);
        };
    });
    const snapshot = () => transaction('readonly', (store, done) => {
        const profile = store.get('profile'), progress = store.get('progress');
        progress.onsuccess = () => done(JSON.stringify({
            Format: 'ILearn.Offline', Version: 1,
            Profile: profile.result ? JSON.parse(profile.result) : { Id: '11111111-1111-4111-8111-111111111111', Name: 'بازیکن', Avatar: 'avatar-01', Stamp: '' },
            Progress: progress.result ? JSON.parse(progress.result) : { Version: 1, Revision: 0, Lesson: 'R001', Position: 0, Positions: {}, CodeRoomExercise: '', InterviewQuestion: '', Entries: {}, IntroductionsRead: [], IntroductionSessions: {} }
        }));
    });
    function validateBackup(json) {
        const invalid = () => { throw new Error('فایل پشتیبان معتبر ILearn نیست؛ سیو قبلی تغییر نکرد.'); };
        if (typeof json !== 'string' || json.length > 32 * 1024 * 1024) invalid();
        let backup;
        try { backup = JSON.parse(json); } catch { invalid(); }
        const object = x => x && typeof x === 'object' && !Array.isArray(x);
        const text = (x, max = 100000) => typeof x === 'string' && x.length <= max;
        const integer = x => Number.isSafeInteger(x) && Math.abs(x) <= 2147483647;
        const list = (x, test, max = 2000) => Array.isArray(x) && x.length <= max && x.every(test);
        const map = (x, test, max = 5000) => object(x) && Object.keys(x).length <= max && Object.entries(x).every(([key, value]) => text(key, 300) && test(value));
        if (!object(backup) || backup.Format !== 'ILearn.Offline' || backup.Version !== 1) invalid();
        const p = backup.Profile, s = backup.Progress;
        if (!object(p) || !text(p.Name, 50) || !p.Name.trim() || !/^avatar-(0[1-9]|[1-3][0-9]|4[0-8])$/.test(p.Avatar) ||
            !/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(p.Id) || !text(p.Stamp)) invalid();
        if (!object(s) || s.Version !== 1 || !integer(s.Revision) || s.Revision < 0 || !text(s.Lesson, 20) ||
            !integer(s.Position) || !map(s.Positions, integer) || !text(s.CodeRoomExercise, 300) || !text(s.InterviewQuestion, 300) || !list(s.IntroductionsRead, x => text(x, 100))) invalid();
        if (s.IntroductionSessions !== undefined && !map(s.IntroductionSessions, value => integer(value) && value >= 0)) invalid();
        if (s.Study !== undefined) {
            const study = s.Study;
            const range = (n, min, max) => integer(n) && n >= min && n <= max;
            const budget = n => range(n, 0, 1440);
            const date = d => text(d, 10) && /^\d{4}-\d{2}-\d{2}$/.test(d) &&
                Number.isFinite(Date.parse(d)) && new Date(d).toISOString().slice(0, 10) === d;
            const optional = (value, validate) => value == null || validate(value);
            const flags = stage => range(stage, 0, 5);
            const strings = (value, count, max) => list(value, x => text(x, max), count);
            const attempt = a => object(a) && flags(a.Stage) && date(a.Date) && range(a.Score, 0, 100) &&
                strings(a.Answers, 10, 100) && strings(a.WeakSkills, 10, 300) &&
                optional(a.Appeal, value => text(value, 500)) && optional(a.AppealResult, value => text(value, 10000)) &&
                optional(a.Rubric, rubric => list(rubric, item => object(item) && text(item.Skill, 300) &&
                    text(item.Answer, 100) && text(item.Feedback, 2000), 10) && rubric.length === a.Answers.length);
            const session = log => object(log) && flags(log.Stage) && date(log.Date) && typeof log.Completed === 'boolean' &&
                range(log.Seconds, 0, 86400) && range(log.Help, 0, 1000000) && optional(log.LessonPosition, value => range(value, 0, 1000)) &&
                optional(log.LessonResumeIndex, value => range(value, 0, 2147483646));
            const guided = answer => object(answer) && text(answer.Draft, 16000) && strings(answer.Choices, 100, 10) &&
                typeof answer.Checked === 'boolean';
            const topic = t => object(t) && flags(t.Stage) && typeof t.Mastered === 'boolean' && typeof t.Open === 'boolean' &&
                strings(t.Draft, 10, 100) && strings(t.WeakSkills, 10, 300) &&
                range(t.PracticeTries, 0, 1000000) && range(t.Help, 0, 1000000) && range(t.HintLevel, 0, 5) &&
                range(t.ReviewStep, 0, 3) && optional(t.ReviewOn, date) && optional(t.ActiveOn, date) &&
                optional(t.LessonPosition, value => range(value, 0, 1000)) &&
                optional(t.LessonResumeIndex, value => range(value, 0, 2147483646)) && optional(t.GuidedResponses, value => map(value, guided, 1000)) &&
                optional(t.ActiveSince, value => text(value, 40) && Number.isFinite(Date.parse(value))) &&
                optional(t.PracticeVariation, value => range(value, 12, 68)) &&
                list(t.Attempts, attempt, 100000) && list(t.Sessions, session, 100000);
            const options = cfg => object(cfg) && strings(cfg.Paths, 30, 100) && budget(cfg.DailyMinutes) &&
                map(cfg.WeekdayMinutes, budget, 7) && optional(cfg.GrowthLimit, budget) && typeof cfg.Suggestions === 'boolean' &&
                text(cfg.Goal, 250) && text(cfg.LongTermGoal, 250);
            const days = (value, check) => map(value, check, 100000) && Object.keys(value).every(date);
            if (!object(study) || !optional(study.Settings, options) || !optional(study.SuggestAfter, date) ||
                !map(study.Topics, topic) || !days(study.Overrides, budget) || !days(study.Days, d => object(d) &&
                    budget(d.PlannedMinutes) && strings(d.Planned, 1000, 300) && optional(d.Feeling, value => range(value, 0, 3)))) invalid();
        }
        const game = g => object(g) && list(g.History, integer) && map(g.Marks, integer) && list(g.Trials, row => list(row, integer)) &&
            (g.QuestionTarget === undefined || g.QuestionTarget === null || (integer(g.QuestionTarget) && g.QuestionTarget >= 0)) &&
            (g.GroupCardOrder === undefined || list(g.GroupCardOrder, integer)) &&
            list(g.Undo, row => list(row, x => text(x, 300))) && list(g.PathUndo, row => list(row, integer)) && integer(g.Found) && integer(g.Removed);
        if (!map(s.Entries, e => object(e) && (e.ContentVersion === undefined || (integer(e.ContentVersion) && e.ContentVersion >= 0)) &&
            (e.Step === undefined || integer(e.Step)) && (e.GameState === undefined || game(e.GameState)) && text(e.Draft, 16000) && text(e.FullAnswer) && text(e.Feedback) && text(e.Source, 300) &&
            list(e.Answers, x => text(x, 300)) && ['Complete', 'NeedsReview', 'FeedbackError'].every(key => typeof e[key] === 'boolean'))) invalid();
        return backup;
    }
    async function exportBackup() {
        const json = await snapshot();
        if (window.ILearnAndroid) { window.ILearnAndroid.saveBackup(json); return; }
        const url = URL.createObjectURL(new Blob([json], { type: 'application/json' }));
        const link = document.createElement('a');
        link.href = url; link.download = 'ILearn-backup.json'; link.click();
        setTimeout(() => URL.revokeObjectURL(url), 10000);
    }
    async function restoreBackup(json) {
        const backup = validateBackup(json);
        await transaction('readwrite', store => {
            const request = store.get('progress');
            request.onsuccess = () => {
                backup.Progress.Revision = (request.result ? JSON.parse(request.result).Revision : 0) + 1;
                store.put(JSON.stringify(backup.Profile), 'profile');
                store.put(JSON.stringify(backup.Progress), 'progress');
            };
        });
    }
    const apiKey = () => window.ILearnAndroid ? window.ILearnAndroid.getApiKey() : sessionStorage.getItem('ilearn-api-key') || '';
    function setApiKey(value) {
        value = (value || '').trim();
        if (value && (/[\r\n\0]/.test(value) || value.length < 8 || value.length > 512)) throw new Error('کلید API معتبر نیست.');
        if (window.ILearnAndroid) {
            if (!window.ILearnAndroid.setApiKey(value)) throw new Error('کلید در دستگاه ذخیره نشد؛ دوباره امتحان کن.');
        } else if (value) sessionStorage.setItem('ilearn-api-key', value);
        else sessionStorage.removeItem('ilearn-api-key');
    }
    return {
        read, write, readCurriculum, writeCurriculum, fetchCurriculum, showCurriculumError,
        readChat, appendChat, listChatThreads, getChatThread, createChatThread, renameChatThread, deleteChatThread, readThreadTurns, appendThreadTurn,
        saveProgress, exportBackup, restoreBackup, apiKey, setApiKey, hasApiKey: () => !!apiKey(), validateBackup: json => { validateBackup(json); }
    };
})();
