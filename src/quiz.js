// 첫 화면 문제: AI가 한 말만 읽고 매일 지나는 경사 가운데 하나를 누르면, 그 경사와 실제 슬로프를 그림에 겹친다
import { drawCompare } from './card.js';
import { openLens } from './lens.js';
import { $, compare, deg, everyday, make, memory, nearestEveryday, send, sendPicture } from './common.js';

const FLAG_X = 206, REVEAL_MS = 900, FAR = 1200, STEP = 26, LABEL_X = 250, CLOSE = 3, STEPPED = ['escalator', 'stairs'];
const { told, items } = $('quiz') ? JSON.parse($('quiz').textContent) : { told: '', items: [] };
const version = 'everyday|' + items.map(q => q.quote + q.a).join('|'); // AI 답이 바뀌면 새 문제로 본다
const down = (a, x) => x * Math.tan(a * Math.PI / 180);

export function setFlag(a, name) {
  $('goalline').setAttribute('transform', `rotate(${a})`);
  $('flag').setAttribute('transform', `translate(${FLAG_X} ${down(a, FLAG_X)})`);
  $('flag').querySelector('text').textContent = name;
}

// 에스컬레이터와 계단은 디딤판까지, 나머지는 곧은 선으로 긋는다
function outline({ id, a }) {
  if (!STEPPED.includes(id)) return `M0 0L${FAR} ${down(a, FAR)}`;
  return 'M0 0' + Array.from({ length: Math.ceil(FAR / STEP) }, () => `h${STEP}v${down(a, STEP)}`).join('');
}

function question(q, index, friend) {
  const line = friend ? ` 친구는 ${friend.n}만큼이라고 했습니다.` : '';
  return [make('span', { className: 'ai' }, `${index + 1}/${items.length} AI가 한 말: “${q.quote}” `, make('cite', { textContent: q.ai })), make('b', { textContent: `${q.ask} 어디만큼 가파를까요?${line}` })];
}

/** hands: { show(a), stop(), calm, done() } */
export function setUpQuiz(hands) {
  const params = new URLSearchParams(location.search), sent = items.findIndex(q => q.name === params.get('q'));
  let index = Math.max(0, sent), on = items.length > 0 && (sent >= 0 || memory.read('slope-quiz') !== version), right = 0, asked = 0;
  let friend = sent >= 0 ? everyday.find(e => e.id === params.get('pick')) : undefined;
  const acts = $('quizacts');

  function ask() {
    document.body.classList.remove('told', 'moved');
    $('same').replaceChildren(...question(items[index], index, friend));
    $('tiltacts').prepend($('tilt'));
    acts.replaceChildren(...everyday.map(e => make('button', { className: 'pick', textContent: e.n, onclick: () => answer(e) })));
  }
  function answer(pick) {
    const q = items[index], hit = nearestEveryday(q.a) === pick;
    asked += 1; right += hit;
    const last = asked >= items.length;
    hands.stop();
    document.body.classList.add('told');
    setFlag(q.a, q.name);
    $('guessed').setAttribute('d', outline(pick));
    $('gap').setAttribute('d', `M0 0L${FAR} ${down(pick.a, FAR)}V${down(q.a, FAR)}z`);
    const apart = Math.abs(pick.a - q.a) > CLOSE; // 두 선이 겹치면 이름표를 달지 않는다
    $('picked').textContent = apart ? pick.n : '';
    $('picked').setAttribute('transform', `translate(${LABEL_X - (pick.a > q.a ? 110 : 0)} ${down(pick.a, LABEL_X) + 24})`);
    slide(pick.a, q.a);
    $('same').replaceChildren(make('b', { className: 'real', textContent: `${q.text}, ${compare(q.a)}` }),
      make('span', { textContent: `${hit ? '맞혔습니다' : `고른 답은 ${pick.n}, ${deg(pick.a)}입니다`}${friend ? `. 친구 답은 ${friend.n}` : ''}. ${q.level} 슬로프이고, ${q.how}입니다. ${q.more}${last ? ` ${asked}문제 중 ${right}개를 맞혔습니다. ${told}` : ''}` }));
    const dare = make('button', { textContent: '친구에게 문제 내기' });
    dare.onclick = () => send(dare, `AI가 “${q.quote}”라고 했어. ${q.name}, 나는 ${pick.n}만큼 가파르다고 봤는데 너는?`, `${location.origin}${location.pathname}?${new URLSearchParams({ q: q.name, pick: pick.id })}`);
    const go = last ? make('button', { className: 'main', textContent: '내가 탈 곳 찾기', onclick: finish }) : make('button', { className: 'main', textContent: '다음 문제', onclick: next });
    const picture = make('button', { textContent: '그림으로 보내기' });
    picture.onclick = () => sendPicture(picture, () => drawCompare({ name: q.name, a: q.a, text: q.text, quote: q.quote, ai: q.ai, like: nearestEveryday(q.a), said: compare(q.a) }));
    const lens = make('button', { id: 'lensopen', textContent: '카메라로 계단에 겹쳐 보기' });
    lens.onclick = () => { hands.stop(); openLens(q, text => $('same').append(make('span', { textContent: ` ${text}` }))) };
    acts.replaceChildren(go, dare, lens, picture, $('tilt')); go.focus({ preventScroll: true });
  }
  function slide(start, end) {
    if (hands.calm) return hands.show(end);
    const began = performance.now(), shown = index;
    requestAnimationFrame(function frame(now) {
      if (!on || index !== shown || !document.body.classList.contains('told')) return;
      const t = Math.min(1, Math.max(0, now - began) / REVEAL_MS);
      hands.show(start + (end - start) * (1 - (1 - t) ** 3));
      if (t < 1) requestAnimationFrame(frame);
    });
  }
  function next() { hands.stop(); index = (index + 1) % items.length; friend = undefined; ask(); hands.show(10) }
  function finish() { memory.write('slope-quiz', version); end(); hands.done() }
  function end() {
    if (!on) return;
    on = false; $('tiltacts').prepend($('tilt')); document.body.classList.remove('quiz', 'told'); acts.hidden = true;
  }
  if (on) { document.body.classList.add('quiz'); acts.hidden = false; ask() }
  return { on: () => on, told: () => document.body.classList.contains('told'), end };
}
