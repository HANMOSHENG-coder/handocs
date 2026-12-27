'use strict';
// Shared vector artwork. Individual moving parts stay separate so the paper can pass
// behind the folder lip and the scan light can follow each device's glass.
(() => {
  const gradient = (name, colors, direction='x2="0" y2="1"') =>
    `<linearGradient id="${name}" ${direction}>${colors.split(' ').map((color,i,a) =>
      `<stop offset="${i/(a.length-1)}" stop-color="#${color}"/>`).join('')}</linearGradient>`
  const diagonal='x2=".8" y2="1"', horizontal='x2="1" y2="0"'
  const svg=document.createElementNS('http://www.w3.org/2000/svg','svg')
  svg.setAttribute('width',0)
  svg.setAttribute('height',0)
  svg.setAttribute('aria-hidden','true')
  svg.setAttribute('class','artbook')
  svg.innerHTML=`<defs>
    ${gradient('sun','ffb347 ff7527 f24213',diagonal)}
    ${gradient('lip','ffdc80 ffaa44 ff7a22 ff531a',diagonal)}
    ${gradient('pocket','ffaf45 fc5b18 d73c0c')}
    ${gradient('snow','ffffff ffffff f4f7fc e7ebf4',diagonal)}
    ${gradient('pearl','fdfefe e2eaf5 adbacc')}
    ${gradient('aluminum','9cabbf e4eaf2 f1f6fc acb8cf',horizontal)}
    ${gradient('steel','e5ecf5 b2bfd0 ffffff b5bfd3')}
    ${gradient('frame','475369 172236 344053',diagonal)}
    ${gradient('glass','c1dbff 91b7f9 6290ea 4069cf',diagonal)}
    ${gradient('glass2','d6efff 95d6fe 6aafff 4983ef',diagonal)}
    ${gradient('jade','52e5b5 23be8b 069a6e',diagonal)}
    <radialGradient id="shade"><stop stop-color="#233052" stop-opacity=".29"/><stop offset=".58" stop-color="#4c648d" stop-opacity=".12"/><stop offset="1" stop-color="#536f9f" stop-opacity="0"/></radialGradient>
    <radialGradient id="apricot"><stop stop-color="#fa6f13" stop-opacity=".38"/><stop offset="1" stop-color="#ff8431" stop-opacity="0"/></radialGradient>
    <radialGradient id="afterglow"><stop stop-color="#33edb3" stop-opacity=".3"/><stop offset="1" stop-color="#2bda9f" stop-opacity="0"/></radialGradient>
    <linearGradient id="shine" x2="0" y2="1"><stop stop-color="white" stop-opacity=".6"/><stop offset="1" stop-color="white" stop-opacity="0"/></linearGradient>
    <linearGradient id="light" x2="0" y2="1"><stop stop-color="#71ffe3" stop-opacity="0"/><stop offset="1" stop-color="#2bf5c8" stop-opacity=".8"/></linearGradient>
    <g id="art-star"><path fill="currentColor" d="M0-12C1.7-3 3-1.7 11 0 3 1.7 1.7 3 0 12-1.7 3-3 1.7-11 0-3-1.7-1.7-3 0-12"/></g>
    <g id="art-ok"><circle cy="2" r="22" fill="#087355" opacity=".26"/><circle r="22" fill="url(#jade)" stroke="#fff" stroke-width="3"/><path d="m-9 0 6 6L10-7" fill="none" stroke="#fff" stroke-linecap="round" stroke-linejoin="round" stroke-width="4.7"/></g>

    <g id="art-folder-back">
      <ellipse cy="82" rx="148" ry="24" fill="url(#apricot)"/>
      <path d="M-95 61-98-44Q-99-62-81-62H-43C-32-62-28-47-17-47H81Q99-47 98-30L94 63Q93 80 77 80H-77Q-94 80-95 61" fill="url(#pocket)" stroke="#f88522" stroke-width="2"/>
      <path d="M-94-26H94V59H-94z" fill="#c9340b" opacity=".5"/>
    </g>
    <g id="art-sheet">
      <rect x="-55" y="-64" width="110" height="129" rx="9" fill="#7998c2" opacity=".21"/>
      <rect x="-54" y="-68" width="108" height="129" rx="8" fill="url(#snow)" stroke="#cdd6e5" stroke-width="1.3"/>
      <g stroke="#b7c8de" stroke-linecap="round" stroke-width="4"><path d="M-40-48h45M-40-36H34M-40-24H25M-40-12H8M-40 0H35"/></g>
    </g>
    <g id="art-stack">
      <use href="#art-sheet" transform="translate(-32 -7) rotate(-18)"/>
      <g transform="translate(29 -13) rotate(16)">
        <use href="#art-sheet"/>
        <rect x="10" y="-56" width="32" height="49" rx="3" fill="#f0f6ff"/>
        <circle cx="26" cy="-39" r="13" fill="none" stroke="#83aafa" stroke-width="7"/>
        <path d="M26-52a13 13 0 0 1 13 13" fill="none" stroke="#285fd6" stroke-width="7"/>
      </g>
      <g transform="translate(-9 -28) rotate(-6)">
        <rect x="-55" y="-64" width="110" height="129" rx="9" fill="#7599cb" opacity=".32"/>
        <rect x="-54" y="-68" width="108" height="129" rx="8" fill="url(#snow)" stroke="#cfdaea" stroke-width="1.3"/>
        <rect x="-41" y="-54" rx="3" width="40" height="8" fill="#4b6190"/>
        <path d="M-39-34h72M-39-24H-8M-39-12H-4M-39 0H-17" stroke="#bacbe4" stroke-width="4" stroke-linecap="round"/>
        <path d="M10 0v-12M22 0v-22M34 0v-16" stroke="#ff9449" stroke-width="7" stroke-linecap="round"/>
      </g>
    </g>
    <g id="art-folder-front">
      <path d="M-93 61-105-14Q-108-31-90-31H-36C-18-31-22-17-5-17H91Q109-17 105 1L93 64Q90 81 73 81H-73Q-91 81-93 61" fill="url(#sun)" stroke="#ee7315" stroke-width="1.5"/>
      <path d="M-93 60-105-15Q-108-31-90-31H-36C-18-31-22-17-5-17H91Q109-17 105 1L93 61Q90 78 73 78H-73Q-91 78-93 60" fill="url(#lip)" stroke="#ffb354" stroke-width="1.3"/>
      <path d="M-104-11Q-108-29-90-29H-36C-18-29-22-15-5-15H90Q107-15 104 1" stroke="#fff4ba" stroke-width="2.5" fill="none" opacity=".79"/>
      <path d="M-102-13Q-105-28-88-28H-36C-18-28-22-14-5-14H90Q106-14 103 1L100 16Q9 7-96 31Z" fill="url(#shine)" opacity=".33"/>
      <g transform="translate(-25 5) scale(1.4)" fill="white">
        <path opacity=".49" d="m2 29.2 9.2 4.9 4.8-2.6v-9.7zM34 7.1 24.8 2.2 20 4.7v9.8z"/>
        <path d="M2 9.4 16 2v10.2L2 19.6zM20 23.8 34 16.4v10.2L20 34zM2 24 34 7.1v5.2L2 29.2z"/>
      </g>
    </g>
    <g id="art-screen">
      <rect x="-37" y="-23" width="74" height="47" rx="4" fill="#234485" opacity=".22"/>
      <rect x="-38" y="-26" width="76" height="47" rx="4" fill="white"/>
      <path d="M-38-16v-6q0-4 4-4h68q4 0 4 4v6" fill="#eff3fa"/>
      <path d="M-32-21h.2m5 0h.2m5 0h.2" stroke="#9cb6dd" stroke-width="3" stroke-linecap="round"/>
      <path d="M-29-7H-6" stroke="#728cb4" stroke-width="4" stroke-linecap="round"/>
      <path d="M-29 1H-1M-29 7H-7M-29 13H-4" stroke="#cad7ee" stroke-width="2.8" stroke-linecap="round"/>
      <path d="M9 11V5m9 6V-7m9 18V-1" stroke="#6796fa" stroke-width="6" stroke-linecap="round"/>
    </g>
    <g id="art-laptop">
      <ellipse cy="43" rx="96" ry="13" fill="url(#shade)"/>
      <rect x="-62" y="-49" width="124" height="82" rx="7" stroke="#98a3bd" stroke-width="1.3" fill="url(#frame)"/>
      <rect x="-58" y="-44" width="116" height="72" rx="3.5" fill="url(#glass2)"/>
      <circle cy="-46.5" r="1.3" fill="#8196b3"/>
      <use href="#art-screen" y="-7"/>
      <path d="M-58 23v-64q0-3 3-3h69L-32 24Z" fill="url(#shine)" opacity=".35"/>
      <path d="M-62 32H62L77 39v3q-1 4-9 4H-68q-8 0-9-4v-3Z" fill="url(#aluminum)" stroke="#a0adc0" stroke-width=".9"/>
      <path d="M-62 32H62L76 39H-76Z" fill="url(#pearl)"/>
      <path d="M-76 39H76" stroke="white" stroke-width="1.1"/>
      <path d="M-13 39H13Q13 42 9 42H-9Q-13 42-13 39" fill="#9eacbf"/>
    </g>
    <g id="art-desktop">
      <ellipse cy="57" rx="68" ry="10" fill="url(#shade)"/>
      <path d="M-12 18H12L16 51H-16Z" fill="url(#steel)" stroke="#b5c3d4"/>
      <path d="M-15 49H15L29 53v3H-29v-3Z" fill="url(#pearl)" stroke="#adbbcd"/>
      <rect x="-72" y="-57" width="144" height="91" rx="8" fill="url(#pearl)" stroke="#a9b9cd"/>
      <path d="M-72 20v-69q0-8 8-8H64q8 0 8 8v69Z" fill="url(#frame)"/>
      <rect x="-68" y="-53" width="136" height="69" rx="4" fill="url(#glass)"/>
      <use href="#art-screen" transform="translate(0 -17) scale(1.1)"/>
      <path d="M-68 13v-61q0-5 5-5H5L-40 16H-65Z" fill="url(#shine)" opacity=".31"/>
      <circle cy="27" r="2.8" fill="#94a6c0"/>
    </g>
    <g id="art-blade">
      <path d="M-64-8-48-23Q-45-26-40-26H41Q46-26 49-23L64-8" fill="url(#snow)" stroke="#b5c4de" stroke-width="1.5"/>
      <rect x="-65" y="-11" width="130" height="27" rx="7" fill="url(#pearl)" stroke="#adbad2" stroke-width="1.2"/>
      <rect x="-58" y="-7" width="116" height="18" rx="3" fill="url(#frame)"/>
      <circle cx="-46" cy="2" r="3.6" fill="#51f3c5"/><circle cx="-35" cy="2" r="2" fill="#b1fff0"/>
      <path d="M-21-2v8m6 0v-8m6 0v8m6 0v-8m6 0v8m6 0v-8m6 0v8m6 0v-8m6 0v8m6 0v-8m6 0v8m6 0v-8" stroke="#72809b" stroke-width="2.3" stroke-linecap="round"/>
    </g>
    <g id="art-server">
      <ellipse cy="44" rx="85" ry="14" fill="url(#shade)"/>
      <use href="#art-blade" y="28"/><use href="#art-blade"/><use href="#art-blade" y="-28"/>
      <path d="M-49-50H48" stroke="white" stroke-width="2.4" stroke-linecap="round"/>
    </g>

    <g id="art-note">
      <rect x="-17" y="-19" width="35" height="42" rx="4" fill="#61789c" opacity=".16"/>
      <path d="M-17 15v-32q0-5 5-5H6L17-11v26q0 5-5 5h-24q-5 0-5-5Z" fill="url(#snow)" stroke="currentColor" stroke-width="1.5"/>
      <path d="M6-22v7q0 4 4 4h7" fill="currentColor"/>
    </g>
    <g id="art-outgoing" color="#ffa450">
      <use href="#art-note"/>
      <path d="M-10-12h9" stroke="#ff7024" stroke-width="4" stroke-linecap="round"/>
      <path d="M-10-3h19M-10 3H6M-10 9H1" stroke="#aabbd4" stroke-width="2.5" stroke-linecap="round"/>
    </g>
    <g id="art-returning" color="#3bcca2">
      <use href="#art-note"/>
      <use href="#art-ok" transform="translate(0 2) scale(.54)"/>
    </g>
  </defs>`
  document.body.prepend(svg)
})()
