// 카메라로 비춘 계단이나 에스컬레이터 위에 슬로프를 실제 각도로 겹친다. 영상은 이 휴대폰 밖으로 나가지 않는다.
import { SENSOR_WAIT, deg, make, sendPicture } from './common.js';

const RAD = Math.PI / 180, FAR = 4000, SHOT = 1080, SMOOTH = 0.2;
const SIGN = '"Black Han Sans", sans-serif', TEXT = '"Apple SD Gothic Neo", "Noto Sans KR", sans-serif';

/**
 * 화면의 수평이 실제 수평에서 돌아간 각. 폰을 세워 들었을 때 위쪽(중력 반대)이 화면 어디를 향하는지로 구한다
 * @param {number} beta @param {number} gamma @param {number} turned 화면 회전(0, 90, 180, 270)
 */
export function screenRoll(beta, gamma, turned) {
  const right = -Math.cos(beta * RAD) * Math.sin(gamma * RAD), top = Math.sin(beta * RAD);
  return Math.atan2(right, top) / RAD - turned;
}
const nearer = (from, to) => from + ((to - from + 540) % 360 - 180) * SMOOTH; // 떨림을 줄이고 짧은 쪽으로 돈다

/** 선 아래는 눈, 선 위에는 스키 타는 사람. 화면과 보낼 그림이 같은 함수를 쓴다 */
function paint(pen, width, height, { a, roll, side, x, y }) {
  const unit = Math.min(width, height) / 100;
  pen.save();
  pen.translate(x * width, y * height); pen.rotate(roll * RAD); pen.scale(side, 1); pen.rotate(a * RAD);
  pen.fillStyle = 'rgba(255, 255, 255, .45)'; pen.fillRect(-FAR, 0, FAR * 2, FAR * 2);
  pen.lineCap = pen.lineJoin = 'round';
  for (const [color, wide] of [['#fff', 2.6], ['#d9480f', 1.4]]) { pen.strokeStyle = color; pen.lineWidth = unit * wide; pen.beginPath(); pen.moveTo(-FAR, 0); pen.lineTo(FAR, 0); pen.stroke() }
  pen.scale(unit * .45, unit * .45); pen.translate(-23, -53);
  for (const [color, wide] of [['#fff', 9], ['#17212b', 4]]) {
    pen.strokeStyle = pen.fillStyle = color; pen.lineWidth = wide;
    pen.beginPath(); pen.arc(25, 7, 4.5, 0, 7); pen.fill(); pen.stroke();
    pen.stroke(new Path2D('M23 15l-7 13 10 8-4 12M20 20l13 6M2 50h42'));
  }
  pen.restore();
}

function photograph(video, view, name) {
  const width = SHOT, height = Math.round(SHOT * view.height / view.width), foot = 210;
  const canvas = make('canvas', { width, height: height + foot }), pen = canvas.getContext('2d');
  const fit = Math.max(width / video.videoWidth, height / video.videoHeight), w = video.videoWidth * fit, h = video.videoHeight * fit;
  pen.drawImage(video, (width - w) / 2, (height - h) / 2, w, h);
  paint(pen, width, height, view);
  pen.fillStyle = '#fff'; pen.fillRect(0, height, width, foot);
  pen.fillStyle = '#17212b'; pen.font = `72px ${SIGN}`; pen.fillText(`${name} ${deg(view.a)}`, 50, height + 95, width - 100);
  pen.font = `34px ${TEXT}`; pen.fillText('주황 선이 이 슬로프의 실제 각도입니다. 출처: GenRank.com', 50, height + 162, width - 100);
  return new Promise((done, fail) => canvas.toBlob(blob => blob ? done(blob) : fail(new Error('no image')), 'image/png'));
}

/** 아이폰은 단추를 누른 직후에만 센서 허락을 물을 수 있어 카메라보다 먼저 묻는다 */
async function allowTilt() {
  try { const D = window.DeviceOrientationEvent; return !D?.requestPermission || await D.requestPermission() === 'granted' } catch { return false }
}

/**
 * @param {{name: string, a: number}} slope
 * @param {(text: string) => void} fail 카메라를 못 열 때 알릴 말
 */
export async function openLens({ name, a }, fail) {
  const tiltAllowed = await allowTilt();
  let stream;
  try { stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' }, audio: false }) }
  catch (error) { return fail(error.name === 'NotAllowedError' ? '카메라가 막혀 있습니다. 브라우저 설정에서 카메라를 허락한 뒤 다시 누르세요.' : '이 기기에서는 카메라를 열 수 없습니다.') }

  let view = { a, roll: 0, side: 1, x: .5, y: .5 }, sensed = false, open = true;
  const video = make('video', { srcObject: stream, muted: true, autoplay: true, playsInline: true }), canvas = make('canvas');
  const hint = make('p', { textContent: '계단이나 에스컬레이터를 옆에서 비추고, 선을 밀어 맞추세요' });
  const shoot = make('button', { className: 'main', textContent: '찍어서 보내기' }), flip = make('button', { textContent: '좌우 바꾸기' }), close = make('button', { textContent: '닫기' });
  const box = make('dialog', { id: 'lens', ariaLabel: `${name}을 카메라에 겹치기` }, video, canvas,
    make('div', { className: 'told' }, make('b', { textContent: `${name} ${deg(a)}` }), hint), make('div', { className: 'acts' }, shoot, flip, close));

  const level = e => {
    if (e.beta === null) return;
    const roll = screenRoll(e.beta, e.gamma, screen.orientation?.angle ?? window.orientation ?? 0);
    view = { ...view, roll: sensed ? nearer(view.roll, roll) : roll }; sensed = true;
    box.dataset.roll = view.roll.toFixed(1);
  };
  const draw = () => {
    if (!open) return;
    const { clientWidth: width, clientHeight: height } = canvas, dense = window.devicePixelRatio || 1;
    if (canvas.width !== Math.round(width * dense) || canvas.height !== Math.round(height * dense)) Object.assign(canvas, { width: Math.round(width * dense), height: Math.round(height * dense) });
    const pen = canvas.getContext('2d'); pen.clearRect(0, 0, canvas.width, canvas.height);
    paint(pen, canvas.width, canvas.height, view);
    requestAnimationFrame(draw);
  };
  canvas.onpointerdown = e => canvas.setPointerCapture(e.pointerId);
  canvas.onpointermove = e => { if (canvas.hasPointerCapture(e.pointerId)) view = { ...view, x: e.offsetX / canvas.clientWidth, y: e.offsetY / canvas.clientHeight } };
  flip.onclick = () => view = { ...view, side: -view.side };
  shoot.onclick = () => sendPicture(shoot, () => photograph(video, { ...view, width: canvas.width, height: canvas.height }, name));
  close.onclick = () => box.close();
  box.onclose = () => { open = false; stream.getTracks().forEach(track => track.stop()); removeEventListener('deviceorientation', level); box.remove() };

  document.body.append(box); box.showModal();
  addEventListener('deviceorientation', level);
  setTimeout(() => { if (!sensed) hint.textContent = '기울기 센서를 쓸 수 없습니다. 폰을 똑바로 세우고 옆에서 비추세요' }, tiltAllowed ? SENSOR_WAIT : 0);
  video.play().catch(() => { hint.textContent = '화면을 한 번 누르면 카메라가 켜집니다'; canvas.addEventListener('click', () => video.play(), { once: true }) });
  draw();
}
