// Holiday greeting under the homepage hero (added by scripts.js during the
// holiday season, scripts/holiday.js): both teams' photos side by side under a
// festive overlay, with hanging ornaments and the club's greeting.
const PHOTOS = [
  {
    base: '/images/trophy-room/10u/gallery/midatlantic26-cc29e15b5f',
    alt: 'Rinx 10U Squirts on the ice with their Mid-Atlantic Fall Showcase championship banner',
    label: '10U Squirts',
  },
  {
    base: '/images/trophy-room/14u/gallery/643592259-18107317876695713-8014246371520777824-n-51591672b7',
    alt: 'Rinx 14U Bantam team photo on the ice',
    label: '14U Bantam',
  },
];

const ORNAMENT = (cls) => `
  <svg class="hb-ornament ${cls}" viewBox="0 0 40 110" aria-hidden="true" focusable="false">
    <line x1="20" y1="0" x2="20" y2="66" stroke="#e9d6a3" stroke-width="1.5"/>
    <rect x="15" y="62" width="10" height="8" rx="2" fill="#d9b45a"/>
    <circle cx="20" cy="86" r="17" fill="currentColor"/>
    <path d="M5 84 Q 20 78 35 84" stroke="#fff" stroke-opacity=".45" stroke-width="2.5" fill="none"/>
    <path d="M6 92 Q 20 98 34 92" stroke="#fff" stroke-opacity=".3" stroke-width="2" fill="none"/>
    <circle cx="13" cy="79" r="4" fill="#fff" fill-opacity=".55"/>
  </svg>`;

export default function decorate(block) {
  block.innerHTML = `
    <div class="hb-photos">
      ${PHOTOS.map((p) => `
        <figure class="hb-photo">
          <img src="${p.base}-800.webp" srcset="${p.base}-800.webp 800w, ${p.base}-1600.webp 1600w"
               sizes="(min-width: 900px) 50vw, 100vw" alt="${p.alt}" loading="lazy" decoding="async">
          <figcaption>${p.label}</figcaption>
        </figure>`).join('')}
    </div>
    ${ORNAMENT('hb-o1')}${ORNAMENT('hb-o2')}${ORNAMENT('hb-o3')}${ORNAMENT('hb-o4')}
    <div class="hb-content">
      <p class="hb-kicker"><span aria-hidden="true">&#10052;</span> Season&rsquo;s Greetings <span aria-hidden="true">&#10052;</span></p>
      <h2>Merry Christmas <span>&amp; Happy Holidays</span></h2>
      <p class="hb-from">from the Rinx Hockey Club</p>
    </div>`;
}
