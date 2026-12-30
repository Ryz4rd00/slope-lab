// 기울기, 내 한계, 탈 순서. 저장은 이 휴대폰의 localStorage에만 한다.
import { $, HOME, MAX, NEAR, SENSOR_WAIT, compare, deg, make, memory, planeTilt, resort, root, send } from './common.js';
import { readAnswers } from './answers.js';
import { drawTrip, tripForm } from './trip.js';
import { setFlag, setUpQuiz } from './quiz.js';
import { openLens } from './lens.js';
import { closest, setUpHill, showMatch } from './hill.js';

const rows = [...document.querySelectorAll('#list li')];
const slopes = HOME ? [] : rows.map(r => ({ row: r, name: r.querySelector('b').textContent, a: +r.dataset.a, level: r.dataset.level, text: r.querySelector('em').textContent }));

const CALM = matchMedia('(prefers-reduced-motion:reduce)').matches, START = 10, OPENING_MS = 900;
let angle = START, limit = memory.read('slope-limit');
if (typeof limit !== 'number') limit = null;

// 부채: 슬로프마다 실제 각도로 선을 하나씩 긋는다
const fan = (HOME ? rows.flatMap(r => r.dataset.all.split(',').map((a, i) => [+a, r.dataset.levels[i]])) : slopes.map(s => [s.a, s.level])).map(([a, level]) => {
  const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
  path.setAttribute('d', 'M0 0H1200'); path.setAttribute('transform', `rotate(${a})`); path.setAttribute('class', 'l' + level);
  $('fan').append(path); return { a, path };
});
const mine = document.createElementNS('http://www.w3.org/2000/svg', 'path');
mine.setAttribute('d', 'M0 0H1200'); mine.setAttribute('class', 'mine');

const trees = [...document.querySelectorAll('#trees path')];
let quiz = null;
function leaveQuiz() { if (quiz?.on()) { quiz.end(); setFlag(GOAL, '레인보우1') } }
const GOAL = 29.7; // 용평 레인보우1, 공식 최대 경사
const under = (row, a) => row.dataset.all.split(',').filter(x => +x <= a).length;

function show(a) {
  angle = Math.max(0, Math.min(MAX, a));
  ['snow', 'skier'].forEach(id => $(id).setAttribute('transform', `translate(0 70) rotate(${angle})`));
  $('deg').textContent = !quiz?.on() ? Math.round(angle) + '°' : quiz.told() ? deg(angle) : '?°'; $('hill').setAttribute('aria-valuenow', Math.round(angle));
  fan.forEach(f => f.path.classList.toggle('hit', Math.abs(f.a - angle) <= NEAR / 2));
  document.body.style.setProperty('--at', angle / MAX);
  trees.forEach(t => t.setAttribute('transform', `translate(${t.dataset.x} ${70 + t.dataset.x * Math.tan(angle * Math.PI / 180)})`)); // 나무는 언제나 똑바로 선다
  if (HOME) {
    if (quiz?.on()) return; // 문제를 푸는 동안에는 답을 흘리지 않는다
    const like = closest(angle), there = Math.abs(angle - GOAL) <= NEAR;
    rows.forEach(r => r.querySelector('.can').textContent = `${Math.round(angle)}°까지 ${under(r, angle)} / ${r.dataset.all.split(',').length}개`);
    $('same').textContent = there ? `${deg(GOAL)}, 용평 레인보우1입니다. 가장 완만한 레인보우 파라다이스도 14.6° 중급이라 초보 연습용은 아닙니다.` : `${compare(angle)}. ${like.resort} ${like.name} 기울기이고, 여기까지 탈 수 있으면 ${rows.length}곳에서 ${rows.reduce((n, r) => n + under(r, angle), 0)}개를 탑니다.`;
    return;
  }
  const near = slopes.filter(s => Math.abs(s.a - angle) <= NEAR);
  slopes.forEach(s => s.row.classList.toggle('near', near.includes(s)));
  $('same').textContent = near.length ? `지금 이 기울기: ${near.slice(0, 4).map(s => s.name).join(', ')}${near.length > 4 ? ` 외 ${near.length - 4}개` : ''}` : '이 기울기의 슬로프는 여기 없습니다.';
}
function stand(a) { leaveQuiz(); stop(); show(a); scrollTo({ top: 0, behavior: CALM ? 'auto' : 'smooth' }) }

