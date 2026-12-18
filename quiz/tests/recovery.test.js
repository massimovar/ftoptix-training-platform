const assert = require('node:assert/strict');
const { spawn } = require('node:child_process');
const fs = require('node:fs');
const net = require('node:net');
const os = require('node:os');
const path = require('node:path');
const { test } = require('node:test');
const vm = require('node:vm');

const root = path.resolve(__dirname, '..');
const port = Number(process.env.TEST_PORT || 18180);
const origin = `http://127.0.0.1:${port}`;
assert.ok(Number.isInteger(port) && port > 0 && port <= 65535, 'Valid TEST_PORT required');
assert.notEqual(port, 8000, 'Never use the normal quiz port for verification');
assert.notEqual(port, Number(process.env.PORT), 'TEST_PORT must differ from application PORT');

async function within(promise, label, milliseconds = 5000) {
  let timer;
  try {
    return await Promise.race([
      promise,
      new Promise((resolve, reject) => {
        timer = setTimeout(() => reject(new Error(`${label} timed out`)), milliseconds);
      }),
    ]);
  } finally {
    clearTimeout(timer);
  }
}

async function assertPortFree() {
  const probe = net.createServer();
  await new Promise((resolve, reject) => {
    probe.once('error', reject);
    probe.listen(port, '0.0.0.0', resolve);
  });
  await new Promise((resolve, reject) => probe.close(error => error ? reject(error) : resolve()));
}

function launch(context, serverRoot = root, configuredPort = String(port)) {
  const child = spawn(process.execPath, [path.join(serverRoot, 'server', 'server.js')], {
    cwd: os.tmpdir(),
    env: { ...process.env, PORT: configuredPort },
    stdio: ['ignore', 'pipe', 'pipe'],
  });
  let output = '';
  let markReady;
  const ready = new Promise(resolve => { markReady = resolve; });
  const exited = new Promise((resolve, reject) => {
    child.once('error', reject);
    child.once('exit', (code, signal) => resolve({ code, signal }));
  });
  exited.catch(() => {});
  child.stdout.on('data', chunk => {
    output += chunk;
    if (output.includes('Press Ctrl+C to stop.')) markReady();
  });
  child.stderr.on('data', chunk => { output += chunk; });
  const alive = () => child.exitCode === null && child.signalCode === null;
  const emergencyCleanup = () => { if (alive()) child.kill(); };
  process.once('exit', emergencyCleanup);
  context.after(async () => {
    try {
      if (alive()) {
        child.kill();
        try {
          await within(exited, 'child cleanup');
        } catch {
          child.kill('SIGKILL');
          await within(exited, 'forced child cleanup');
        }
      }
    } finally {
      process.removeListener('exit', emergencyCleanup);
    }
  });
  return {
    child,
    exited,
    output: () => output,
    ready: () => within(Promise.race([
      ready,
      exited.then(result => { throw new Error(`Server exited: ${JSON.stringify(result)}\n${output}`); }),
    ]), 'server readiness'),
  };
}

async function request(route, expectedStatus = 200, options = {}) {
  const response = await fetch(origin + route, {
    ...options,
    signal: AbortSignal.timeout(5000),
  });
  assert.equal(response.status, expectedStatus, route);
  return response;
}

async function shutdown(instance) {
  assert.deepEqual(await (await request('/api/shutdown', 200, { method: 'POST' })).json(), {
    ok: true,
    message: 'Server shutting down',
  });
  assert.deepEqual(await within(instance.exited, 'server shutdown'), { code: 0, signal: null });
  await assertPortFree();
}

test('isolated quiz workflow, SSE, shutdown, relocation and volatile restart', async context => {
  await assertPortFree();
  const first = launch(context);
  await first.ready();
  assert.deepEqual(await (await request('/api/scores')).json(), []);
  assert.deepEqual(await (await request('/api/is-admin')).json(), { admin: true });

  const index = await (await request('/')).text();
  const days = [...index.matchAll(/href="quiz\.html\?day=(\d+)"/g)].map(match => Number(match[1]));
  assert.deepEqual(days, [1, 2, 3, 4]);
  for (const day of days) {
    assert.match(await (await request(`/quiz.html?day=${day}`)).text(), /id="btnStartQuiz"/);
    const bank = await (await request(`/data/day${day}.json`)).json();
    assert.equal(bank.questions.length, day === 1 ? 11 : 21);
    assert.equal(bank.questions.filter(question => !question.bonus).length, day === 1 ? 10 : 20);
  }
  assert.match(await (await request('/leaderboard.html')).text(), /id="tableContainer"/);
  for (const asset of ['/css/quiz.css?v=3', '/js/quiz-engine.js?v=2', '/js/theme.js', '/img/logo_FTOptix_white.svg']) {
    assert.ok((await (await request(asset)).text()).length > 0, asset);
  }
  assert.equal(await (await request('/missing-file.html', 404)).text(), 'Not found');
  for (const hidden of ['/server/server.js', '/server.js', '/package.json', '/question-banks/day1.json']) {
    await request(hidden, 404);
  }

  const streamController = new AbortController();
  context.after(() => streamController.abort());
  const stream = await within(fetch(origin + '/api/scores/stream', {
    signal: streamController.signal,
  }), 'SSE connection');
  assert.equal(stream.status, 200);
  assert.match(stream.headers.get('content-type'), /text\/event-stream/);
  const reader = stream.body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';
  async function nextEvent() {
    while (!buffer.includes('\n\n')) {
      const chunk = await within(reader.read(), 'SSE event');
      assert.equal(chunk.done, false, 'SSE closed before expected event');
      buffer += decoder.decode(chunk.value, { stream: true }).replace(/\r\n/g, '\n');
    }
    const boundary = buffer.indexOf('\n\n');
    const frame = buffer.slice(0, boundary);
    buffer = buffer.slice(boundary + 2);
    return JSON.parse(frame.split('\n').filter(line => line.startsWith('data:')).map(line => line.slice(5).trimStart()).join('\n'));
  }
  assert.deepEqual(await nextEvent(), { type: 'init', data: [] });
  const score = { player: 'Recovery verification', day: 1, score: 8, total: 10 };
  const accepted = await (await request('/api/scores', 201, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(score),
  })).json();
  assert.equal(accepted.ok, true);
  assert.deepEqual(accepted.entry, { ...score, percent: 80, timestamp: accepted.entry.timestamp });
  assert.ok(Number.isFinite(Date.parse(accepted.entry.timestamp)));
  assert.deepEqual(await nextEvent(), { type: 'new-score', data: accepted.entry });
  assert.deepEqual(await (await request('/api/scores')).json(), [accepted.entry]);
  await shutdown(first);
  await reader.cancel().catch(() => {});

  const relocated = fs.mkdtempSync(path.join(os.tmpdir(), 'quiz recovery with spaces '));
  context.after(() => fs.rmSync(relocated, { recursive: true, force: true }));
  for (const entry of ['server', 'runtime', 'question-banks']) {
    fs.cpSync(path.join(root, entry), path.join(relocated, entry), { recursive: true });
  }
  const second = launch(context, relocated);
  await second.ready();
  assert.deepEqual(await (await request('/api/scores')).json(), [], 'Restart intentionally loses all scores');
  assert.match(await (await request('/quiz.html?day=4')).text(), /id="btnStartQuiz"/);
  assert.equal((await (await request('/data/day4.json')).json()).questions.length, 21);
  await shutdown(second);
});

