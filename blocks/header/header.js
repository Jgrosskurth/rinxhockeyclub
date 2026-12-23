// Roster / Schedule / Stats / Standings, each opening to the two teams.
const SECTIONS = [
  { label: 'Roster', path: '/roster' },
  { label: 'Schedule', path: '/schedule' },
  { label: 'Stats', path: '/stats' },
  { label: 'Standings', path: '/standings' },
];
const TEAM_PAGES = [
  { label: '10U Squirts', suffix: '' },
  { label: '14U Bantam', suffix: '-14u' },
];

const sectionMenu = ({ label, path }) => `
        <div class="nav-dropdown">
          <button class="nav-dropdown-toggle">${label} <span class="nav-plus">+</span></button>
          <div class="nav-dropdown-menu">
            ${TEAM_PAGES.map((t) => `<a href="${path}${t.suffix}">${t.label}</a>`).join('')}
          </div>
        </div>`;

// Holiday look (string of lights along the top, Santa hat on the logo) from
// Dec 1 through Jan 6. ?holiday=on / ?holiday=off previews it any time.
function holidaySeason(now = new Date()) {
  const force = new URLSearchParams(window.location.search).get('holiday');
  if (force === 'on' || force === 'off') return force === 'on';
  return now.getMonth() === 11 || (now.getMonth() === 0 && now.getDate() <= 6);
}

// --i staggers each bulb's animation so the twinkle chases along the string.
const LIGHTS = `<div class="holiday-lights" aria-hidden="true">${
  Array.from({ length: 48 }, (_, i) => `<i style="--i:${i}"></i>`).join('')}</div>`;

const SANTA_HAT = `
  <svg class="holiday-hat" viewBox="0 0 64 48" aria-hidden="true" focusable="false">
    <path d="M7 34 C 10 16 24 4 42 5 C 54 6 60 14 59 27 C 55 21 49 18 43 19 C 47 24 49 29 50 34 Z" fill="#d61f26"/>
    <path d="M42 5 C 54 6 60 14 59 27 C 56 23 52 20 47 19 C 50 14 48 8 42 5 Z" fill="#a3151b"/>
    <rect x="2" y="30" width="54" height="12" rx="6" fill="#fff"/>
    <rect x="2" y="37" width="54" height="5" rx="2.5" fill="#e3e8ef"/>
    <circle cx="58" cy="31" r="6" fill="#fff"/>
    <circle cx="59.5" cy="32.5" r="3" fill="#e3e8ef"/>
  </svg>`;

export default function decorate(block) {
  const holiday = holidaySeason();
  block.classList.toggle('holiday', holiday);
  block.innerHTML = `
    ${holiday ? LIGHTS : ''}
    <div class="header-inner">
      <div class="header-logo" onclick="window.location.href='/'">
        <span class="header-mark">
          <img src="/icons/rinx-header-128.webp" alt="Rinx Hockey Club" width="68" height="68"
               onerror="this.style.display='none'">
          ${holiday ? SANTA_HAT : ''}
        </span>
        <div class="header-text">
          <span class="header-title">Rinx Hockey Club</span>
          <span class="header-subtitle">Tier III/A &bull; NY Travel Hockey &bull; LIAHL</span>
        </div>
      </div>

      <button class="hamburger" id="hamburger" aria-label="Menu">
        <span></span><span></span><span></span>
      </button>

      <nav class="header-nav" id="header-nav">
        <a href="/">Home</a>
        ${SECTIONS.map(sectionMenu).join('')}
        <a href="/tournaments">Tournaments</a>
        <a href="/trophy-room">Awards</a>
        <a href="/sponsors">Sponsors</a>
        <a href="/clinics">Clinics</a>
        <a href="/contact">Contact</a>
        <a href="https://rinxspring2026.itemorder.com/shop/home/" target="_blank" class="nav-shop">Shop Merch</a>
      </nav>
    </div>
  `;

  const hamburger = block.querySelector('#hamburger');
  const nav = block.querySelector('#header-nav');
  hamburger.addEventListener('click', () => nav.classList.toggle('open'));

  const path = window.location.pathname.replace(/\/$/, '') || '/';
  block.querySelectorAll('nav a').forEach((a) => {
    const href = a.getAttribute('href');
    if (href === path || (path === '' && href === '/')) a.classList.add('active');
  });
  // A menu is highlighted while you're on one of its pages.
  block.querySelectorAll('.nav-dropdown').forEach((d) => {
    if (d.querySelector('a.active')) d.querySelector('.nav-dropdown-toggle').classList.add('active');
  });

  // Dropdown toggles
  block.querySelectorAll('.nav-dropdown-toggle').forEach((toggle) => {
    toggle.addEventListener('click', () => {
      const dropdown = toggle.closest('.nav-dropdown');
      const wasOpen = dropdown.classList.contains('open');
      // Close all other dropdowns
      block.querySelectorAll('.nav-dropdown').forEach((d) => d.classList.remove('open'));
      if (!wasOpen) dropdown.classList.add('open');
    });
  });
}