// 한계를 정한 뒤: 첫 화면은 AI 순서를 내 기울기 순서로 바꾸고, 스키장 화면은 탈 순서를 짠다
function setLimit(a) { limit = Math.round(a * 10) / 10; const kept = memory.write('slope-limit', limit); drawLimit(); if (!kept) $('next').append(make('p', { textContent: '이 브라우저는 저장을 막아 두어, 창을 닫으면 한계가 지워집니다.' })) }
function drawLimit() {
  if (limit === null) return;
  mine.setAttribute('transform', `rotate(${limit})`); $('fan').append(mine);
  $('next').hidden = false; $('next').replaceChildren(...(HOME ? homeNext() : resortNext()));
}
// 초보용 슬로프도 10° 안팎이라, 한계가 그보다 낮아도 10°로 센다
const BEGINNER_ANGLE = 10;
// AI가 초보에게 권한 답 가운데, 그 각도 안에 슬로프가 하나도 없는 스키장을 권한 답. 초급 슬로프가 지도에서 빠진 곳은 뺀다
function outOfReach() {
  const reach = Math.max(limit, BEGINNER_ANGLE), told = rows.filter(r => !('partial' in r.dataset)), sum = list => list.reduce((n, r) => n + +r.dataset.ai, 0);
  const missed = sum(told.filter(r => !under(r, reach)));
  return missed ? `AI가 초보에게 권한 ${sum(told)}번 중 ${missed}번은 ${deg(reach)} 안에 슬로프가 하나도 없는 스키장이었습니다. ` : '';
}
function homeNext() {
  const ranked = [...rows].sort((x, y) => under(y, limit) - under(x, limit) || Math.min(...x.dataset.all.split(',')) - Math.min(...y.dataset.all.split(',')));
  ranked.forEach((r, i) => { r.querySelector('.rank').textContent = i + 1; $('list').append(r) });
  $('listhead').textContent = `내 기울기 ${deg(limit)}로 다시 줄 세운 순서`;
  const best = ranked[0], count = under(best, limit), name = best.dataset.name;
  const kids = [make('h2', { textContent: count ? `${deg(limit)}까지라면 ${name}부터` : `${deg(limit)} 안에 드는 슬로프가 없습니다` })];
  if (!count) return [...kids, make('p', { textContent: '그림을 조금 더 기울여 다시 정해 보세요.' })];
  return [...kids, make('p', { textContent: `${deg(limit)}는 ${compare(limit)}. 내 한계 안에 슬로프가 ${count}개 있고, 첫 번에 탈 곳은 ${best.dataset.names.split('|')[0]}입니다. AI가 초보에게 권한 순서로는 ${best.dataset.airank}위인 곳입니다. ${outOfReach()}` }, best.querySelector('.gen').cloneNode(true)),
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
    make('div', { className: 'acts' }, shareButton(planOf(inside)), make('a', { className: 'go', href: map.map, target: '_blank', rel: 'noopener', textContent: '카카오맵 길찾기' }), ...(map.official ? [make('a', { className: 'go', href: map.official, target: '_blank', rel: 'noopener', textContent: '스키장 슬로프 안내' })] : [])), tripForm(resort, planOf(inside).map(s => `${s.name} ${s.text}`))];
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
  button.onclick = () => {
    const url = `${location.origin}${location.pathname}?friend=${limit}`;
    const text = plan ? `${resort}에서 이 순서로 타자: ${plan.map(s => `${s.name} ${s.text}`).join(', ')}` : `나는 ${deg(limit)}까지 탈 수 있어. ${compare(limit)}. 너는?`;
    send(button, text, url);
  };
  return button;
}

