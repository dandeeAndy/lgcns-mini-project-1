// Runs real Next.js -> Spring -> isolated H2 integration checks.
// AI and SMTP below are local protocol fixtures, not real model/mail services.
// Prerequisites: npm run build; backend/mvnw -Dspring.profiles.active=test package
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { createServer } from 'node:http';
import { createServer as createSmtp } from 'node:net';
import { randomBytes } from 'node:crypto';
import { mkdtempSync, openSync, closeSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, resolve, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const frontend = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const backend = resolve(frontend, '../backend');
const logs = mkdtempSync(join(tmpdir(), 'til-api-check-'));
const base = 'http://localhost:13000';
const token = randomBytes(32).toString('hex');
const children = [];
const indexes = new Map();
const aiRequests = [];
const mails = [];
let aiMode = 'ok';

const ai = createServer(async (req, res) => {
  if (req.url === '/health') { res.end('{}'); return; }
  if (req.headers['x-internal-token'] !== token) { res.writeHead(401).end(); return; }
  let raw = '';
  for await (const chunk of req) raw += chunk;
  const data = raw ? JSON.parse(raw) : {};
  if (req.url === '/internal/index') {
    indexes.set(data.postId, data); res.writeHead(204).end(); return;
  }
  if (req.method === 'DELETE') {
    indexes.delete(Number(req.url.split('/').at(-1))); res.writeHead(204).end(); return;
  }
  if (req.url !== '/internal/chat') { res.writeHead(404).end(); return; }
  aiRequests.push(data);
  if (aiMode === 'unavailable') { res.writeHead(503).end('{}'); return; }
  res.writeHead(200, { 'Content-Type': 'text/event-stream' });
  const send = (event, value) => res.write(`event: ${event}\ndata: ${JSON.stringify(value)}\n\n`);
  send('progress', { step: 'search', message: '테스트 출처 확인 중' });
  if (aiMode === 'truncated') { res.end(); return; }
  if (aiMode === 'error') { send('error', { code: 'AI_RATE_LIMITED', message: '테스트 오류' }); res.end(); return; }
  const posts = [...indexes.values()].filter(post => post.memberId === data.memberId);
  const sources = posts.map(({ postId, title, studyDate }) => ({ postId, title, studyDate }));
  const answer = '로컬 API 연결 테스트 답변입니다.';
  send('delta', { text: answer.slice(0, 10) });
  setTimeout(() => { send('delta', { text: answer.slice(10) }); send('done', { answer, sources }); res.end(); }, 25);
});

const smtp = createSmtp(socket => {
  socket.setEncoding('utf8'); socket.write('220 localhost test SMTP\r\n');
  let buffer = '', body = '', inData = false;
  socket.on('data', chunk => {
    buffer += chunk;
    let boundary;
    while ((boundary = buffer.indexOf('\r\n')) >= 0) {
      const line = buffer.slice(0, boundary); buffer = buffer.slice(boundary + 2);
      if (inData) {
        if (line === '.') { mails.push(body); body = ''; inData = false; socket.write('250 accepted\r\n'); }
        else body += line + '\r\n';
      } else if (/^EHLO|^HELO/.test(line)) socket.write('250 localhost\r\n');
      else if (line === 'DATA') { inData = true; socket.write('354 send data\r\n'); }
      else if (line === 'QUIT') socket.end('221 bye\r\n');
      else socket.write('250 OK\r\n');
    }
  });
});

function start(command, args, cwd, env, name) {
  const fd = openSync(join(logs, name + '.log'), 'w');
  const child = spawn(command, args, { cwd, env: { ...process.env, ...env }, windowsHide: true, stdio: ['ignore', fd, fd] });
  closeSync(fd); children.push(child);
  child.on('error', error => console.error(`${name}: ${error.message}`));
  return child;
}
async function ready(url, child) {
  const until = Date.now() + 90000;
  while (Date.now() < until) {
    if (child.exitCode !== null) throw new Error(`Server exited; inspect ${logs}`);
    try { await fetch(url, { signal: AbortSignal.timeout(1000) }); return; } catch { /* starting */ }
    await new Promise(resolve => setTimeout(resolve, 500));
  }
  throw new Error(`Server startup timed out; inspect ${logs}`);
}
function session() {
  let cookie = '';
  return async (path, { method = 'GET', body, status = 200, stream = false } = {}) => {
    const response = await fetch(base + '/api/' + path, {
      method, headers: { ...(cookie ? { Cookie: cookie } : {}), ...(body ? { 'Content-Type': 'application/json' } : {}) },
      body: body ? JSON.stringify(body) : undefined, signal: AbortSignal.timeout(20000),
    });
    assert.equal(response.status, status, `${method} ${path}`);
    const setCookie = response.headers.get('set-cookie');
    if (path === 'auth/login' && status === 200) {
      assert.match(setCookie, /HttpOnly/i); assert.match(setCookie, /SameSite=lax/i);
    }
    if (setCookie) cookie = setCookie.split(';')[0];
    if (method === 'HEAD' || status === 204) return response;
    if (stream) return response.text();
    const json = await response.json();
    return json.success ? json.data : json;
  };
}
let passed = 0;
async function check(name, action) { await action(); passed++; console.log(`PASS ${name}`); }
const password = 'ApiTest123!'; // only used in the isolated in-memory test database
const a = session(), b = session(), anonymous = session();
const alice = { username: 'api_check_a', email: 'api-check-a@example.test', nickname: 'API검증A', password };
const bob = { username: 'api_check_b', email: 'api-check-b@example.test', nickname: 'API검증B', password };
const postBody = { title: 'API 통합 검증', content: '# 연결 확인\n- [ ] 실서버 저장', categoryId: 1, studyDate: '2020-01-02' };
let post, roomId;

try {
  await new Promise(resolve => ai.listen(18080, '127.0.0.1', resolve));
  await new Promise(resolve => smtp.listen(11025, '127.0.0.1', resolve));
  const spring = start('java', ['-jar', 'target/MiniProject1-0.0.1-SNAPSHOT.jar',
    '--server.address=127.0.0.1', '--server.port=18081', '--spring.datasource.url=jdbc:h2:mem:fe1api;MODE=MariaDB',
    '--spring.datasource.driver-class-name=org.h2.Driver', '--spring.datasource.username=sa', '--spring.datasource.password=',
    '--spring.jpa.hibernate.ddl-auto=create-drop', '--spring.jpa.show-sql=false', '--spring.config.import=',
    '--spring.mail.host=127.0.0.1', '--spring.mail.port=11025', '--spring.mail.properties.mail.smtp.auth=false',
    '--spring.mail.properties.mail.smtp.starttls.enable=false', '--spring.boot.admin.client.enabled=false'], backend,
    { JWT_SECRET: randomBytes(48).toString('hex'), AI_SERVICE_URL: 'http://127.0.0.1:18080', AI_INTERNAL_TOKEN: token }, 'spring');
  await ready('http://127.0.0.1:18081/api/categories', spring);
  const next = start(process.execPath, ['node_modules/next/dist/bin/next', 'dev', '-H', '127.0.0.1', '-p', '13000'], frontend,
    { BACKEND_API_URL: 'http://127.0.0.1:18081', NEXT_TELEMETRY_DISABLED: '1' }, 'next');
  await ready(base + '/login', next);

  await check('unauthenticated TIL API returns 401', () => anonymous('tils', { status: 401 }));
  await check('signup and all three availability APIs', async () => {
    for (const field of ['username', 'email', 'nickname']) {
      assert.equal((await a('auth/check-' + field, { method: 'POST', body: { [field]: alice[field] } })).available, true);
    }
    await a('auth/signup', { method: 'POST', body: alice, status: 201 });
    await b('auth/signup', { method: 'POST', body: bob, status: 201 });
    for (const field of ['username', 'email', 'nickname']) {
      assert.equal((await a('auth/check-' + field, { method: 'POST', body: { [field]: alice[field] } })).available, false);
    }
    await a('auth/signup', { method: 'POST', body: alice, status: 409 });
  });
  await check('login credentials, HttpOnly cookie and member API', async () => {
    await a('auth/login', { method: 'POST', body: { username: alice.username, password: 'wrong' }, status: 401 });
    const login = await a('auth/login', { method: 'POST', body: alice });
    assert.equal(login.accessToken, undefined);
    await b('auth/login', { method: 'POST', body: bob });
    assert.equal((await a('members/me')).username, alice.username);
  });
  await check('categories and TIL creation/detail/index callback', async () => {
    const categories = await a('categories'); assert.ok(categories.length);
    postBody.categoryId = categories[0].id;
    post = await a('tils', { method: 'POST', body: postBody, status: 201 });
    assert.equal((await a('tils/' + post.id)).content, postBody.content);
    assert.equal(indexes.get(post.id).title, postBody.title);
    assert.equal((await a('tils/' + post.id)).indexed, true);
  });
  await check('TIL search/category/date range/pagination', async () => {
    await a('tils', { method: 'POST', body: { ...postBody, title: '다른 날짜', studyDate: '2020-01-03' }, status: 201 });
    const list = await a(`tils?categoryId=${postBody.categoryId}&q=API&from=2020-01-02&to=2020-01-02&page=0`);
    assert.equal(list.totalElements, 1); assert.equal(list.content[0].id, post.id);
    assert.equal((await a('tils?from=2020-01-03')).totalElements, 1);
    assert.equal((await a('tils?to=2020-01-01')).totalElements, 0);
    for (let i = 0; i < 9; i++) await a('tils', { method: 'POST', body: { ...postBody, title: '페이지 검증 ' + i, studyDate: '2020-01-01' }, status: 201 });
    const first = await a('tils?page=0'), second = await a('tils?page=1');
    assert.equal(first.content.length, 10); assert.equal(second.content.length, 1);
    assert.ok(!first.content.some(post => post.id === second.content[0].id)); assert.equal(second.last, true);
    await a('tils?from=not-a-date', { status: 400 });
    await a('tils?from=2020-02-01&to=2020-01-01', { status: 400 });
  });
  await check('TIL update and checklist persistence', async () => {
    const updated = { ...postBody, title: 'API 수정 검증', content: '# 수정\n- [x] 실서버 저장' };
    await a('tils/' + post.id, { method: 'PUT', body: updated });
    assert.equal((await a('tils/' + post.id)).content, updated.content);
    assert.equal(indexes.get(post.id).content, updated.content);
    await a('tils', { method: 'POST', body: { ...postBody, title: '' }, status: 400 });
  });
  await check('second account cannot list/read/update/delete another TIL', async () => {
    assert.equal((await b('tils')).totalElements, 0);
    for (const method of ['GET', 'PUT', 'DELETE']) {
      await b('tils/' + post.id, { method, ...(method === 'PUT' ? { body: postBody } : {}), status: 403 });
    }
  });
  await check('chat SSE, sources, room persistence and follow-up history', async () => {
    const text = await a('chat', { method: 'POST', body: { question: '내 TIL을 알려줘' }, stream: true });
    assert.match(text, /event:progress/); assert.match(text, /event:delta/);
    const done = JSON.parse(text.match(/event:done\s+data:(.+)/)[1]); roomId = done.roomId;
    assert.ok(done.sources.some(source => source.postId === post.id));
    assert.equal((await a('chat/rooms')).content[0].id, roomId);
    assert.equal((await a('chat/messages?roomId=' + roomId)).content.length, 2);
    await a('chat', { method: 'POST', body: { question: '이어서 설명해 줘', roomId }, stream: true });
    assert.equal(aiRequests.at(-1).history.length, 2);
    assert.equal((await a('chat/messages?roomId=' + roomId)).content.length, 4);
    await b('chat/messages?roomId=' + roomId, { status: 404 });
    await b('chat', { method: 'POST', body: { question: '다른 방', roomId }, status: 404 });
    await a('chat', { method: 'POST', body: { question: '' }, status: 400 });
  });
  await check('chat unavailable, error event and incomplete stream', async () => {
    aiMode = 'unavailable'; await a('chat', { method: 'POST', body: { question: '연결 오류' }, status: 503 });
    for (const mode of ['error', 'truncated']) {
      aiMode = mode;
      const text = await a('chat', { method: 'POST', body: { question: '스트림 오류' }, stream: true });
      assert.match(text, /event:error/); assert.doesNotMatch(text, /event:done/);
    }
    aiMode = 'ok';
  });
  await check('deleted source HEAD and index removal', async () => {
    await a('tils/' + post.id, { method: 'HEAD' });
    await a('tils/' + post.id, { method: 'DELETE', status: 204 });
    await a('tils/' + post.id, { method: 'GET', status: 404 });
    await a('tils/' + post.id, { method: 'HEAD', status: 404 });
    assert.equal(indexes.has(post.id), false);
  });
  await check('nickname change and duplicate rejection', async () => {
    await a('members/me/nickname', { method: 'PATCH', body: { nickname: bob.nickname }, status: 409 });
    const member = await a('members/me/nickname', { method: 'PATCH', body: { nickname: '변경검증' } });
    assert.equal(member.nickname, '변경검증'); assert.equal((await a('members/me')).nickname, '변경검증');
  });
  await check('find ID, SMTP reset, one-time key and new password login', async () => {
    const found = await a('auth/find-id', { method: 'POST', body: { email: alice.email } });
    assert.ok(found.maskedUsername); assert.ok(found.maskedEmail);
    await a('auth/password-reset/request', { method: 'POST', body: { email: alice.email } });
    const mail = mails.at(-1); assert.ok(mail);
    const body = mail.split('\r\n\r\n').slice(1).join('\r\n\r\n');
    const decoded = /Content-Transfer-Encoding: base64/i.test(mail) ? Buffer.from(body.replace(/\s/g, ''), 'base64').toString() : body;
    const resetKey = decoded.match(/보안키: ([A-Z2-9]{10})/)[1];
    const reset = { resetKey, newPassword: 'NewApiTest123!', newPasswordConfirm: 'NewApiTest123!' };
    await a('auth/password-reset/confirm', { method: 'POST', body: reset, status: 204 });
    await a('auth/password-reset/confirm', { method: 'POST', body: reset, status: 400 });
    await a('auth/login', { method: 'POST', body: alice, status: 401 });
    alice.password = reset.newPassword;
    await a('auth/login', { method: 'POST', body: alice });
  });
  await check('logout clears session; login restores it', async () => {
    await a('auth/logout', { method: 'POST', body: {}, status: 204 });
    await a('members/me', { status: 401 });
    await a('auth/login', { method: 'POST', body: alice });
  });
  await check('withdrawal password check, cookie clearing and account removal', async () => {
    await a('members/me/withdraw', { method: 'POST', body: { password: 'incorrect' }, status: 400 });
    await a('members/me/withdraw', { method: 'POST', body: { password: alice.password }, status: 204 });
    await a('members/me', { status: 401 });
    await a('auth/login', { method: 'POST', body: alice, status: 401 });
    assert.equal([...indexes.values()].length, 0);
  });
  console.log(`${passed} integration groups passed. Real Next/Spring/H2; fixture AI/SMTP. Logs: ${logs}`);
  if (process.argv.includes('--keep')) {
    console.log('Keeping isolated servers for UI verification at http://localhost:13000. Ctrl+C to stop.');
    await new Promise(resolve => process.once('SIGINT', resolve));
  }
} catch (error) {
  console.error(error); console.error(`Logs: ${logs}`); process.exitCode = 1;
} finally {
  for (const child of children) {
    if (process.platform === 'win32' && child.pid) {
      await new Promise(resolve => spawn('taskkill', ['/PID', String(child.pid), '/T', '/F'], { windowsHide: true, stdio: 'ignore' }).on('close', resolve));
    } else child.kill();
  }
  ai.closeAllConnections(); ai.close(); smtp.close();
}
