// 답한 뒤 보낼 그림: 매일 지나는 경사 위에 실제 슬로프를 겹쳐 한 장으로 그린다
import { make } from './common.js';

const SIZE = 1080, TOP = 430, STEP = 72, STEPPED = ['escalator', 'stairs'];
const SIGN = '"Black Han Sans", sans-serif', TEXT = '"Apple SD Gothic Neo", "Noto Sans KR", sans-serif';
const drop = (a, x) => x * Math.tan(a * Math.PI / 180);

function wrap(pen, text, width) {
  return text.split(' ').reduce((lines, word) => {
    const longer = `${lines.at(-1)} ${word}`.trim();
    return pen.measureText(longer).width <= width ? [...lines.slice(0, -1), longer] : [...lines, word];
  }, ['']);
}
function trace(pen, { id, a }) {
  pen.beginPath(); pen.moveTo(0, TOP);
  if (!STEPPED.includes(id)) { pen.lineTo(SIZE, TOP + drop(a, SIZE)); return }
  for (let x = 0; x < SIZE; x += STEP) { pen.lineTo(x + STEP, TOP + drop(a, x)); pen.lineTo(x + STEP, TOP + drop(a, x + STEP)) }
}

/** @param {{name: string, a: number, text: string, quote: string, ai: string, like: {id: string, n: string, a: number}, said: string}} slope */
export async function drawCompare({ name, a, text, quote, ai, like, said }) {
  await document.fonts.load(`72px "Black Han Sans"`, name + said);
  const canvas = make('canvas', { width: SIZE, height: SIZE }), pen = canvas.getContext('2d');
  const style = getComputedStyle(document.documentElement), color = key => style.getPropertyValue(key).trim();
  const write = (words, x, y, size, font) => { pen.font = `${size}px ${font}`; pen.fillText(words, x, y, SIZE - 2 * 60) };
  pen.fillStyle = color('--sky'); pen.fillRect(0, 0, SIZE, SIZE);
  pen.fillStyle = '#fff'; pen.beginPath(); pen.moveTo(0, TOP); pen.lineTo(SIZE, TOP + drop(a, SIZE)); pen.lineTo(SIZE, SIZE); pen.lineTo(0, SIZE); pen.fill();
  pen.strokeStyle = color('--flag'); pen.lineWidth = 8; trace(pen, like); pen.stroke();
  pen.strokeStyle = color('--ink'); pen.lineWidth = 12; pen.beginPath(); pen.moveTo(0, TOP); pen.lineTo(SIZE, TOP + drop(a, SIZE)); pen.stroke();
  pen.fillStyle = color('--soft'); pen.font = `36px ${TEXT}`;
  wrap(pen, `AI(${ai.split(',')[0]})가 한 말: “${quote}”`, SIZE - 120).slice(0, 3).forEach((line, i) => pen.fillText(line, 60, 90 + i * 50));
  pen.fillStyle = color('--ink'); pen.textAlign = 'right'; write(text.replace('약 ', ''), SIZE - 60, 400, 150, SIGN); pen.textAlign = 'left';
  pen.fillStyle = '#fff'; pen.fillRect(0, SIZE - 250, SIZE, 250);
  pen.fillStyle = color('--ink'); write(name, 60, SIZE - 170, 60, SIGN); write(said, 60, SIZE - 92, 60, SIGN);
  pen.fillStyle = color('--soft'); write(`주황 선은 ${like.n}(${like.a}°). 출처: GenRank.com`, 60, SIZE - 36, 32, TEXT);
  return new Promise((done, fail) => canvas.toBlob(blob => blob ? done(blob) : fail(new Error('no image')), 'image/png'));
}
