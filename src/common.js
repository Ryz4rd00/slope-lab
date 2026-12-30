// 여러 파일이 같이 쓰는 것
export const $ = id => document.getElementById(id);
export const { root, resort } = document.body.dataset;
export const HOME = !resort, MAX = 40, NEAR = 1, SENSOR_WAIT = 1500;
export const deg = a => `${Math.round(a * 10) / 10}°`;
// 매일 지나는 경사의 법정 상한. 어떤 각도든 이 가운데 가장 가까운 것에 견준다
export const everyday = JSON.parse($('everyday-data').textContent);
export const nearestEveryday = a => everyday.reduce((best, e) => Math.abs(e.a - a) < Math.abs(best.a - a) ? e : best);
export function compare(a) {
  const like = nearestEveryday(a), gap = a - like.a;
  return Math.abs(gap) <= NEAR ? `${like.n}만큼 가파릅니다` : `${like.n}보다 ${deg(Math.abs(gap))} ${gap > 0 ? '가파릅니다' : '완만합니다'}`;
}
export const make = (tag, props = {}, ...kids) => { const el = Object.assign(document.createElement(tag), props); el.append(...kids); return el };

export const memory = {
  read(key) { try { return JSON.parse(localStorage.getItem(key)) } catch { return null } },
  write(key, value) { try { localStorage.setItem(key, JSON.stringify(value)); return true } catch { return false } },
};

// 폰 면이 수평과 이루는 각. 가로로 눕히든 세로로 눕히든 같다
export function planeTilt(beta, gamma) {
  const rad = Math.PI / 180;
  return Math.acos(Math.min(1, Math.abs(Math.cos(beta * rad) * Math.cos(gamma * rad)))) / rad;
}

// 공유 창이 없으면 복사하고, 복사도 막히면 주소를 보여 준다
export async function send(button, text, url) {
  try { if (navigator.share) await navigator.share({ text, url }); else { await navigator.clipboard.writeText(`${text}\n${url}`); button.textContent = '복사했습니다' } }
  catch (error) { if (error.name !== 'AbortError') button.after(make('input', { value: url, readOnly: true, ariaLabel: '보낼 주소' })) }
}

// 그림 보내기가 안 되는 브라우저에서는 내려받는다
export async function sendPicture(button, draw) {
  const label = button.textContent;
  button.textContent = '그리는 중';
  try {
    const file = new File([await draw()], 'slope.png', { type: 'image/png' });
    if (navigator.canShare?.({ files: [file] })) { await navigator.share({ files: [file] }); button.textContent = label; return }
    make('a', { href: URL.createObjectURL(file), download: 'slope.png' }).click(); button.textContent = '그림을 내려받았습니다';
  } catch (error) { button.textContent = error.name === 'AbortError' ? label : '그리지 못했습니다. 다시 누르기' }
}
