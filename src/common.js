// 여러 파일이 같이 쓰는 것
export const $ = id => document.getElementById(id);
export const { root, resort } = document.body.dataset;
export const HOME = !resort, MAX = 40, NEAR = 1, SENSOR_WAIT = 1500;
export const deg = a => `${Math.round(a * 10) / 10}°`;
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
