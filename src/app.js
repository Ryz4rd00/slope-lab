// 기울기, 내 한계, 탈 순서, AI 답 새로 읽기. 저장은 이 휴대폰의 localStorage에만 한다.
const $ = id => document.getElementById(id);
const { root, resort } = document.body.dataset;
const HOME = !resort, MAX = 40, NEAR = 1, SENSOR_WAIT = 1500, SLOW = 2500, GIVE_UP = 10000, STALE_DAYS = 14;
const rows = [...document.querySelectorAll('#list li')];
const memory = {
  read(key) { try { return JSON.parse(localStorage.getItem(key)) } catch { return null } },
  write(key, value) { try { localStorage.setItem(key, JSON.stringify(value)); return true } catch { return false } },
};
const make = (tag, props = {}, ...kids) => { const el = Object.assign(document.createElement(tag), props); el.append(...kids); return el };
const deg = a => `${Math.round(a * 10) / 10}°`;
const slopes = HOME ? [] : rows.map(r => ({ row: r, name: r.querySelector('b').textContent, a: +r.dataset.a, level: r.dataset.level, text: r.querySelector('em').textContent }));

let angle = 10, limit = memory.read('slope-limit');
if (typeof limit !== 'number') limit = null;

// 부채: 슬로프마다 실제 각도로 선을 하나씩 긋는다
const fan = (HOME ? rows.flatMap(r => r.dataset.all.split(',').map((a, i) => [+a, r.dataset.levels[i]])) : slopes.map(s => [s.a, s.level])).map(([a, level]) => {
  const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
  path.setAttribute('d', 'M0 0H1200'); path.setAttribute('transform', `rotate(${a})`); path.setAttribute('class', 'l' + level);
  $('fan').append(path); return { a, path };
});
const mine = document.createElementNS('http://www.w3.org/2000/svg', 'path');
mine.setAttribute('d', 'M0 0H1200'); mine.setAttribute('class', 'mine');

const under = (row, a) => row.dataset.all.split(',').filter(x => +x <= a).length;

function show(a) {
  angle = Math.max(0, Math.min(MAX, a));
  $('snow').setAttribute('transform', `translate(0 70) rotate(${angle})`);
  $('deg').textContent = Math.round(angle) + '°'; $('hill').setAttribute('aria-valuenow', Math.round(angle));
  fan.forEach(f => f.path.classList.toggle('hit', Math.abs(f.a - angle) <= NEAR / 2));
  if (HOME) {
    rows.forEach(r => r.querySelector('.can').textContent = `${under(r, angle)} / ${r.dataset.all.split(',').length}개`);
    $('same').textContent = `가장 가파른 곳이 ${Math.round(angle)}°를 넘지 않는 슬로프는 스키장 ${rows.length}곳에 ${rows.reduce((n, r) => n + under(r, angle), 0)}개입니다.`;
    return;
  }
  const near = slopes.filter(s => Math.abs(s.a - angle) <= NEAR);
  slopes.forEach(s => s.row.classList.toggle('near', near.includes(s)));
  $('same').textContent = near.length ? `지금 이 기울기: ${near.slice(0, 4).map(s => s.name).join(', ')}${near.length > 4 ? ` 외 ${near.length - 4}개` : ''}` : '이 기울기의 슬로프는 여기 없습니다.';
}
function stand(a) { stop(); show(a); scrollTo({ top: 0, behavior: matchMedia('(prefers-reduced-motion:reduce)').matches ? 'auto' : 'smooth' }) }

