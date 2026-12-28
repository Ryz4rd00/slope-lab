// 잰 각도와 가장 가까운 슬로프 찾기, 보낼 그림 그리기, 이번 시즌 기록. 첫 화면에서만 쓴다.
import { $, HOME, MAX, deg, make, memory } from './common.js';

const CARD = 1080, HORIZON = 420, KEEP = 12, RAD = Math.PI / 180;
const slopes = HOME ? [...document.querySelectorAll('#list li')].flatMap(row => {
  const names = row.dataset.names.split('|');
  return row.dataset.all.split(',').map((a, i) => ({ a: +a, name: names[i], resort: row.dataset.name, told: row.dataset.ai, page: row.querySelector('.gen').href }));
}) : [];
let measured = null;

export const closest = angle => slopes.reduce((best, s) => Math.abs(s.a - angle) < Math.abs(best.a - angle) ? s : best);

export function showMatch(angle) {
  const slope = closest(angle);
  measured = { angle: Math.round(angle * 10) / 10, slope };
  $('match').replaceChildren(make('b', { textContent: `${deg(angle)}, ${slope.resort} ${slope.name}` }),
    ` 이 슬로프에서 가장 가파른 100m는 ${deg(slope.a)}입니다. `,
    make('a', { href: slope.page, textContent: `AI가 초보에게 권한 답 ${slope.told}개` }));
  $('send').hidden = false;
}

function drawCard(place, { angle, slope }) {
  const canvas = make('canvas', { width: CARD, height: CARD }), pen = canvas.getContext('2d');
  const style = getComputedStyle(document.documentElement), color = name => style.getPropertyValue(name).trim();
  const drop = CARD * Math.tan(Math.min(angle, MAX) * RAD);
  const write = (text, x, y, size, font = 'Apple SD Gothic Neo, Noto Sans KR, sans-serif', max = CARD - 140) => { pen.font = `${size}px ${font}`; pen.fillText(text, x, y, max) };
  pen.fillStyle = color('--sky'); pen.fillRect(0, 0, CARD, CARD);
  pen.fillStyle = '#fff'; pen.beginPath(); pen.moveTo(0, HORIZON); pen.lineTo(CARD, HORIZON + drop); pen.lineTo(CARD, CARD); pen.lineTo(0, CARD); pen.fill();
  pen.strokeStyle = pen.fillStyle = color('--ink'); pen.lineWidth = 10; pen.beginPath(); pen.moveTo(0, HORIZON); pen.lineTo(CARD, HORIZON + drop); pen.stroke();
  for (const [x, size] of [[110, 90], [240, 66], [860, 80]]) { // 나무는 언제나 똑바로 선다
    const y = HORIZON + x * Math.tan(Math.min(angle, MAX) * RAD);
    pen.beginPath(); pen.moveTo(x, y - size * 1.7); pen.lineTo(x + size * .4, y - 6); pen.lineTo(x - size * .4, y - 6); pen.fill();
  }
  const sign = '"Black Han Sans", sans-serif';
  write(place, 70, 130, 72, sign);
  pen.textAlign = 'right'; write(`${Math.round(angle)}°`, CARD - 60, 380, 250, sign); pen.textAlign = 'left';
  write('이 기울기의 슬로프', 70, CARD - 190, 40);
  write(`${slope.resort} ${slope.name}`, 70, CARD - 110, 76, sign);
  write(document.querySelector('link[rel=canonical]').href.replace(/^https?:\/\//, ''), 70, CARD - 50, 32);
  return new Promise((done, fail) => canvas.toBlob(blob => blob ? done(blob) : fail(new Error('no image')), 'image/png'));
}

async function sendCard() {
  const place = $('place').value.trim() || '우리 동네 언덕';
  $('cardstate').textContent = '그림을 그리는 중입니다.';
  try {
    await document.fonts.load('72px "Black Han Sans"', place);
    const file = new File([await drawCard(place, measured)], 'slope.png', { type: 'image/png' });
    memory.write('slope-found', [...(memory.read('slope-found') || []), { place, a: measured.angle, like: `${measured.slope.resort} ${measured.slope.name}` }].slice(-KEEP));
    drawSeason();
    if (navigator.canShare?.({ files: [file] })) { await navigator.share({ files: [file] }); $('cardstate').textContent = '보냈습니다.'; return }
    const link = make('a', { href: URL.createObjectURL(file), download: 'slope.png' });
    link.click(); $('cardstate').textContent = '이 브라우저는 바로 보내기를 지원하지 않아 그림을 내려받았습니다.';
  } catch (error) {
    $('cardstate').textContent = error.name === 'AbortError' ? '보내지 않았습니다. 잰 곳은 아래 기록에 남겼습니다.' : '그림을 만들지 못했습니다. 다시 눌러 주세요.';
  }
}

export function drawSeason() {
  if (!HOME) return;
  const rides = memory.read('slope-rides') || [], found = memory.read('slope-found') || [];
  if (!rides.length && !found.length) return;
  const done = rides.filter(r => r.ok), top = done.length ? done.reduce((x, y) => y.a > x.a ? y : x) : null;
  const line = (name, a, note) => make('li', {}, make('b', { textContent: name }), make('em', { textContent: deg(a) }), make('small', { textContent: note }));
  $('season').hidden = false;
  $('season').replaceChildren(make('h2', { textContent: top ? `지금까지 가장 가파르게 탄 곳은 ${deg(top.a)}` : '내가 서 본 기울기' }),
    make('ul', { className: 'log' }, ...rides.toReversed().map(r => line(`${r.resort} ${r.name}`, r.a, `${r.day}, ${r.ok ? '할 만했음' : '무서웠음'}`)),
      ...found.toReversed().map(f => line(f.place, f.a, `비슷한 슬로프: ${f.like}`))),
    make('p', { className: 'src', textContent: '이 휴대폰에만 남습니다.' }));
}

export function setUpHill(startMeasuring) {
  if (!HOME) return;
  $('measure').onclick = startMeasuring;
  $('card').onclick = sendCard;
  drawSeason();
}
