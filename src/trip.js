// 스키 타러 가는 날: 휴대폰에 적어 두고, 탈 순서를 담은 달력 파일을 만든다. 알림은 전날 저녁 8시.
import { $, HOME, make, memory, root } from './common.js';

const DAY = 864e5, EVENING_BEFORE = '-PT4H';
const today = () => new Date().toLocaleDateString('sv-SE'); // 2026-12-28 꼴, 휴대폰 시간대 기준
const daysLeft = day => Math.round((Date.parse(day) - Date.parse(today())) / DAY);
const compact = day => day.replaceAll('-', '');
const escapeText = text => text.replace(/[\\;,]/g, '\\$&').replace(/\n/g, '\\n');

export function calendarFile(day, resort, plan, url) {
  const next = new Date(Date.parse(day) + DAY).toISOString().slice(0, 10);
  const about = `완만한 곳부터: ${plan.join(', ')}\n${url}`;
  return ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//slope-lab//KO', 'BEGIN:VEVENT', `UID:${compact(day)}-slope-lab`, `DTSTAMP:${compact(today())}T000000Z`,
    `DTSTART;VALUE=DATE:${compact(day)}`, `DTEND;VALUE=DATE:${compact(next)}`, `SUMMARY:${escapeText(`${resort} 스키`)}`, `DESCRIPTION:${escapeText(about)}`,
    'BEGIN:VALARM', 'ACTION:DISPLAY', `TRIGGER:${EVENING_BEFORE}`, `DESCRIPTION:${escapeText(`내일 ${resort}, 탈 순서 다시 보기`)}`, 'END:VALARM', 'END:VEVENT', 'END:VCALENDAR', ''].join('\r\n');
}

export function tripForm(resort, plan) {
  const saved = memory.read('slope-trip'), state = make('p', { role: 'status' });
  const input = make('input', { type: 'date', id: 'tripday', min: today(), value: saved?.resort === resort && daysLeft(saved.day) >= 0 ? saved.day : '' });
  const save = () => {
    if (!input.value || daysLeft(input.value) < 0) { state.textContent = '오늘이나 그 뒤의 날짜를 골라 주세요.'; return }
    memory.write('slope-trip', { day: input.value, resort, path: location.pathname });
    const file = new Blob([calendarFile(input.value, resort, plan, `${location.origin}${location.pathname}`)], { type: 'text/calendar' });
    make('a', { href: URL.createObjectURL(file), download: 'ski.ics' }).click();
    state.textContent = '달력 파일을 만들었습니다. 열면 전날 저녁 8시 알림과 함께 들어갑니다.';
  };
  return make('div', { className: 'trip' }, make('label', { htmlFor: 'tripday', textContent: '가는 날' }), make('div', { className: 'acts' }, input, make('button', { textContent: '달력에 담기', onclick: save })), state);
}

export function drawTrip() {
  const trip = memory.read('slope-trip');
  if (!HOME || !trip || !(daysLeft(trip.day) >= 0)) return;
  const left = daysLeft(trip.day);
  $('trip').hidden = false;
  $('trip').replaceChildren(make('a', { href: `${trip.path}#next`, textContent: left ? `${trip.resort} 가는 날까지 ${left}일, 탈 순서 보기` : `오늘 ${trip.resort}, 탈 순서 보기` }));
}