// 한계를 정한 뒤: 첫 화면은 AI 순서를 내 기울기 순서로 바꾸고, 스키장 화면은 탈 순서를 짠다
function setLimit(a) { limit = Math.round(a * 10) / 10; const kept = memory.write('slope-limit', limit); drawLimit(); if (!kept) $('next').append(make('p', { textContent: '이 브라우저는 저장을 막아 두어, 창을 닫으면 한계가 지워집니다.' })) }
function drawLimit() {
  if (limit === null) return;
  mine.setAttribute('transform', `rotate(${limit})`); $('fan').append(mine);
  $('next').hidden = false; $('next').replaceChildren(...(HOME ? homeNext() : resortNext()));
}
function homeNext() {
  const ranked = [...rows].sort((x, y) => under(y, limit) - under(x, limit) || Math.min(...x.dataset.all.split(',')) - Math.min(...y.dataset.all.split(',')));
  ranked.forEach((r, i) => { r.querySelector('.rank').textContent = i + 1; $('list').append(r) });
  $('listhead').textContent = `내 기울기 ${deg(limit)}로 다시 줄 세운 순서`;
  const best = ranked[0], count = under(best, limit), name = best.dataset.name;
  const last = memory.read('slope-rides')?.at(-1), kids = [make('h2', { textContent: count ? `${deg(limit)}까지라면 ${name}부터` : `${deg(limit)} 안에 드는 슬로프가 없습니다` })];
  if (last) kids.push(make('p', { textContent: `지난 기록: ${last.day} ${last.resort} ${last.name}, ${last.ok ? '할 만했음' : '무서웠음'}` }));
  if (!count) return [...kids, make('p', { textContent: '그림을 조금 더 기울여 다시 정해 보세요.' })];
  return [...kids, make('p', { textContent: `슬로프 ${count}개가 내 한계 안에 있습니다. AI가 초보에게 권한 횟수로는 이 목록에서 ${best.dataset.airank}위(${best.dataset.ai}번)입니다.` }),
    make('div', { className: 'acts' }, make('a', { className: 'go main', href: best.querySelector('a').getAttribute('href') + '#next', textContent: `${name}에서 탈 순서 보기` }), shareButton())];
}
function planOf(inside) { return inside.length <= 3 ? inside : [inside[0], inside[Math.floor((inside.length - 1) / 2)], inside.at(-1)] }
function resortNext() {
  const inside = slopes.filter(s => s.a <= limit), beyond = slopes.find(s => s.a > limit);
  slopes.forEach(s => { s.row.classList.toggle('limit', s === inside.at(-1)); s.row.classList.toggle('over', s.a > limit) });
  if (!inside.length) return [make('h2', { textContent: `${resort}에는 ${deg(limit)} 안에 드는 슬로프가 없습니다` }),
    make('p', { textContent: `여기서 가장 완만한 곳은 ${slopes[0].name} ${slopes[0].text}입니다.` }),
    make('div', { className: 'acts' }, make('button', { textContent: '그 기울기로 서 보기', onclick: () => stand(slopes[0].a) }), make('a', { className: 'go main', href: root, textContent: '다른 스키장 찾기' }))];
  const rides = memory.read('slope-rides') || [];
  const list = make('ol', {}, ...planOf(inside).map(s => {
    const done = rides.findLast(r => r.resort === resort && r.name === s.name);
    const acts = make('div', { className: 'acts' }, make('button', { textContent: '서 보기', onclick: () => stand(s.a) }),
      make('button', { textContent: '타 보니 할 만했어요', onclick: () => record(s, true, beyond) }), make('button', { textContent: '무서웠어요', onclick: () => record(s, false) }));
    return make('li', {}, make('b', { textContent: s.name }), ` ${s.text}`, ...(done ? [make('div', { className: 'done', textContent: `${done.day} ${done.ok ? '할 만했음' : '무서웠음'}` })] : []), acts);
  }));
  const map = document.querySelector('[data-map]').dataset;
  return [make('h2', { textContent: `${resort}에서 탈 순서, ${deg(limit)}까지` }), make('p', { textContent: `${slopes.length}개 중 ${inside.length}개가 내 한계 안에 있습니다. 완만한 곳부터 탑니다. 오늘 여는 슬로프는 스키장에서 확인하세요.` }), list,
    make('div', { className: 'acts' }, shareButton(planOf(inside)), make('a', { className: 'go', href: map.map, target: '_blank', rel: 'noopener', textContent: '카카오맵 길찾기' }), ...(map.official ? [make('a', { className: 'go', href: map.official, target: '_blank', rel: 'noopener', textContent: '스키장 슬로프 안내' })] : []))];
}
function record(slope, ok, beyond) {
  const day = new Date().toLocaleDateString('ko-KR', { month: 'long', day: 'numeric' });
  memory.write('slope-rides', [...(memory.read('slope-rides') || []), { day, resort, name: slope.name, a: slope.a, ok }].slice(-30));
  const hardest = slopes.filter(s => s.a <= limit).at(-1) === slope;
  let said = `${slope.name} 기록을 적었습니다.`;
  if (!ok) { setLimit(Math.max(1, slope.a - 1)); said = `내 한계를 ${deg(limit)}로 낮췄습니다.` }
  else if (hardest && beyond && beyond.a - limit <= 3) { setLimit(beyond.a); said = `다음은 ${beyond.name}입니다. 내 한계를 ${deg(limit)}로 올렸습니다.` }
  else drawLimit();
  $('next').querySelector('h2').after(make('p', { className: 'warn', textContent: said }));
}
function shareButton(plan) {
  const button = make('button', { textContent: '친구에게 보내기' });
  button.onclick = async () => {
    const url = `${location.origin}${location.pathname}?friend=${limit}`;
    const text = plan ? `${resort}에서 이 순서로 타자: ${plan.map(s => `${s.name} ${s.text}`).join(', ')}` : `나는 ${deg(limit)}까지 탈 수 있어. 폰을 기울여서 서 봐.`;
    try { if (navigator.share) await navigator.share({ text, url }); else { await navigator.clipboard.writeText(`${text}\n${url}`); button.textContent = '복사했습니다' } }
    catch (error) { if (error.name !== 'AbortError') button.after(make('input', { value: url, readOnly: true, ariaLabel: '보낼 주소' })) }
  };
  return button;
}

