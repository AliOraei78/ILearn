// Compile the authored workshop code and test it against real HTTP contracts.
const { legacyFile } = require('./curriculum-fixture.cjs');
const assert = require('node:assert/strict');
const { execFileSync, spawn } = require('node:child_process');
const { once } = require('node:events');
const { createServer } = require('node:http');
const { randomUUID } = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');

const lessons = require(legacyFile('rest-api.json'));
const artifacts = path.resolve(__dirname, '../artifacts');

async function startServer(project, env, entry = 'bin/Debug/net10.0/LibraryApi.dll') {
    const host = path.join(__dirname, '../.tools/dotnet/dotnet.exe');
    const child = spawn(fs.existsSync(host) ? host : 'dotnet', [entry, '--urls', 'http://127.0.0.1:0'], {
        cwd: project, windowsHide: true, env
    });
    let log = '';
    try {
        const base = await new Promise((resolve, reject) => {
            const timer = setTimeout(() => reject(new Error('Sample did not start: ' + log)), 10000);
            child.once('error', error => { clearTimeout(timer); reject(error); });
            child.once('close', code => { clearTimeout(timer); reject(new Error(`Sample exited (${code}): ${log}`)); });
            child.stderr.on('data', chunk => log += chunk);
            child.stdout.on('data', chunk => {
                log += chunk;
                const address = /Now listening on: (http:\/\/127\.0\.0\.1:\d+)/.exec(log);
                if (address) { clearTimeout(timer); resolve(address[1]); }
            });
        });
        return { child, base, log: () => log };
    } catch (error) {
        child.kill();
        throw error;
    }
}

function post(body, headers) {
    return { method: 'POST', headers: { 'content-type': 'application/json', ...headers }, body };
}

function bearer(token) {
    return { headers: { authorization: `Bearer ${token}` } };
}

async function waitForLog(log, pattern) {
    const deadline = Date.now() + 3000;
    while (!pattern.test(log()) && Date.now() < deadline)
        await new Promise(resolve => setTimeout(resolve, 25));
    assert.match(log(), pattern);
}

async function stopServer(child) {
    if (child.exitCode !== null || child.signalCode !== null) return;
    const stopped = once(child, 'exit');
    child.kill();
    await stopped;
}