test('startup rejects invalid ports and reports an occupied port without stopping its owner', async context => {
  for (const value of ['0', '-1', '65536', 'not-a-port']) {
    const invalid = launch(context, root, value);
    assert.equal((await within(invalid.exited, `Invalid PORT=${value}`)).code, 1);
    assert.match(invalid.output(), /PORT must be an integer between 1 and 65535/);
  }
  const occupied = net.createServer(socket => socket.end('existing owner'));
  await new Promise((resolve, reject) => {
    occupied.once('error', reject);
    occupied.listen(port, '0.0.0.0', resolve);
  });
  context.after(() => new Promise(resolve => occupied.close(resolve)));
  const conflict = launch(context);
  assert.equal((await within(conflict.exited, 'Occupied port')).code, 1);
  assert.match(conflict.output(), new RegExp(`Port ${port} is already in use`));
  assert.equal(occupied.listening, true);
});

test('quiz submission states preserve local scoring and ignore stale retry responses', async context => {
  const engine = fs.readFileSync(path.join(root, 'runtime/js/quiz-engine.js'), 'utf8');
  const html = fs.readFileSync(path.join(root, 'runtime/quiz.html'), 'utf8');
  const bank = JSON.parse(fs.readFileSync(path.join(root, 'question-banks/day1.json'), 'utf8'));
  const cases = [
    { name: 'accepted', result: () => new Response('{"ok":true}', { status: 201 }), expected: 'Score recorded' },
    { name: 'HTTP rejection', result: () => new Response('Rejected', { status: 400 }), expected: 'not confirmed' },
    { name: 'static host', result: () => new Response('Method not allowed', { status: 405 }), expected: 'not confirmed' },
    { name: 'network failure', result: () => { throw new Error('Offline'); }, expected: 'not confirmed' },
    { name: 'HTML fallback', result: () => new Response('<html>Not an API</html>'), expected: 'not confirmed' },
    { name: 'missing acknowledgement', result: () => new Response('{}'), expected: 'not confirmed' },
    { name: 'retry before response', result: () => new Response('{"ok":true}'), expected: '' },
  ];
  for (const scenario of cases) {
    await context.test(scenario.name, async () => {
      const elements = new Map([...html.matchAll(/id="([^"]+)"/g)].map(match => [match[1], {
        textContent: '', value: '', innerHTML: '', style: {}, handlers: {},
        classList: { add() {}, remove() {} },
        addEventListener(event, handler) { this.handlers[event] = handler; },
        querySelectorAll() { return []; },
      }]));
      let completeSubmission;
      let sentScore;
      const window = { location: { search: '?day=1' } };
      vm.runInNewContext(engine, {
        window, URLSearchParams,
        document: {
          getElementById: identifier => elements.get(identifier),
          createElement: () => ({ textContent: '', innerHTML: '' }),
        },
        sessionStorage: { getItem() { return null; }, setItem() {} },
        console: { warn() {} },
        fetch: async (url, options) => {
          if (url === 'data/day1.json') return { ok: true, json: async () => bank };
          assert.equal(url, '/api/scores');
          sentScore = JSON.parse(options.body);
          await new Promise(resolve => { completeSubmission = resolve; });
          return scenario.result();
        },
      });
      elements.get('playerNameInput').value = 'Recovery verification';
      await elements.get('btnStartQuiz').handlers.click();
      window.QuizEngine.finish();
      assert.equal(elements.get('submissionStatus').textContent, 'Submitting score...');
      assert.deepEqual(sentScore, { player: 'Recovery verification', day: 1, score: 0, total: 10 });
      assert.equal(elements.get('scoreValue').textContent, '0%');
      if (scenario.name === 'retry before response') elements.get('btnRetry').handlers.click();
      completeSubmission();
      await new Promise(resolve => setImmediate(resolve));
      if (scenario.expected) {
        assert.ok(elements.get('submissionStatus').textContent.includes(scenario.expected));
      } else {
        assert.equal(elements.get('submissionStatus').textContent, '');
      }
    });
  }
});