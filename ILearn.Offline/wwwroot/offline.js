document.getElementById('offline-reload')?.addEventListener('click', () => location.reload());
window.ilearnOffline = (() => {
    let database;
    const open = () => database ||= new Promise((resolve, reject) => {
        const request = indexedDB.open('ILearnOffline', 5);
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
            if (event.oldVersion < 5) {
                if (!db.objectStoreNames.contains('labProgress')) {
                    const labs = db.createObjectStore('labProgress', { keyPath: 'LabId' });
                    labs.createIndex('byChapter', 'ChapterId');
                }
                if (!db.objectStoreNames.contains('assessmentAttempts')) {
                    const attempts = db.createObjectStore('assessmentAttempts', { keyPath: 'Id' });
                    attempts.createIndex('byChapter', 'ChapterId');
                }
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
    const compareAttemptsByCreatedAt = (a, b) => {
        const ta = Date.parse(a?.CreatedAt || ''), tb = Date.parse(b?.CreatedAt || '');
        const va = Number.isFinite(ta) ? ta : 0, vb = Number.isFinite(tb) ? tb : 0;
        return (va - vb) || String(a?.Id || '').localeCompare(String(b?.Id || ''));
    };
    const loadProgressWithStores = () => transaction('readonly', (_, done, _abort, tx) => {
        const stateReq = tx.objectStore('state').get('progress');
        const labsReq = tx.objectStore('labProgress').getAll();
        const attemptsReq = tx.objectStore('assessmentAttempts').getAll();
        let pending = 3;
        const finish = () => {
            if (--pending !== 0) return;
            const attempts = (attemptsReq.result || []).sort(compareAttemptsByCreatedAt);
            done(JSON.stringify({
                ProgressJson: stateReq.result ?? null,
                Labs: labsReq.result || [],
                Attempts: attempts
            }));
        };
        stateReq.onsuccess = labsReq.onsuccess = attemptsReq.onsuccess = finish;
    }, ['state', 'labProgress', 'assessmentAttempts']);
    const saveProgressWithStores = (json, labsJson, attemptsJson) => transaction('readwrite', (_, done, abort, tx) => {
        const stateStore = tx.objectStore('state');
        const labStore = tx.objectStore('labProgress');
        const attemptStore = tx.objectStore('assessmentAttempts');
        let progress, labs, attempts;
        try {
            progress = JSON.parse(json);
            labs = JSON.parse(labsJson || '[]');
            attempts = JSON.parse(attemptsJson || '[]');
        } catch {
            abort('دادهٔ ذخیره نامعتبر است.');
            return;
        }
        const request = stateStore.get('progress');
        request.onsuccess = () => {
            let current;
            try { current = request.result ? JSON.parse(request.result) : { Revision: 0 }; }
            catch {
                abort('سیو ذخیره‌شدهٔ مرورگر آسیب دیده است؛ برای بازیابی از بخش پشتیبان استفاده کن.');
                return;
            }
            const currentRevision = Number.isSafeInteger(current?.Revision) && current.Revision >= 0 ? current.Revision : 0;
            if (progress.Revision !== currentRevision) {
                abort('سیو در صفحهٔ دیگری تغییر کرده؛ این صفحه را دوباره باز کن. نوشتهٔ ذخیره‌نشده را اول کپی کن.');
                return;
            }
            progress.Revision++;
            stateStore.put(JSON.stringify(progress), 'progress');
            const seenLabs = new Set();
            for (const lp of labs) {
                if (lp && typeof lp.LabId === 'string' && lp.LabId && !seenLabs.has(lp.LabId)) {
                    seenLabs.add(lp.LabId);
                    labStore.put(lp);
                }
            }
            const existingAttemptsReq = attemptStore.getAllKeys();
            existingAttemptsReq.onsuccess = () => {
                const existingIds = new Set(existingAttemptsReq.result || []);
                for (const att of attempts) {
                    if (att && typeof att.Id === 'string' && att.Id && !existingIds.has(att.Id)) {
                        existingIds.add(att.Id);
                        attemptStore.add(att);
                    }
                }
                done(progress.Revision);
            };
        };
    }, ['state', 'labProgress', 'assessmentAttempts']);
    const snapshot = () => transaction('readonly', (_, done, abort, tx) => {
        const stateStore = tx.objectStore('state');
        const labStore = tx.objectStore('labProgress');
        const attemptStore = tx.objectStore('assessmentAttempts');
        const profileReq = stateStore.get('profile');
        const progressReq = stateStore.get('progress');
        const labsReq = labStore.getAll();
        const attemptsReq = attemptStore.getAll();
        let pending = 4;
        const finish = () => {
            if (--pending !== 0) return;
            let prog, prof;
            try {
                prog = progressReq.result ? JSON.parse(progressReq.result) : { Version: 3, Revision: 0, Study: {} };
                prof = profileReq.result ? JSON.parse(profileReq.result) : { Id: '11111111-1111-4111-8111-111111111111', Name: 'بازیکن', Avatar: 'avatar-01', Stamp: '' };
            } catch {
                abort('سیو ذخیره‌شدهٔ مرورگر آسیب دیده است؛ پشتیبان‌گیری ممکن نیست.');
                return;
            }
            prog.Version = Math.max(prog.Version || 2, 3);
            prog.Study = { Topics: {}, Overrides: {}, Days: {}, ...(prog.Study || {}) };
            const labList = labsReq.result || [];
            if (labList.length > 0) prog.Study.LabProgress = Object.fromEntries(labList.map(x => [x.LabId, x]));
            const attemptList = (attemptsReq.result || []).sort(compareAttemptsByCreatedAt);
            if (attemptList.length > 0) prog.Study.AssessmentAttempts = attemptList;
            done(JSON.stringify({
                Format: 'ILearn.Offline', Version: 1,
                Profile: prof,
                Progress: prog
            }));
        };
        profileReq.onsuccess = progressReq.onsuccess = labsReq.onsuccess = attemptsReq.onsuccess = finish;
    }, ['state', 'labProgress', 'assessmentAttempts']);
    function validateBackup(json) {
        const invalid = () => { throw new Error('فایل پشتیبان معتبر ILearn نیست؛ سیو قبلی تغییر نکرد.'); };
        if (typeof json !== 'string' || json.length > 32 * 1024 * 1024) invalid();
        let backup;
        try { backup = JSON.parse(json); } catch { invalid(); }
        const object = x => x && typeof x === 'object' && !Array.isArray(x);
        const text = (x, max = 100000) => typeof x === 'string' && x.length <= max;
        const integer = x => Number.isSafeInteger(x) && Math.abs(x) <= 2147483647;
        const list = (x, test, max = 2000) => Array.isArray(x) && x.length <= max && x.every(test);
        const map = (x, test, max = 5000) => object(x) && Object.keys(x).length <= max && Object.entries(x).every(([key, value]) => text(key, 300) && test(value, key));
        const uuid = x => typeof x === 'string' && /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(x);
        const isoDateTime = x => text(x, 40) && Number.isFinite(Date.parse(x));
        if (!object(backup) || backup.Format !== 'ILearn.Offline' || (backup.Version !== 1 && backup.Version !== 2)) invalid();
        const p = backup.Profile, s = backup.Progress;
        if (!object(p) || !text(p.Name, 50) || !p.Name.trim() || !/^avatar-(0[1-9]|[1-3][0-9]|4[0-8])$/.test(p.Avatar) ||
            !uuid(p.Id) || !text(p.Stamp)) invalid();
        if (!object(s) || (s.Version !== 1 && s.Version !== 2 && s.Version !== 3) || !Number.isSafeInteger(s.Revision) || s.Revision < 0) invalid();
        if (s.Study !== undefined) {
            const study = s.Study;
            const range = (n, min, max) => integer(n) && n >= min && n <= max;
            const budget = n => range(n, 0, 1440);
            const date = d => text(d, 10) && /^\d{4}-\d{2}-\d{2}$/.test(d) &&
                Number.isFinite(Date.parse(d)) && new Date(d).toISOString().slice(0, 10) === d;
            const optional = (value, validate) => value == null || validate(value);
            const added = (value, validate) => value === undefined || validate(value);
            const flags = stage => range(stage, 0, 6);
            const strings = (value, count, max) => list(value, x => text(x, max), count);
            const attempt = a => object(a) && flags(a.Stage) && date(a.Date) && range(a.Score, 0, 100) &&
                strings(a.Answers, 10, 16000) && strings(a.WeakSkills, 10, 300) &&
                optional(a.Appeal, value => text(value, 500)) && optional(a.AppealResult, value => text(value, 10000)) &&
                optional(a.PassThreshold, value => range(value, 50, 100)) &&
                optional(a.Rubric, rubric => list(rubric, item => object(item) && text(item.Skill, 300) &&
                    text(item.Answer, 16000) && text(item.Feedback, 2000) &&
                    optional(item.Reference, value => text(value, 10000)) &&
                    optional(item.Kind, value => text(value, 100)) &&
                    optional(item.AcceptedAnswers, value => strings(value, 100, 10000)) &&
                    optional(item.Mode, value => text(value, 100)), 10) && rubric.length === a.Answers.length);
            const session = log => object(log) && flags(log.Stage) && date(log.Date) && typeof log.Completed === 'boolean' &&
                range(log.Seconds, 0, 86400) && range(log.Help, 0, 1000000) && optional(log.LessonPosition, value => range(value, 0, 1000)) &&
                optional(log.LessonResumeIndex, value => range(value, 0, 2147483646)) &&
                added(log.CreditedMinutes, value => range(value, 0, 1440)) &&
                optional(log.LabId, value => text(value, 120));
            const guided = answer => object(answer) && text(answer.Draft, 16000) && strings(answer.Choices, 100, 10) &&
                typeof answer.Checked === 'boolean' && added(answer.ContentVersion, value => integer(value) && value >= 0);
            const interview = record => object(record) && date(record.Date) && text(record.MainAnswer, 16000) &&
                strings(record.FollowUpAnswers, 20, 6000) && range(record.Score, 0, 100) && typeof record.Passed === 'boolean' &&
                text(record.EvaluationMode, 100) && text(record.Summary) && strings(record.MetCriteria, 100, 10000) &&
                strings(record.MissedCriteria, 100, 10000) && strings(record.DetectedRedFlags, 100, 10000) &&
                text(record.NextHint) && added(record.ScenarioIndex, value => integer(value) && value >= 0);
            const labStatuses = new Set(['NotStarted', 'InProgress', 'Completed', 'Skipped']);
            const labProg = (lp, mapKey) => object(lp) && text(lp.ChapterId, 50) && lp.ChapterId.trim().length > 0 &&
                text(lp.LabId, 120) && lp.LabId.trim().length > 0 && (!mapKey || lp.LabId === mapKey) &&
                added(lp.Status, v => typeof v === 'string' && labStatuses.has(v)) &&
                added(lp.CurrentStep, v => range(v, 0, 6)) && added(lp.PredictAnswer, v => text(v, 16000)) &&
                added(lp.CompletedCheckpoints, v => strings(v, 50, 200)) && added(lp.SpentSeconds, v => range(v, 0, 2147483647)) &&
                added(lp.RemainingEstimatedMinutes, v => range(v, 0, 240)) && added(lp.ReadmeLogDraft, v => text(v, 16000)) &&
                optional(lp.StartedAt, isoDateTime) && optional(lp.CompletedAt, isoDateTime) &&
                added(lp.UpdatedAt, isoDateTime);
            const attemptModes = new Set(['Official', 'Review', 'TestOut', 'BlindMock', 'Practice']);
            const evalModes = new Set(['offline-rubric', 'ai']);
            const assessAttempt = aa => object(aa) && uuid(aa.Id) && text(aa.ChapterId, 50) && aa.ChapterId.trim().length > 0 &&
                integer(aa.ScenarioOrder) && aa.ScenarioOrder >= 0 &&
                typeof aa.AttemptMode === 'string' && attemptModes.has(aa.AttemptMode) &&
                typeof aa.EvaluationMode === 'string' && evalModes.has(aa.EvaluationMode) &&
                text(aa.MainAnswer, 16000) && strings(aa.FollowUpAnswers, 20, 6000) &&
                added(aa.CheckedRubricIndices, v => list(v, x => integer(x) && x >= 0, 100)) &&
                added(aa.TriggeredRedFlagIndices, v => list(v, x => integer(x) && x >= 0, 100)) &&
                range(aa.Score, 0, 100) && range(aa.PassThreshold, 50, 100) && typeof aa.Passed === 'boolean' &&
                added(aa.MissedCriteria, v => strings(v, 100, 10000)) &&
                added(aa.RoutedLessonResumeIndices, v => list(v, x => integer(x) && x >= 0 && x <= 2147483646, 100)) &&
                added(aa.RoutedLabIds, v => strings(v, 100, 120)) &&
                isoDateTime(aa.CreatedAt) &&
                optional(aa.StudyDate, date);
            const topic = t => object(t) && flags(t.Stage) && typeof t.Mastered === 'boolean' && typeof t.Open === 'boolean' &&
                strings(t.Draft, 10, 400) && strings(t.WeakSkills, 100, 10000) &&
                added(t.DraftQuestionVersions, value => list(value, version => integer(version) && version >= 0, 10)) &&
                optional(t.PreferredMode, value => range(value, 0, 1)) &&
                added(t.WeakReviewStep, value => range(value, 0, 3)) &&
                added(t.WeakReviewPending, value => typeof value === 'boolean') &&
                added(t.EverMastered, value => typeof value === 'boolean') &&
                added(t.Skipped, value => typeof value === 'boolean') &&
                added(t.BriefingCompleted, value => typeof value === 'boolean') &&
                added(t.SkippedBriefing, value => typeof value === 'boolean') &&
                added(t.SkippedLessonResumeIndices, value => list(value, idx => integer(idx) && idx >= 0, 100)) &&
                added(t.SkippedLabIds, value => strings(value, 100, 120)) &&
                added(t.RemedialLessonResumeIndices, value => list(value, idx => integer(idx) && idx >= 0, 100)) &&
                added(t.RemedialLabIds, value => strings(value, 100, 120)) &&
                added(t.RemedialReturnToInterview, value => typeof value === 'boolean') &&
                optional(t.ActiveLabId, value => text(value, 120)) &&
                added(t.InterviewAttempts, value => list(value, interview, 100000)) &&
                range(t.PracticeTries, 0, 1000000) && range(t.Help, 0, 1000000) && range(t.HintLevel, 0, 5) &&
                range(t.ReviewStep, 0, 1000) && optional(t.ReviewOn, date) && optional(t.ActiveOn, date) &&
                optional(t.LessonPosition, value => range(value, 0, 1000)) &&
                optional(t.LessonResumeIndex, value => range(value, 0, 2147483646)) && added(t.GuidedResponses, value => map(value, guided, 1000)) &&
                added(t.AlternateGuidedPractice, value => typeof value === 'boolean') &&
                optional(t.ActiveSince, isoDateTime) &&
                optional(t.PracticeVariation, value => range(value, 12, 68)) &&
                list(t.Attempts, attempt, 100000) && list(t.Sessions, session, 100000);
            const options = cfg => object(cfg) && strings(cfg.Paths, 30, 100) && budget(cfg.DailyMinutes) &&
                map(cfg.WeekdayMinutes, budget, 7) && optional(cfg.GrowthLimit, budget) && typeof cfg.Suggestions === 'boolean' &&
                added(cfg.EmergencyMinutes, budget) && added(cfg.PassThresholdPercent, value => range(value, 50, 100)) &&
                text(cfg.Goal, 250) && text(cfg.LongTermGoal, 250);
            const days = (value, check) => map(value, check, 100000) && Object.keys(value).every(date);
            const placement = p => object(p) && date(p.Date) && range(p.Score, 0, 100) &&
                integer(p.TotalCount) && p.TotalCount >= 0 && range(p.CorrectCount, 0, p.TotalCount) &&
                typeof p.NeedsFoundationPrimer === 'boolean' && strings(p.RecommendedReviewTopics, 1000, 300) &&
                strings(p.RecommendedNewTopics, 1000, 300) && added(p.SkippedAsBeginner, value => typeof value === 'boolean') &&
                added(p.UnknownCount, value => range(value, 0, p.TotalCount - p.CorrectCount));
            const extra = e => object(e) && text(e.Key, 300) && text(e.Kind, 100) && text(e.TopicId, 300) &&
                text(e.Title) && integer(e.Xp) && e.Xp >= 0;
            if (!object(study) || !optional(study.Settings, options) || !optional(study.SuggestAfter, date) ||
                !map(study.Topics, topic) || !added(study.CoursePlacements, value => map(value, placement)) ||
                !added(study.LabProgress, value => map(value, labProg, 5000)) ||
                !added(study.AssessmentAttempts, value => list(value, assessAttempt, 50000)) ||
                !days(study.Overrides, budget) || !days(study.Days, d => object(d) &&
                    budget(d.PlannedMinutes) && strings(d.Planned, 1000, 300) && optional(d.Feeling, value => range(value, 0, 3)) &&
                    optional(d.EmergencyMinutes, budget) && added(d.EmergencyMode, value => typeof value === 'boolean') &&
                    added(d.Completed, value => typeof value === 'boolean') && added(d.ExtraPractices, value => list(value, extra)))) invalid();
        }
        return backup;
    }
    async function exportBackup() {
        const json = await snapshot();
        const file = new Blob([json], { type: 'application/json' });
        if (file.size > 32 * 1024 * 1024) return false;
        if (window.ILearnAndroid) window.ILearnAndroid.saveBackup(json);
        else {
            const url = URL.createObjectURL(file);
            const link = document.createElement('a');
            link.href = url; link.download = 'ILearn-backup.json'; link.click();
            setTimeout(() => URL.revokeObjectURL(url), 10000);
        }
        return true;
    }
    async function restoreBackup(json) {
        const backup = validateBackup(json);
        const restoredLabs = Object.values(backup.Progress?.Study?.LabProgress || {});
        const restoredAttempts = Array.isArray(backup.Progress?.Study?.AssessmentAttempts) ? backup.Progress.Study.AssessmentAttempts : [];
        if (backup.Progress?.Study) {
            delete backup.Progress.Study.LabProgress;
            delete backup.Progress.Study.AssessmentAttempts;
        }
        await transaction('readwrite', (_, _done, _abort, tx) => {
            const store = tx.objectStore('state');
            const labStore = tx.objectStore('labProgress');
            const attemptStore = tx.objectStore('assessmentAttempts');
            const request = store.get('progress');
            request.onsuccess = () => {
                let revision;
                try { revision = JSON.parse(request.result)?.Revision; }
                catch (error) { if (!(error instanceof SyntaxError)) throw error; }
                // A confirmed restore also needs to work when the existing save is unreadable.
                const previousRevision = Number.isSafeInteger(revision) && revision >= 0 ? revision : backup.Progress.Revision;
                backup.Progress.Revision = previousRevision < Number.MAX_SAFE_INTEGER ? previousRevision + 1 : 1;
                store.put(JSON.stringify(backup.Profile), 'profile');
                store.put(JSON.stringify(backup.Progress), 'progress');
                labStore.clear();
                const seenLabs = new Set();
                for (const lp of restoredLabs) {
                    if (lp && lp.LabId && !seenLabs.has(lp.LabId)) {
                        seenLabs.add(lp.LabId);
                        labStore.put({
                            ChapterId: lp.ChapterId || '',
                            LabId: lp.LabId,
                            Status: lp.Status || 'NotStarted',
                            CurrentStep: lp.CurrentStep ?? 0,
                            PredictAnswer: lp.PredictAnswer ?? '',
                            CompletedCheckpoints: Array.isArray(lp.CompletedCheckpoints) ? lp.CompletedCheckpoints : [],
                            SpentSeconds: lp.SpentSeconds ?? 0,
                            RemainingEstimatedMinutes: lp.RemainingEstimatedMinutes ?? 0,
                            ReadmeLogDraft: lp.ReadmeLogDraft ?? '',
                            StartedAt: lp.StartedAt ?? null,
                            CompletedAt: lp.CompletedAt ?? null,
                            UpdatedAt: lp.UpdatedAt || new Date().toISOString(),
                            CompletedOnce: Boolean(lp.CompletedOnce || lp.Status === 'Completed')
                        });
                    }
                }
                attemptStore.clear();
                const seenAttempts = new Set();
                for (const att of restoredAttempts) {
                    if (att && att.Id && !seenAttempts.has(att.Id)) {
                        seenAttempts.add(att.Id);
                        attemptStore.put({
                            ...att,
                            ChapterId: att.ChapterId || '',
                            MainAnswer: att.MainAnswer ?? '',
                            FollowUpAnswers: Array.isArray(att.FollowUpAnswers) ? att.FollowUpAnswers : [],
                            CheckedRubricIndices: Array.isArray(att.CheckedRubricIndices) ? att.CheckedRubricIndices : [],
                            TriggeredRedFlagIndices: Array.isArray(att.TriggeredRedFlagIndices) ? att.TriggeredRedFlagIndices : [],
                            MissedCriteria: Array.isArray(att.MissedCriteria) ? att.MissedCriteria : [],
                            RoutedLessonResumeIndices: Array.isArray(att.RoutedLessonResumeIndices) ? att.RoutedLessonResumeIndices : [],
                            RoutedLabIds: Array.isArray(att.RoutedLabIds) ? att.RoutedLabIds : []
                        });
                    }
                }
            };
        }, ['state', 'labProgress', 'assessmentAttempts']);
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

    function handleAndroidBack() {
        const dialogs = document.querySelectorAll('dialog[open]');
        const openDialog = dialogs.length > 0 ? dialogs[dialogs.length - 1] : null;
        const menu = document.querySelector('.sidebar-toggle[aria-expanded="true"]');
        if (openDialog) {
            const ev = new Event('cancel', { cancelable: true });
            if (openDialog.dispatchEvent(ev)) openDialog.close();
        }
        else if (menu) menu.click();
        else if (history.length > 1) history.back();
        else return false;
        return true;
    }
    return {
        read, write, readCurriculum, writeCurriculum, fetchCurriculum, showCurriculumError,
        isAndroid: () => !!window.ILearnAndroid, handleAndroidBack,
        listChatThreads, getChatThread, createChatThread, renameChatThread, deleteChatThread, readThreadTurns, appendThreadTurn,
        loadProgressWithStores, saveProgressWithStores,
        exportBackup, restoreBackup, apiKey, setApiKey, hasApiKey: () => !!apiKey(), validateBackup: json => { validateBackup(json); }
    };
})();