const checks = {
    async API006(request) {
        assert.deepEqual(await (await request('/books/7', 200)).json(), { id: 7, title: 'Sea', available: true });
        await request('/books/99', 404);
        await request('/books/sea', 404);
        await request('/books?limit=0', 400);
        await request('/books?limit=51', 400);
        await request('/books?available=bad', 400);
        const books = await (await request('/books?available=true&limit=2', 200)).json();
        assert.deepEqual(books.map(book => book.id), [7, 9]);
    },
    async API007(request, log) {
        assert.deepEqual(await (await request('/books', 200)).json(), []);
        assert.equal(await (await request('/maintenance', 503)).text(), '');
        assert.match(log(), /Status: 200/);
        assert.match(log(), /Status: 503/);
    },
    async API008(request) {
        assert.deepEqual(await (await request('/books/search', 200)).json(), []);
        assert.deepEqual(await (await request('/books/7', 200)).json(), { id: 7 });
        await request('/books/0', 400);
        await request('/books/sea', 404);
        assert.equal(await (await request('/sample-link', 200)).text(), '/books/7');
    },
    async API009(request) {
        assert.deepEqual(await (await request('/books/7', 200)).json(), { id: 7, title: 'Sea' });
        await request('/books/9', 404);
        await request('/books/sea', 404);
    },
    async API010(request) {
        assert.deepEqual(await (await request('/catalog/books/7', 200)).json(), { id: 7, title: 'Sea' });
        await request('/catalog/books/9', 404);
        await request('/catalog/books/0', 400);
        await request('/catalog/books/-1', 400);
    },
    async API011(request) {
        const target = '/books/7/preview';
        assert.deepEqual(await (await request(target, 200, post('{"title":"Sea"}', { 'X-Library-Branch': 'north' }))).json(),
            { id: 7, title: 'Sea', branch: 'north' });
        assert.deepEqual(await (await request(target + '?branch=south', 200, post('{"title":"Sea"}'))).json(),
            { id: 7, title: 'Sea', branch: 'main' });
        await request(target, 400, post('{"title":"Sea'));
        await request(target, 400, post('[]'));
        await request(target, 415, post('{"title":"Sea"}', { 'content-type': 'text/plain' }));
    },
    async API012(request) {
        const target = '/books/preview';
        const expected = { book_id: 7, title: 'Sea' };
        assert.deepEqual(await (await request(target, 200, post('{"title":"Sea"}'))).json(), expected);
        assert.deepEqual(await (await request(target, 200, post('{"title":"Sea","id":99,"internalNote":"Private"}'))).json(), expected);
    },
    async API013(request) {
        const preview = (copies, title = 'Sea', status = 400) =>
            request('/books/preview', status, post(JSON.stringify({ title, copies })));
        for (const copies of [0, 9]) {
            const error = await (await preview(copies)).json();
            assert.ok(Object.keys(error.errors).some(key => key.toLowerCase() === 'copies'));
        }
        for (const title of ['   ', 'x'.repeat(81)]) {
            const error = await (await preview(4, title)).json();
            assert.ok(Object.keys(error.errors).some(key => key.toLowerCase() === 'title'));
        }
        assert.deepEqual(await (await preview(5, 'Sea', 409)).json(), { code: 'shelf_capacity' });
        assert.deepEqual(await (await preview(2, 'Sea', 200)).json(), { title: 'Sea', copies: 2 });
        assert.deepEqual(await (await preview(4, 'Sea', 200)).json(), { title: 'Sea', copies: 4 });
    },
    async API014(request) {
        const init = { headers: { accept: 'application/json' } };
        const missing = await request('/books/99', 404, init);
        assert.match(missing.headers.get('content-type'), /^application\/problem\+json/);
        const bookProblem = await missing.json();
        assert.equal(bookProblem.status, 404);
        assert.equal(bookProblem.type, 'https://library.example/problems/book-missing');
        const routeProblem = await (await request('/missing', 404, init)).json();
        assert.equal(routeProblem.status, 404);
        assert.notEqual(routeProblem.type, bookProblem.type);
        const failure = await request('/diagnostic-sample', 500, init);
        assert.match(failure.headers.get('content-type'), /^application\/problem\+json/);
        const body = await failure.text();
        const problem = JSON.parse(body);
        assert.equal(problem.status, 500);
        assert.ok(problem.traceId);
        assert.doesNotMatch(body, /Example internal exception|InvalidOperationException/);
    },
    async API015(request) {
        const create = title => request('/books', 201, post(JSON.stringify({ title })));
        await request('/books', 400, post('{"title":" "}'));
        await request('/books/99', 404);
        const responses = await Promise.all([create('Sea'), create('River')]);
        const books = [];
        for (const response of responses) {
            const book = await response.json();
            books.push(book);
            const location = new URL(response.headers.get('location'), response.url);
            assert.equal(location.origin, new URL(response.url).origin);
            assert.equal(location.pathname, '/books/' + book.id);
            assert.deepEqual(await (await request(location.pathname, 200)).json(), book);
        }
        assert.deepEqual(books.map(book => book.id).sort((a, b) => a - b), [7, 8]);
        assert.deepEqual(books.map(book => book.title), ['Sea', 'River']);
    },
    async API016(request) {
        const target = '/books/7';
        await request(target, 400, { ...post('{"title":"River"}'), method: 'PUT' });
        await request(target, 204, { ...post('{"title":"River","available":false}'), method: 'PUT' });
        await request(target, 400, { ...post('{"title":""}'), method: 'PATCH' });
        await request(target, 204, { ...post('{"title":"Forest"}'), method: 'PATCH' });
        assert.deepEqual(await (await request(target, 200)).json(), { id: 7, title: 'Forest', available: false });
        await request('/books/99', 404, { method: 'DELETE' });
        assert.equal(await (await request(target, 204, { method: 'DELETE' })).text(), '');
        await request(target, 404, { method: 'DELETE' });
        await request(target, 404);
    },
    async API017(request) {
        const page = async (query, ids, cursor) => {
            const data = await (await request('/books?' + query, 200)).json();
            assert.deepEqual(data.items.map(book => book.id), ids);
            assert.equal(data.nextAfter, cursor);
        };
        await page('available=true', [7, 9], 9);
        await page('available=true&after=9', [11], null);
        await page('available=true&after=11', [], null);
        await page('available=false', [8], null);
        await request('/books?limit=0', 400);
        await request('/books?limit=51', 400);
        await request('/books?after=-1', 400);
    },
    async API018(request) {
        const target = '/books/7';
        const initial = await request(target, 200);
        assert.deepEqual(await initial.json(), { id: 7, title: 'Sea' });
        const first = initial.headers.get('etag');
        assert.equal(first, '"v1"');
        const conditional = await request(target, 304, { headers: { 'If-None-Match': '"other", W/' + first } });
        assert.equal(conditional.headers.get('etag'), first);
        assert.equal(await conditional.text(), '');
        const put = (title, status, tag) => request(target, status, {
            ...post(JSON.stringify({ title }), tag === undefined ? {} : { 'If-Match': tag }), method: 'PUT'
        });
        await put('River', 428);
        await put('River', 412, 'W/' + first);
        await put('River', 204, first);
        await put('Forest', 412, first);
        const updated = await request(target, 200, { headers: { 'If-None-Match': first } });
        assert.deepEqual(await updated.json(), { id: 7, title: 'River' });
        const second = updated.headers.get('etag');
        assert.notEqual(second, first);
        const race = await Promise.all([put('Forest', undefined, second), put('Ocean', undefined, second)]);
        assert.deepEqual(race.map(result => result.status).sort(), [204, 412]);
        const winner = race[0].status === 204 ? 'Forest' : 'Ocean';
        assert.deepEqual(await (await request(target, 200)).json(), { id: 7, title: winner });
    },
    async API019(request) {
        const first = await (await request('/books/preview', 200)).json();
        const second = await (await request('/books/preview', 200)).json();
        assert.match(first.direct, /^[a-f\d-]{36}$/i);
        assert.equal(first.direct, first.throughView);
        assert.equal(second.direct, second.throughView);
        assert.notEqual(first.direct, second.direct);
    },
    async API020(request, log) {
        assert.deepEqual(await (await request('/books/7', 200)).json(), { id: 7 });
        const cancellation = new AbortController();
        const pending = request('/books/8', undefined, { signal: cancellation.signal })
            .then(() => null, error => error);
        await waitForLog(log, /Reading book 8/);
        cancellation.abort();
        assert.equal((await pending)?.name, 'AbortError');
        await waitForLog(log, /Book read cancelled 8/);
        assert.doesNotMatch(log(), /Finished reading book 8/);
    },
    async API021(request, log, restart) {
        await request('/books', 400, post('{"title":" "}'));
        const created = await request('/books', 201, post('{"title":"Sea"}'));
        const book = await created.json();
        const target = new URL(created.headers.get('location'), created.url).pathname;
        assert.deepEqual(book, { id: 1, title: 'Sea' });
        assert.equal(target, '/books/1');
        await restart();
        assert.deepEqual(await (await request(target, 200)).json(), book);
        await request('/books/99', 404);
    },
    async API022(request) {
        const addPair = (first, second, status) =>
            request('/books/batch', status, post(JSON.stringify({ first, second })));
        const titles = async () => (await request('/books', 200)).json();
        await addPair('Sea', 'Sea', 409);
        assert.deepEqual(await titles(), []);
        await addPair('Sea', 'River', 204);
        assert.deepEqual(await titles(), ['Sea', 'River']);
        await addPair('Forest', 'River', 409);
        assert.deepEqual(await titles(), ['Sea', 'River']);
    },
    async API023(request, log) {
        const catalog = async () => (await request('/books', 200)).json();
        assert.deepEqual(await catalog(), [{ id: 7, title: 'Sea', available: true }, { id: 8, title: 'River', available: true }]);
        await waitForLog(log, /SELECT [^\r\n]*NOT EXISTS \(/);
        await request('/loans/99', 404, { method: 'POST' });
        const race = await Promise.all([request('/loans/7', undefined, { method: 'POST' }), request('/loans/7', undefined, { method: 'POST' })]);
        assert.deepEqual(race.map(response => response.status).sort(), [201, 409]);
        const created = race.find(response => response.status === 201);
        const loan = await created.json();
        const target = new URL(created.headers.get('location'), created.url).pathname;
        assert.deepEqual(await (await request(target, 200)).json(), loan);
        assert.equal(loan.bookId, 7);
        assert.deepEqual(await catalog(), [{ id: 7, title: 'Sea', available: false }, { id: 8, title: 'River', available: true }]);
    },
    async API024(request, log, restart, tokens) {
        const missing = await request('/me', 401);
        assert.match(missing.headers.get('www-authenticate'), /^Bearer/i);
        await request('/me', 401, bearer(tokens.expired));
        await request('/me', 401, bearer(tokens.otherAudience));
        assert.deepEqual(await (await request('/me', 200, bearer(tokens.reader))).json(), { subject: 'reader' });
    },
    async API025(request, log, restart, tokens) {
        await request('/loans/7', 401);
        await request('/loans/7', 403, bearer(tokens.reader));
        await request('/loans/7', 403, bearer(tokens.nonOwner));
        await request('/loans/99', 404, bearer(tokens.allowed));
        assert.deepEqual(await (await request('/loans/7', 200, bearer(tokens.allowed))).json(), { id: 7, bookId: 42 });
    },
    async API026(request) {
        const origin = 'http://localhost:5173';
        const preflight = source => request('/books/preview', 204, {
            method: 'OPTIONS',
            headers: {
                origin: source, 'access-control-request-method': 'POST',
                'access-control-request-headers': 'content-type,x-csrf-token'
            }
        });
        const allowed = await preflight(origin);
        assert.equal(allowed.headers.get('access-control-allow-origin'), origin);
        assert.equal(allowed.headers.get('access-control-allow-credentials'), 'true');
        assert.match(allowed.headers.get('access-control-allow-methods'), /POST/);
        assert.match(allowed.headers.get('access-control-allow-headers'), /X-CSRF-TOKEN/i);
        assert.equal((await preflight('http://localhost:5174')).headers.get('access-control-allow-origin'), null);
        const issued = await request('/csrf', 200, { headers: { origin } });
        const cookie = issued.headers.get('set-cookie').split(';', 1)[0];
        const token = (await issued.json()).token;
        assert.ok(token);
        const target = '/books/preview';
        const body = '{"title":"Sea"}';
        await request(target, 400, post(body, { origin, cookie }));
        await request(target, 400, post(body, { origin, 'X-CSRF-TOKEN': token }));
        const valid = await request(target, 200, post(body, { origin, cookie, 'X-CSRF-TOKEN': token }));
        assert.deepEqual(await valid.json(), { title: 'Sea' });
    },
    async API027(request) {
        await request('/books', 200);
        await request('/books', 200);
        const rejected = await request('/books', 429);
        assert.ok(Number(rejected.headers.get('retry-after')) > 0);
        const target = '/books/preview';
        await request(target, 200, post('{"title":"Sea"}'));
        await request(target, 400, post(JSON.stringify({ title: 'x'.repeat(81) })));
        await request(target, 413, post(JSON.stringify({ title: 'Sea', filler: 'x'.repeat(1024) })));
    },
    async API028(request, log) {
        assert.deepEqual(await (await request('/config-status', 200)).json(), { ready: true });
        assert.doesNotMatch(log(), /local-placeholder/);
    },
    async API029(request, log, restart) {
        const document = await (await request('/openapi/catalog.json', 200)).json();
        assert.match(document.openapi, /^3\.1\./);
        const operation = document.paths['/books/{id}'].get;
        assert.equal(operation.operationId, 'ReadCatalogBook');
        assert.equal(operation.summary, 'Read a book by ID');
        assert.ok(operation.parameters.some(p => p.name === 'id' && p.in === 'path' && p.required));
        assert.ok(operation.responses['200'].content['application/json'].schema);
        assert.ok(operation.responses['404']);
        assert.deepEqual(await (await request('/books/7', 200)).json(), { id: 7, title: 'Sea' });
        await request('/books/99', 404);
        await restart({ ASPNETCORE_ENVIRONMENT: 'Production', DOTNET_ENVIRONMENT: 'Production' });
        await request('/openapi/catalog.json', 404);
        await request('/books/7', 200);
    },
    async API030(request) {
        const v1 = await request('/v1/books/7', 200);
        assert.equal(v1.headers.get('deprecation'), '@1798761600');
        assert.equal(v1.headers.get('sunset'), 'Wed, 30 Jun 2027 00:00:00 GMT');
        assert.deepEqual(await v1.json(), { id: 7, title: 'Sea' });
        const v2 = await request('/v2/books/7', 200);
        assert.equal(v2.headers.get('deprecation'), null);
        assert.equal(v2.headers.get('sunset'), null);
        assert.deepEqual(await v2.json(), { id: 7, displayTitle: 'Sea', available: true });
    },
    async API031(request, log, restart, tokens, catalog) {
        assert.deepEqual(await (await request('/books/7', 200)).json(), { id: 7, title: 'Sea' });
        await request('/books/99', 404);
        await request('/books/9', 502);
        await request('/books/10', 502);
        await request('/books/11', 502);
        await request('/books/12', 502);
        await request('/books/8', 504);
        assert.deepEqual(Object.fromEntries(catalog.hits), {
            '/books/7': 2, '/books/99': 1, '/books/9': 1, '/books/10': 1, '/books/11': 1, '/books/12': 2, '/books/8': 1
        });
    },
    async API033(request) {
        const key = randomUUID();
        const submit = (title, status) => request('/imports', status,
            post(JSON.stringify({ title }), { 'Idempotency-Key': key }));
        await request('/imports', 400, post('{"title":"Sea"}'));
        const pair = await Promise.all([submit('Sea', 202), submit('Sea', 202)]);
        const target = '/imports/' + key;
        for (const receipt of pair) {
            assert.equal(receipt.headers.get('location'), target);
            assert.equal(receipt.headers.get('retry-after'), '1');
            assert.deepEqual(await receipt.json(), { id: key });
        }
        await submit('River', 409);
        await request('/imports/' + randomUUID(), 404);
        let state;
        const deadline = Date.now() + 3500;
        do {
            state = await (await request(target, 200)).json();
            if (state.status === 'completed') break;
            await new Promise(resolve => setTimeout(resolve, 50));
        } while (Date.now() < deadline);
        assert.deepEqual(state, { id: key, title: 'Sea', status: 'completed', runs: 1 });
        await submit('Sea', 202);
        assert.deepEqual(await (await request(target, 200)).json(), state);
    },
    async API034(request) {
        const branch = async name => (await request('/books?branch=' + name, 200)).json();
        assert.deepEqual(await branch('north'), { branch: 'north', render: 1 });
        assert.deepEqual(await branch('north'), { branch: 'north', render: 1 });
        assert.deepEqual(await branch('north'), { branch: 'north', render: 1 });
        assert.deepEqual(await branch('south'), { branch: 'south', render: 2 });
        assert.deepEqual(await branch('south'), { branch: 'south', render: 2 });
        await request('/demo/cache/reset', 204, { method: 'POST' });
        assert.deepEqual(await branch('north'), { branch: 'north', render: 3 });
        assert.deepEqual(await branch('south'), { branch: 'south', render: 4 });
    },
    async API035(request, log, restart) {
        await request('/live', 200);
        const down = await request('/ready', 503);
        assert.match(down.headers.get('cache-control'), /no-store/);
        await restart({ Catalog__Ready: 'true' });
        await request('/live', 200);
        await request('/ready', 200);
    },
    async API036(request, log) {
        const traceId = '0af7651916cd43dd8448eb211c80319c';
        const init = { headers: { traceparent: '00-' + traceId + '-b7ad6b7169203331-01' } };
        assert.deepEqual(await (await request('/books/7', 200, init)).json(), { id: 7, title: 'Sea' });
        await request('/books/99', 404, init);
        await waitForLog(log, new RegExp('Book read 7 found ' + traceId));
        await waitForLog(log, new RegExp('Book read 99 missing ' + traceId));
        await waitForLog(log, /library\.reads \+1 outcome=found\r?\n/);
        await waitForLog(log, /library\.reads \+1 outcome=missing\r?\n/);
    },
    async API037(request, log, restart) {
        const forwarded = { headers: { 'X-Forwarded-Proto': 'https' } };
        assert.deepEqual(await (await request('/scheme', 200)).json(), { scheme: 'http' });
        assert.deepEqual(await (await request('/scheme', 200, forwarded)).json(), { scheme: 'https' });
        await restart({ Proxy__Address: '192.0.2.10' });
        assert.deepEqual(await (await request('/scheme', 200, forwarded)).json(), { scheme: 'http' });
    },
    async API038(request) {
        const file = await request('/catalog.txt', 200);
        assert.match(file.headers.get('content-disposition'), /attachment;.*catalog\.txt/);
        assert.equal(await file.text(), 'Sea\nRiver\n');
        const partial = await request('/catalog.txt', 206, { headers: { range: 'bytes=0-2' } });
        assert.equal(partial.headers.get('content-range'), 'bytes 0-2/10');
        assert.equal(await partial.text(), 'Sea');
        await request('/catalog.txt', 416, { headers: { range: 'bytes=99-100' } });
        const exportResponse = await request('/books/export', 200);
        assert.equal(exportResponse.headers.get('content-type'), 'application/x-ndjson');
        const reader = exportResponse.body.pipeThrough(new TextDecoderStream()).getReader();
        let firstLine = '';
        while (!firstLine.includes('\n')) {
            const chunk = await reader.read();
            assert.equal(chunk.done, false, 'Expected a flushed first record');
            firstLine += chunk.value;
        }
        assert.deepEqual(JSON.parse(firstLine.trimEnd()), { id: 7, title: 'Sea' });
        let remaining = '';
        for (let chunk = await reader.read(); !chunk.done; chunk = await reader.read())
            remaining += chunk.value;
        assert.deepEqual(JSON.parse(remaining.trimEnd()), { id: 8, title: 'River' });
    }
};

const packages = {
    API021: sqlitePackages(),
    API022: sqlitePackages(),
    API023: sqlitePackages(),
    API024: [['Microsoft.AspNetCore.Authentication.JwtBearer', '10.0.9']],
    API025: [['Microsoft.AspNetCore.Authentication.JwtBearer', '10.0.9']],
    API029: [['Microsoft.AspNetCore.OpenApi', '10.0.9'], ['Microsoft.OpenApi', '2.7.5']]
};

async function catalogFixture() {
    const hits = new Map();
    const server = createServer((request, response) => {
        const target = request.url;
        const count = (hits.get(target) || 0) + 1;
        hits.set(target, count);
        if (target === '/books/7' && count === 1) return response.writeHead(503, { 'Retry-After': '0' }).end();
        if (target === '/books/7') return response.writeHead(200, { 'Content-Type': 'application/json' }).end('{"id":7,"title":"Sea"}');
        if (target === '/books/9') return response.writeHead(200, { 'Content-Type': 'application/json' }).end('{');
        if (target === '/books/10') return response.writeHead(302, { location: '/books/7' }).end();
        if (target === '/books/11') return response.writeHead(503, { 'Retry-After': '5' }).end();
        if (target === '/books/12') return response.writeHead(503).end();
        if (target === '/books/8') {
            const timer = setTimeout(() => response.writeHead(200).end(), 2700);
            response.once('close', () => clearTimeout(timer));
            return;
        }
        response.writeHead(404).end();
    });
    server.listen(0, '127.0.0.1');
    await once(server, 'listening');
    return {
        url: `http://127.0.0.1:${server.address().port}/`, hits,
        stop: () => new Promise(resolve => { server.close(resolve); server.closeAllConnections(); })
    };
}

function sqlitePackages() {
    return [['Microsoft.EntityFrameworkCore.Sqlite', '10.0.9'], ['SQLitePCLRaw.bundle_e_sqlite3', '3.0.5']];
}

const metricProbe = `using System.Diagnostics.Metrics;
using System.Runtime.CompilerServices;

static class MetricProbe
{
    static readonly MeterListener Listener = new();

    [ModuleInitializer]
    internal static void Start()
    {
        Listener.InstrumentPublished = (instrument, listener) =>
        {
            if (instrument.Meter.Name == "LibraryApi" && instrument.Name == "library.reads")
                listener.EnableMeasurementEvents(instrument);
        };
        Listener.SetMeasurementEventCallback<long>((instrument, value, tags, state) =>
        {
            var dimensions = string.Join(",", tags.ToArray().Select(tag => $"{tag.Key}={tag.Value}"));
            Console.WriteLine($"{instrument.Name} +{value} {dimensions}");
        });
        Listener.Start();
    }
}`;

function localTokens(project, env, id) {
    const audience = 'http://localhost:5080';
    const token = (name, extra = [], target = audience) => {
        const args = ['user-jwts', 'create', '--name', name, '--audience', target, '--output', 'token', ...extra];
        const output = execFileSync('dotnet', args, { cwd: project, env, encoding: 'utf8', timeout: 20000 });
        const match = output.match(/^[\w-]+\.[\w-]+\.[\w-]+$/m);
        assert.ok(match, 'The local token tool did not issue a token');
        return match[0];
    };
    const permission = (name, value) => token(name, ['--claim', 'permission=' + value, '--valid-for', '10m']);
    if (id === 'API040') {
        return {
            writer: permission('reader', 'loans.write'), reader: permission('reader', 'loans.read'),
            guest: permission('guest', 'loans.read'), editor: permission('editor', 'catalog.write')
        };
    }
    const result = { reader: token('reader', ['--valid-for', '10m']) };
    if (id === 'API024') {
        result.expired = token('reader', ['--not-before', '2020-01-01', '--expires-on', '2020-01-02']);
        result.otherAudience = token('reader', ['--valid-for', '10m'], 'http://localhost:5180');
        const file = path.join(project, 'appsettings.Development.json');
        const config = JSON.parse(fs.readFileSync(file, 'utf8'));
        config.Authentication.Schemes.Bearer.ValidAudiences = [audience];
        fs.writeFileSync(file, JSON.stringify(config));
    } else {
        const permit = ['--claim', 'permission=loans.read', '--valid-for', '10m'];
        result.allowed = token('reader', permit);
        result.nonOwner = token('guest', permit);
    }
    return result;
}

function runFactoryTests(root, api, tests) {
    const existing = lessons.find(lesson => lesson.Id === 'API015').Activities.find(activity => activity.Id === 'workshop');
    fs.writeFileSync(path.join(api, 'Program.cs'), existing.SolutionCode + '\npublic partial class Program { }\n');
    const testDirectory = path.join(root, 'LibraryApi.Tests');
    fs.mkdirSync(testDirectory);
    fs.writeFileSync(path.join(testDirectory, 'BookHttpTests.cs'), tests);
    fs.writeFileSync(path.join(testDirectory, 'LibraryApi.Tests.csproj'), `<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <ImplicitUsings>enable</ImplicitUsings>
    <Nullable>enable</Nullable>
    <IsPackable>false</IsPackable>
  </PropertyGroup>
  <ItemGroup>
    <ProjectReference Include="../LibraryApi/LibraryApi.csproj" />
    <PackageReference Include="Microsoft.AspNetCore.Mvc.Testing" Version="10.0.9" />
    <PackageReference Include="Microsoft.NET.Test.Sdk" Version="17.14.1" />
    <PackageReference Include="xunit" Version="2.9.3" />
    <PackageReference Include="xunit.runner.visualstudio" Version="3.1.4" PrivateAssets="all" />
  </ItemGroup>
</Project>`);
    const dotnet = args => execFileSync('dotnet', args, { cwd: root, stdio: 'inherit', timeout: 60000 });
    dotnet(['new', 'sln', '--format', 'sln', '--name', 'Library']);
    dotnet(['sln', 'Library.sln', 'add', 'LibraryApi/LibraryApi.csproj', 'LibraryApi.Tests/LibraryApi.Tests.csproj']);
    dotnet(['test', 'LibraryApi.Tests/LibraryApi.Tests.csproj', '-p:UseSharedCompilation=false', '--nologo', '-v:q']);
    console.log('PASS API032 authored WebApplicationFactory tests');
}

function workshopFor(id) {
    return lessons.find(lesson => lesson.Id === id).Activities.find(activity => activity.Id === 'workshop');
}

function writeReferenceFiles(project, files = {}) {
    for (const [name, source] of Object.entries(files)) {
        const destination = path.resolve(project, name);
        assert.ok(destination.startsWith(project + path.sep), 'Reference file must be inside the sample project');
        fs.mkdirSync(path.dirname(destination), { recursive: true });
        fs.writeFileSync(destination, source);
    }
}

async function runCapstone(root) {
    const spec = JSON.parse(workshopFor('API039').SolutionCode);
    const implementation = workshopFor('API040');
    const tests = workshopFor('API041');
    const delivery = workshopFor('API042');
    const api = path.join(root, 'LibraryApi');
    const testDirectory = path.join(root, 'LibraryApi.Tests');
    fs.mkdirSync(api, { recursive: true });
    fs.mkdirSync(testDirectory);
    writeReferenceFiles(api, { ...implementation.ReferenceFiles, 'Program.cs': implementation.SolutionCode });
    writeReferenceFiles(testDirectory, { ...tests.ReferenceFiles, 'LoanContractTests.cs': tests.SolutionCode });
    fs.writeFileSync(path.join(testDirectory, 'LibraryApi.Tests.csproj'), `<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <ImplicitUsings>enable</ImplicitUsings>
    <Nullable>enable</Nullable>
    <IsPackable>false</IsPackable>
  </PropertyGroup>
  <ItemGroup>
    <PackageReference Include="Microsoft.NET.Test.Sdk" Version="17.14.1" />
    <PackageReference Include="xunit" Version="2.9.3" />
    <PackageReference Include="xunit.runner.visualstudio" Version="3.1.4" PrivateAssets="all" />
  </ItemGroup>
</Project>`);
    const env = {
        ...process.env, ASPNETCORE_ENVIRONMENT: 'Development', DOTNET_ENVIRONMENT: 'Development',
        APPDATA: path.join(api, 'user-data'), ConnectionStrings__Library: 'Data Source=library-qa.db;Default Timeout=3',
        UseSharedCompilation: 'false'
    };
    const dotnet = (args, cwd = api, environment = env) =>
        execFileSync('dotnet', args, { cwd, env: environment, stdio: 'inherit', timeout: 60000 });
    const tokens = localTokens(api, env, 'API040');
    dotnet(['build', '--nologo', '-v:q']);
    let server = await startServer(api, env);
    const request = async (target, status, init = {}) => {
        const response = await fetch(server.base + target, { ...init, redirect: 'manual', signal: AbortSignal.timeout(5000) });
        assert.equal(response.status, status, `Library capstone ${init.method || 'GET'} ${target}\n${server.log()}`);
        return response;
    };
    try {
        await request('/live', 200);
        await request('/ready', 503);
    } finally {
        await stopServer(server.child);
    }

    dotnet(['new', 'tool-manifest']);
    dotnet(['tool', 'install', 'dotnet-ef', '--version', '10.0.9']);
    dotnet(['ef', 'migrations', 'add', 'InitialLibrary', '--no-build']);
    const start = 'dotnet ./publish/LibraryApi.dll --urls http://127.0.0.1:5080\nexit $LASTEXITCODE';
    assert.ok(delivery.SolutionCode.endsWith(start), 'The release script must start the published DLL');
    const releaseCheck = path.join(api, 'prepare-qa.ps1');
    fs.writeFileSync(releaseCheck, delivery.SolutionCode.slice(0, -start.length));
    execFileSync('pwsh', ['-NoProfile', '-File', releaseCheck], { cwd: api, env, stdio: 'inherit', timeout: 120000 });

    const published = 'publish/LibraryApi.dll';
    const incompleteProduction = { ...env, ASPNETCORE_ENVIRONMENT: 'Production', DOTNET_ENVIRONMENT: 'Production', Auth__Authority: '', Auth__Audience: '' };
    await assert.rejects(startServer(api, incompleteProduction, published), /Auth:Authority and Auth:Audience are required/);
    server = await startServer(api, env, published);
    let recorded;
    try {
        await request('/live', 200);
        await request('/ready', 200);
        const catalog = await (await request('/books', spec['GET /books'].success)).json();
        assert.deepEqual(catalog, [{ id: 7, title: 'Sea', available: true }, { id: 8, title: 'River', available: true }]);
        const entry = spec['GET /books/{id}'];
        const book = await request('/books/7', entry.success);
        assert.equal(book.headers.get(entry.header), '"v1"');
        await request('/books/7', entry.unchanged, { headers: { 'If-None-Match': 'W/"v1"' } });
        await request('/books/99', entry.missing);
        const update = spec['PUT /books/{id}'];
        await request('/books/7', update.unauthenticated, { ...post('{"title":"Forest"}'), method: 'PUT' });
        await request('/books/7', update.forbidden, { ...post('{"title":"Forest"}', bearer(tokens.reader).headers), method: 'PUT' });
        const editor = { ...bearer(tokens.editor).headers, 'If-Match': '"v1"' };
        await request('/books/7', update.invalid, { ...post('{"title":" "}', editor), method: 'PUT' });
        await request('/books/99', update.missing, { ...post('{"title":"Forest"}', editor), method: 'PUT' });
        await request('/loans/99', spec['POST /loans/{bookId}'].missingBook, { ...bearer(tokens.writer), method: 'POST' });
        await request('/loans/999', spec['GET /loans/{id}'].missing, bearer(tokens.reader));
        await request('/openapi/v1.json', 200);

        dotnet(['test', '--nologo', '-v:q'], testDirectory, {
            ...env, Library_TestBase: server.base, Library_TestWriter: tokens.writer, Library_TestReader: tokens.reader,
            Library_TestGuest: tokens.guest, Library_TestEditor: tokens.editor
        });
        const current = await request('/books/8', 200);
        recorded = { tag: current.headers.get('etag'), book: await current.json() };
        assert.notEqual(recorded.tag, '"v1"');
        await request('/loans/1', spec['GET /loans/{id}'].unauthenticated);
        assert.deepEqual(await (await request('/loans/1', 200, bearer(tokens.reader))).json(), { id: 1, bookId: 7 });
    } finally {
        await stopServer(server.child);
    }
    server = await startServer(api, env, published);
    try {
        const after = await request('/books/8', 200);
        assert.equal(after.headers.get('etag'), recorded.tag);
        assert.deepEqual(await after.json(), recorded.book);
        assert.deepEqual(await (await request('/loans/1', 200, bearer(tokens.reader))).json(), { id: 1, bookId: 7 });
        const catalog = await (await request('/books', 200)).json();
        assert.equal(catalog.find(book => book.id === 7).available, false);
    } finally {
        await stopServer(server.child);
    }
    console.log('PASS API039–API042 contract, migrations, authored race tests, published smoke and persisted restart');
}

(async () => {
    const ids = process.argv.slice(2);
    fs.mkdirSync(artifacts, { recursive: true });
    const directory = fs.mkdtempSync(path.join(artifacts, 'rest-api-http-'));
    const requested = ids.length ? ids : [...Object.keys(checks), 'API032', 'API040'].sort();
    if (requested.some(id => ['API039', 'API040', 'API041', 'API042'].includes(id))) {
        await runCapstone(path.join(directory, 'capstone'));
    }
    for (const id of requested.filter(id => !['API039', 'API040', 'API041', 'API042'].includes(id))) {
        assert.ok(id === 'API032' || Object.hasOwn(checks, id), `No HTTP verification for ${id}`);
        const workshop = workshopFor(id);
        const root = path.join(directory, id);
        const project = id === 'API032' ? path.join(root, 'LibraryApi') : root;
        fs.mkdirSync(project, { recursive: true });
        fs.writeFileSync(path.join(project, 'LibraryApi.csproj'), `<Project Sdk="Microsoft.NET.Sdk.Web">
  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <ImplicitUsings>enable</ImplicitUsings>
    <Nullable>enable</Nullable>
  </PropertyGroup>
  <ItemGroup>
${(packages[id] || []).map(([name, version]) => `    <PackageReference Include="${name}" Version="${version}" />`).join('\n')}
  </ItemGroup>
</Project>`);
        if (id === 'API032') {
            runFactoryTests(root, project, workshop.SolutionCode);
            continue;
        }
        fs.writeFileSync(path.join(project, 'Program.cs'), workshop.SolutionCode);
        writeReferenceFiles(project, workshop.ReferenceFiles);
        if (id === 'API036') fs.writeFileSync(path.join(project, 'MetricProbe.cs'), metricProbe);
        const usesLocalTokens = id === 'API024' || id === 'API025';
        const environment = usesLocalTokens || id === 'API029' ? 'Development' : 'Production';
        const env = { ...process.env, ASPNETCORE_ENVIRONMENT: environment, DOTNET_ENVIRONMENT: environment };
        if (usesLocalTokens) {
            env.APPDATA = path.join(project, 'user-data');
            fs.writeFileSync(path.join(project, 'appsettings.Development.json'), '{}');
        }
        const tokens = usesLocalTokens ? localTokens(project, env, id) : undefined;
        execFileSync('dotnet', ['build', '-p:UseSharedCompilation=false', '--nologo', '-v:q'], { cwd: project, env, stdio: 'inherit', timeout: 60000 });

        if (id === 'API028') {
            await assert.rejects(startServer(project, { ...env, Partner__Token: ' ' }), /Partner:Token is required/);
            env.Partner__Token = 'local-placeholder';
        }
        if (id === 'API035') env.Catalog__Ready = 'false';
        if (id === 'API037') {
            env.Proxy__Address = '127.0.0.1';
            execFileSync('dotnet', ['publish', '--no-restore', '-c', 'Release', '-o', 'publish', '-p:UseSharedCompilation=false', '--nologo', '-v:q'],
                { cwd: project, env, stdio: 'inherit', timeout: 60000 });
        }
        const entry = id === 'API037' ? 'publish/LibraryApi.dll' : undefined;
        const catalog = id === 'API031' ? await catalogFixture() : null;
        if (catalog) env.Catalog__BaseUrl = catalog.url;
        let server;
        try {
            server = await startServer(project, env, entry);
            const log = () => server.log();
            const restart = async (overrides = {}) => {
                await stopServer(server.child);
                server = await startServer(project, { ...env, ...overrides }, entry);
            };
            const request = async (target, status, init = {}) => {
                const deadline = AbortSignal.timeout(5000);
                const signal = init.signal ? AbortSignal.any([init.signal, deadline]) : deadline;
                const response = await fetch(server.base + target, { ...init, redirect: 'manual', signal });
                if (status !== undefined) assert.equal(response.status, status, `${id} ${init.method || 'GET'} ${target}\n${log()}`);
                return response;
            };
            await checks[id](request, log, restart, tokens, catalog);
            console.log(`PASS ${id} HTTP contract`);
        } finally {
            if (server) await stopServer(server.child);
            if (catalog) await catalog.stop();
        }
    }
})().catch(error => { console.error(error); process.exitCode = 1; });
