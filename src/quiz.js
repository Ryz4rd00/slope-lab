// 첫 화면 문제: AI가 한 말만 읽고 기울기를 맞히면, 내 답과 실제 각도의 차이를 그림에 펼친다
import { $, MAX, NEAR, deg, make, memory, send } from './common.js';

const FLAG_X = 236, REVEAL_MS = 900;
const { told, items } = $('quiz') ? JSON.parse($('quiz').textContent) : { told: '', items: [] };
const version = items.map(q => q.quote + q.a).join('|'); // AI 답이 바뀌면 새 문제로 본다
const down = (a, x) => x * Math.tan(a * Math.PI / 180);

export function setFlag(a, name) {
  $('goalline').setAttribute('transform', `rotate(${a})`);
  $('flag').setAttribute('transform', `translate(${FLAG_X} ${down(a, FLAG_X)})`);
  $('flag').querySelector('text').textContent = name;
}

function question(q, index, friend) {
  const line = friend === null ? '기울여서 맞혀 보세요.' : `친구는 ${deg(friend)}라고 했습니다. 기울여서 맞혀 보세요.`;
  return [make('span', { className: 'ai' }, `${index + 1}/${items.length} AI가 한 말: “${q.quote}” `, make('cite', { textContent: q.ai })), make('b', { textContent: `${q.ask} 몇 도일까요? ${line}` })];
}
function verdict(gap) {
  if (Math.abs(gap) <= NEAR) return '맞혔습니다.';
  return `${deg(Math.abs(gap))} ${gap > 0 ? '덜' : '더'} 가파르게 봤습니다.`;
}

/** hands: { angle(), show(a), stop(), calm, done() } */
export function setUpQuiz(hands) {
  const params = new URLSearchParams(location.search), sent = items.findIndex(q => q.name === params.get('q')), theirs = parseFloat(params.get('g'));
  const invited = sent >= 0 && theirs >= 0 && theirs <= MAX;
  let index = Math.max(0, sent), on = items.length > 0 && (invited || memory.read('slope-quiz') !== version), misses = [], friend = invited ? theirs : null;
  const acts = $('quizacts');

  function ask() {
    document.body.classList.remove('told', 'moved');
    $('same').replaceChildren(...question(items[index], index, friend));
    acts.replaceChildren(make('button', { id: 'guess', textContent: '이 기울기 같아요', onclick: answer }));
  }
  function answer() {
    const q = items[index], guess = hands.angle(), gap = q.a - guess, last = misses.length + 1 >= items.length;
    hands.stop(); misses = [...misses, Math.abs(gap)];
    document.body.classList.add('told');
    setFlag(q.a, q.name.split(' ').slice(1).join(' '));
    $('guessed').setAttribute('transform', `rotate(${guess})`);
    $('gap').setAttribute('d', `M0 0L1200 ${down(guess, 1200)}V${down(q.a, 1200)}z`);
    slide(guess, q.a);
    const mean = misses.reduce((sum, m) => sum + m, 0) / misses.length;
    $('same').replaceChildren(make('b', { className: 'real', textContent: `${q.text}입니다` }), make('b', { className: 'gap', textContent: verdict(gap) }),
      make('span', { textContent: `내 답 ${deg(guess)}${friend === null ? '' : `, 친구 답 ${deg(friend)}`}. ${q.level} 슬로프이고, ${q.how}입니다.${last ? ` 문제 ${misses.length}개에서 평균 ${deg(mean)} 빗나갔습니다. ${told}` : ''}` }));
    const dare = make('button', { textContent: '친구에게 문제 내기' });
    dare.onclick = () => send(dare, `AI가 “${q.quote}”라고 했어. ${q.name}, 나는 ${deg(guess)}라고 봤는데 너는?`, `${location.origin}${location.pathname}?${new URLSearchParams({ q: q.name, g: Math.round(guess * 10) / 10 })}`);
    const go = last ? make('button', { className: 'main', textContent: '내가 탈 곳 찾기', onclick: finish }) : make('button', { className: 'main', textContent: '다음 문제', onclick: next });
    acts.replaceChildren(go, dare); go.focus({ preventScroll: true });
  }
  function slide(start, end) {
    if (hands.calm) return hands.show(end);
    const began = performance.now(), asked = index;
    requestAnimationFrame(function frame(now) {
      if (!on || index !== asked || !document.body.classList.contains('told')) return;
      const t = Math.min(1, Math.max(0, now - began) / REVEAL_MS);
      hands.show(start + (end - start) * (1 - (1 - t) ** 3));
      if (t < 1) requestAnimationFrame(frame);
    });
  }
  function next() { index = (index + 1) % items.length; friend = null; hands.show(10); ask() }
  function finish() { memory.write('slope-quiz', version); end(); hands.done() }
  function end() {
    if (!on) return;
    on = false; document.body.classList.remove('quiz', 'told'); acts.hidden = true;
  }
  if (on) { document.body.classList.add('quiz'); acts.hidden = false; ask() }
  return { on: () => on, told: () => document.body.classList.contains('told'), end };
}