// 휴대폰 기울기
const STEADY = 0.6, STEADY_MS = 3000, FLAT = 1;
let live = false, seen = false, measuring = false, still = null;
function onTilt(e) {
  if (e.beta === null) return;
  seen = true; const now = planeTilt(e.beta, e.gamma); show(now);
  if (!measuring || now < FLAT) return;
  if (!still || Math.abs(now - still.a) > STEADY) { still = { a: now, since: Date.now() }; return }
  if (Date.now() - still.since >= STEADY_MS) { stop(); showMatch(angle); navigator.vibrate?.(80) }
}
function stop() { live = measuring = false; removeEventListener('deviceorientation', onTilt); $('tilt').textContent = '폰 기울여 보기'; if (HOME) $('measure').textContent = '언덕에 대고 재기' }
function noSensor(text) {
  const wasMeasuring = measuring; stop();
  if (quiz?.on()) { $('same').append(make('span', { textContent: text })); return }
  if (!wasMeasuring) { $('same').textContent = text; return }
  showMatch(angle); $('match').prepend(`${text} 지금은 그림의 기울기로 찾았습니다.`);
}
async function start(measure) {
  if (measure) leaveQuiz();
  if (live) return stop();
  measuring = measure; still = null;
  try { const D = window.DeviceOrientationEvent; if (D?.requestPermission && await D.requestPermission() !== 'granted') throw new Error('denied') }
  catch { return noSensor('기울기 센서가 막혀 있습니다. 위 그림을 위아래로 밀어 주세요.') }
  live = true; seen = false; if (!measure) moved();
  if (measure) $('measure').textContent = '그대로 3초 두세요'; else $('tilt').textContent = '이 각도에서 멈추기';
  addEventListener('deviceorientation', onTilt);
  setTimeout(() => { if (live && !seen) noSensor('이 기기에는 기울기 센서가 없습니다. 위 그림을 위아래로 밀어 주세요.') }, SENSOR_WAIT);
}
const chips = [...document.querySelectorAll('[data-limit]')];
const press = chip => chips.forEach(c => c.setAttribute('aria-pressed', c === chip));
// 다시 기울이면 정해 둔 급은 풀린다
const moved = () => { document.body.classList.add('moved'); document.body.classList.remove('settled'); press(null) };
$('tilt').onclick = () => start(false);
let from = null;
$('hill').onpointerdown = e => { if (quiz?.on()) return; stop(); moved(); from = [e.clientY, angle]; $('hill').setPointerCapture(e.pointerId) };
$('hill').onpointermove = e => { if (from) show(from[1] + (e.clientY - from[0]) / 5) };
$('hill').onpointerup = $('hill').onpointercancel = () => from = null;
$('hill').onkeydown = e => { const d = { ArrowUp: 1, ArrowRight: 1, ArrowDown: -1, ArrowLeft: -1 }[e.key]; if (d && !quiz?.on()) { e.preventDefault(); stop(); moved(); show(angle + d) } };
function settle(a) { leaveQuiz(); stop(); document.body.classList.add('settled'); show(Math.round(a * 10) / 10); setLimit(angle); $('next').scrollIntoView({ block: 'nearest', behavior: CALM ? 'auto' : 'smooth' }) }
$('mark').onclick = () => settle(angle);
if (HOME) $('lenshome').onclick = () => { stop(); openLens({ name: '용평 레인보우1', a: GOAL }, text => $('match').textContent = text) };
if (HOME) $('ridden').onchange = e => { if (e.target.value) moved(), settle(+e.target.value) };
chips.forEach(b => b.onclick = () => { moved(); settle(+b.dataset.limit); press(b) });
slopes.forEach(s => s.row.firstChild.onclick = () => stand(s.a));
document.querySelectorAll('[data-stand]').forEach(b => b.onclick = () => stand(+b.dataset.stand));

// 처음 열면 눈밭이 평지에서 10°까지 한 번 기운다. 누르거나 밀면 바로 그만둔다
function opening() {
  const began = performance.now(); let touched = false;
  ['pointerdown', 'keydown'].forEach(type => addEventListener(type, () => touched = true, { once: true, capture: true }));
  requestAnimationFrame(function frame(now) {
    if (touched || live || !quiz.on()) return;
    const t = Math.min(1, Math.max(0, now - began) / OPENING_MS);
    show(START * (1 - (1 - t) ** 3));
    if (t < 1) requestAnimationFrame(frame);
  });
}

setUpHill(() => start(true));
const friend = parseFloat(new URLSearchParams(location.search).get('friend'));
if (HOME && !(friend > 0)) quiz = setUpQuiz({ show, stop, calm: CALM, done: () => { setFlag(GOAL, '레인보우1'); show(angle); document.querySelector('.ridden').scrollIntoView({ block: 'center', behavior: CALM ? 'auto' : 'smooth' }) } });
if (HOME && !quiz?.on()) setFlag(GOAL, '레인보우1');
show(friend > 0 && friend <= MAX ? friend : quiz?.on() ? START : limit ?? START); drawLimit(); drawTrip();
if (quiz?.on() && !CALM) opening();
if (friend > 0 && friend <= MAX) $('same').textContent = `친구는 ${deg(friend)}까지 탈 수 있다고 합니다. 폰을 기울여 같은 각도로 서 보세요.`;
if (location.hash === '#next' && !$('next').hidden) $('next').scrollIntoView();
readAnswers();
