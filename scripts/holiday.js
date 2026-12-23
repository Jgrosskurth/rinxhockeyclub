/**
 * Holiday look (header lights and Santa hat, hero snowfall) from Dec 1
 * through Jan 6. ?holiday=on / ?holiday=off previews it any time.
 * @param {Date} [now]
 * @returns {boolean}
 */
export default function holidaySeason(now = new Date()) {
  const force = new URLSearchParams(window.location.search).get('holiday');
  if (force === 'on' || force === 'off') return force === 'on';
  return now.getMonth() === 11 || (now.getMonth() === 0 && now.getDate() <= 6);
}
