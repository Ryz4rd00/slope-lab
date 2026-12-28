// GenRank 답 집계(claims.json)를 읽는다. 느림, 실패, 빈 결과, 오래된 자료를 저마다 화면에 적는다.
import { $, HOME, make, memory, resort, root } from './common.js';

const SLOW = 2500, GIVE_UP = 10000, STALE_DAYS = 14, DAY = 864e5;

// 늦거나 실패하면 화면에 적고, 페이지에 들어 있는 지난 집계를 그대로 둔다
export async function readAnswers() {
  const state = $('aistate'), kept = state.dataset.kept ??= state.textContent, stopper = new AbortController();
  state.textContent = '이번 주 AI 답을 읽는 중입니다.';
  const slow = setTimeout(() => state.textContent = `연결이 느립니다. 그동안 ${document.body.dataset.week} 주 집계를 보세요. ${kept}`, SLOW), giveUp = setTimeout(() => stopper.abort(), GIVE_UP);
  try {
    const reply = await fetch(`${root}claims.json`, { signal: stopper.signal, cache: 'no-cache' });
    if (!reply.ok) throw new Error(reply.status);
    const data = await reply.json(), [now, before] = data.weekly;
    if (!now?.answers) { state.textContent = `이번 주에는 아직 AI 답이 없습니다. ${kept}`; return }
    state.textContent = HOME ? homeWeek(now) : resortWeek(now, before);
    if (HOME) sinceLastVisit(data);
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

// 다시 온 사람에게: 지난번에 본 주 뒤로 새로 나온 AI 답만 센다
function sinceLastVisit(data) {
  const seen = memory.read('slope-seen');
  memory.write('slope-seen', data.week);
  const fresh = seen ? data.weekly.filter(w => w.week > seen) : [];
  if (!fresh.length) return;
  const total = fresh.reduce((n, w) => n + w.answers, 0);
  const told = Object.keys(fresh[0].beginner).map(r => [r, fresh.reduce((n, w) => n + w.beginner[r], 0)]).filter(([, n]) => n).sort((x, y) => y[1] - x[1]);
  $('since').hidden = false;
  $('since').textContent = `지난번에 ${seen} 주까지 보셨습니다. 그 뒤 AI 답이 ${total}개 늘었고, ${told.length ? `초보에게 새로 권한 곳은 ${told.map(([r, n]) => `${r} ${n}번`).join(', ')}입니다.` : '초보에게 새로 권한 곳은 없습니다.'}`;
}