// AI 답 집계를 새로 읽는다. 늦거나 실패하면 화면에 적고, 페이지에 들어 있는 지난 집계를 그대로 둔다
async function readAnswers() {
  const state = $('aistate'), kept = state.dataset.kept ??= state.textContent, stopper = new AbortController();
  state.textContent = '이번 주 AI 답을 읽는 중입니다.';
  const slow = setTimeout(() => state.textContent = `연결이 느립니다. 그동안 ${document.body.dataset.week} 주 집계를 보세요. ${kept}`, SLOW), giveUp = setTimeout(() => stopper.abort(), GIVE_UP);
  try {
    const reply = await fetch(`${root}claims.json`, { signal: stopper.signal, cache: 'no-cache' });
    if (!reply.ok) throw new Error(reply.status);
    const data = await reply.json(), [now, before] = data.weekly;
    if (!now?.answers) { state.textContent = `이번 주에는 아직 AI 답이 없습니다. ${kept}`; return }
    state.textContent = HOME ? homeWeek(now) : resortWeek(now, before);
    if (Date.now() - Date.parse(data.week) > STALE_DAYS * 864e5) state.append(` 새 측정을 2주 넘게 받지 못해 ${data.week} 주 자료입니다.`);
  } catch {
    state.textContent = `AI 답을 새로 읽지 못했습니다. ${document.body.dataset.week} 주 집계입니다. ${kept} `;
    state.append(make('button', { textContent: '다시 읽기', onclick: readAnswers }));
  } finally { clearTimeout(slow); clearTimeout(giveUp) }
}
function homeWeek(now) {
  const told = Object.entries(now.beginner).filter(([, n]) => n).sort((x, y) => y[1] - x[1]);
  return told.length ? `${now.week} 주의 AI 답 ${now.answers}개가 초보에게 권한 곳은 ${told.map(([r, n]) => `${r} ${n}번`).join(', ')}입니다.` : `${now.week} 주에는 한 곳만 짚어 초보에게 권한 답이 없습니다.`;
}
function resortWeek(now, before) {
  const count = now.named[resort], last = before?.named[resort];
  const change = last === undefined ? '' : count === last ? ' 지난주와 같습니다.' : ` 지난주에는 ${last}개였습니다.`;
  return `${now.week} 주의 AI 답 ${now.answers}개 중 ${count}개가 ${resort} 이름을 댔고, ${now.beginner[resort]}개가 초보에게 권했습니다.${change}`;
}

// 휴대폰 기울기
let live = false, seen = false;
const onTilt = e => { if (e.beta === null) return; seen = true; show(Math.abs(e.beta)) };
function stop() { live = false; removeEventListener('deviceorientation', onTilt); $('tilt').textContent = '폰 기울여 보기' }
$('tilt').onclick = async () => {
  if (live) return stop();
  try { const D = window.DeviceOrientationEvent; if (D?.requestPermission && await D.requestPermission() !== 'granted') throw new Error('denied') }
  catch { $('same').textContent = '기울기 센서가 막혀 있습니다. 위 그림을 위아래로 밀어 주세요.'; return }
  live = true; seen = false; $('tilt').textContent = '이 각도에서 멈추기'; addEventListener('deviceorientation', onTilt);
  setTimeout(() => { if (live && !seen) { stop(); $('same').textContent = '이 기기에는 기울기 센서가 없습니다. 위 그림을 위아래로 밀어 주세요.' } }, SENSOR_WAIT);
};
let from = null;
$('hill').onpointerdown = e => { stop(); from = [e.clientY, angle]; $('hill').setPointerCapture(e.pointerId) };
$('hill').onpointermove = e => { if (from) show(from[1] + (e.clientY - from[0]) / 5) };
$('hill').onpointerup = $('hill').onpointercancel = () => from = null;
$('hill').onkeydown = e => { const d = { ArrowUp: 1, ArrowRight: 1, ArrowDown: -1, ArrowLeft: -1 }[e.key]; if (d) { e.preventDefault(); stop(); show(angle + d) } };
$('mark').onclick = () => { stop(); setLimit(angle); $('next').scrollIntoView({ block: 'nearest', behavior: 'smooth' }) };
slopes.forEach(s => s.row.firstChild.onclick = () => stand(s.a));
document.querySelectorAll('[data-stand]').forEach(b => b.onclick = () => stand(+b.dataset.stand));

const friend = parseFloat(new URLSearchParams(location.search).get('friend'));
show(friend > 0 && friend <= MAX ? friend : limit ?? 10); drawLimit();
if (friend > 0 && friend <= MAX) $('same').textContent = `친구는 ${deg(friend)}까지 탈 수 있다고 합니다. 폰을 기울여 같은 각도로 서 보세요.`;
if (location.hash === '#next' && !$('next').hidden) $('next').scrollIntoView();
readAnswers();
