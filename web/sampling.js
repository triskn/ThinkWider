'use strict';

// A single painted marker makes each locked-off view of the rim unambiguous.
function markedWheel(angle = 0) {
  return `<g transform="rotate(${angle})" stroke-width="3.8">
    <circle r="99" fill="#363054"/>
    <circle r="89" fill="#8772ed"/>
    <circle r="72" fill="#fffaf0"/>
    <path d="M0-69V69M69 0H-69M-49-49L49 49M-49 49L49-49" stroke="#443a76" stroke-width="6"/>
    <circle r="20" fill="#ff9966"/>
    <circle r="9" fill="#fff1d6"/>
    <circle cy="-82" r="18" fill="#ffda52"/>
    <path d="M-9-84Q-8-91-1-92" stroke="#fff6c7" stroke-width="5"/>
  </g>`;
}

const samplingDrawings = {
  wheel: `
    <g transform="translate(165 126)">
      <circle cx="5" cy="7" r="99" fill="#52458d"/>${markedWheel()}
      <path d="M-91-26Q-82-60-55-77M-40-85L-32-89" stroke="#787099" stroke-width="3"/>
    </g>
    <g transform="translate(291 160) rotate(9)" stroke-width="3.5">
      <path d="M-40-28L-25-66H17L34-28" fill="#83d1b8"/>
      <path d="M-60-34V-53H-40V-34" fill="#ff905b"/>
      <rect x="-74" y="-40" width="146" height="103" rx="16" fill="#40356d"/>
      <rect x="-74" y="-45" width="146" height="101" rx="15" fill="#fffaeb"/>
      <path d="M-74-20H72V35H-74Z" fill="#8cdbbf"/>
      <rect x="40" y="-37" width="20" height="9" rx="3" fill="#353357"/>
      <circle cx="3" cy="9" r="41" fill="#493d79"/>
      <circle cx="-2" cy="5" r="41" fill="#fffcf5"/>
      <circle cx="-2" cy="5" r="31" fill="#7364c7"/>
      <circle cx="-2" cy="5" r="21" fill="#36315c"/>
      <path d="M-19 3Q-18-10-6-12" stroke="#e5e9ff" stroke-width="5"/>
      <circle cx="7" cy="12" r="4" fill="#9489e9" stroke="none"/>
      <circle cx="-55" cy="-32" r="5" fill="#f97c59"/>
    </g>
    <path d="M303 69L304 43M325 80L339 58M343 97L364 89" stroke-width="4"/>`,
  dial: `
    <rect x="188" y="20" width="44" height="28" rx="6" fill="#5848ba"/>
    <rect x="181" y="11" width="58" height="23" rx="6" fill="#9989ef"/>
    <path d="M193 17V28M204 17V28M215 17V28M226 17V28" stroke-width="2"/>
    <path d="M262 60L284 33L306 54L285 78" fill="#ff9462"/>
    <circle cx="215" cy="139" r="96" fill="#40356d"/>
    <circle cx="210" cy="133" r="96" fill="#a896f2"/>
    <circle cx="210" cy="133" r="79" fill="#fffbed"/>
    <g transform="translate(210 133)">
      ${Array.from({length: 12}, (_, i) => `<path transform="rotate(${i * 30})" d="M0-69V-60" stroke-width="4"/>`).join('')}
      <path d="M0-45V15" stroke-width="6"/>
      <circle cy="-45" r="11" fill="#ffda52"/><circle r="9" fill="#ff9062"/>
    </g>`,
  light: `
    <path d="M197 227V155H223V227Z" fill="#5e5494"/>
    <path d="M159 228L169 211H251L261 228Z" fill="#9987ee"/>
    <path d="M151 86L172 188H248L269 86Z" fill="#ffd276"/>
    <path d="M159 105H261M190 91L198 186M230 91L222 186" stroke-width="4"/>
    <path d="M186 144L182 119M217 168L220 147" stroke="#fff0bf" stroke-width="7"/>
    <path d="M134 89L210 28L286 89Z" fill="#7462d8"/>
    <path d="M168 85L210 28L252 85Z" fill="#aa9bff"/>
    <rect x="131" y="85" width="158" height="14" rx="7" fill="#483e7d"/>
    <circle cx="210" cy="29" r="11" fill="#fc9264"/>
    <path d="M124 124H94M135 153L111 165M296 124H326M285 153L309 165" stroke-width="4"/>`,
  fountain: `
    <path d="M157 231L185 194H235L263 231Z" fill="#9180e5"/>
    <path d="M87 144H333Q318 210 210 210T87 144Z" fill="#8470dc"/>
    <ellipse cx="210" cy="146" rx="124" ry="23" fill="#fff8ed"/>
    <ellipse cx="210" cy="147" rx="105" ry="15" fill="#96daed"/>
    <path d="M197 146V96H223V146" fill="#c3b7ff"/>
    <rect x="183" y="85" width="54" height="16" rx="6" fill="#ffc468"/>
    <path d="M205 85C188-8 120 7 123 133C133 54 162 45 186 85Z
      M215 85C232-8 300 7 297 133C287 54 258 45 234 85Z" fill="#85d5ed"/>
    <path d="M210 47Q188 24 210 9Q232 24 210 47ZM97 105Q69 96 88 71Q106 92 97 105Z
      M322 105Q350 96 331 71Q313 92 322 105Z" fill="#85d5ed"/>
    <path d="M137 175Q159 193 198 193" stroke="#bcb0fb" stroke-width="6"/>`,
  sign: `
    <path d="M125 221V139H143V221ZM277 221V139H295V221Z" fill="#7364c7"/>
    <rect x="82" y="44" width="267" height="145" rx="21" fill="#51458f"/>
    <rect x="76" y="37" width="267" height="144" rx="21" fill="#ffcf76"/>
    <rect x="91" y="52" width="237" height="114" rx="13" fill="#3b3569"/>
    <path d="M210 65V153" stroke="#776eb2" stroke-width="2" stroke-dasharray="5 7"/>
    <g transform="translate(149 109)" stroke="#ffda73" stroke-width="4">
      <circle r="20" fill="#ffda73"/>
      ${Array.from({length: 8}, (_, i) => `<path transform="rotate(${i * 45})" d="M0-31V-39"/>`).join('')}
    </g>
    <path d="M273 74A35 35 0 1 0 301 121Q254 125 273 74Z" fill="#fff5d6"/>
    <path d="M289 78V98M279 88H299M307 99V109M302 104H312" stroke="#fff5d6"/>
    <path d="M98 222H171M249 222H322"/>`,
  mail: `
    <g transform="rotate(-8 210 130)">
      <rect x="97" y="88" width="228" height="134" rx="12" fill="#5748b6"/>
      <path d="M97 87L198 22Q210 15 222 22L324 87L210 166Z" fill="#8d79eb"/>
      <rect x="131" y="46" width="161" height="122" rx="8" fill="#fffcef"/>
      <path d="M151 69H218M151 88H273M151 107H211" stroke="#a798de" stroke-width="6"/>
      <path d="M97 87L210 163L324 87V207Q324 216 316 216H105Q97 216 97 207Z" fill="#ffbb77"/>
      <path d="M97 210L194 142Q211 130 226 142L322 210Q322 217 312 217H107Q97 217 97 210Z" fill="#ffda8f"/>
      <circle cx="284" cy="59" r="32" fill="#84d8b7"/>
      <path d="M268 60L280 72L301 48" stroke-width="6"/>
    </g>`,
  sensor: `
    <rect x="121" y="48" width="183" height="183" rx="28" fill="#433870"/>
    <rect x="114" y="42" width="181" height="183" rx="28" fill="#fffbed"/>
    <rect x="138" y="65" width="133" height="98" rx="13" fill="#a7e4d5"/>
    <path d="M160 134A44 44 0 1 1 248 134" stroke="#72b8ae" stroke-width="12"/>
    <path d="M160 134A44 44 0 0 1 204 90" stroke="#3c3968" stroke-width="12"/>
    <path d="M204 134V104" stroke="#3c3968" stroke-width="5"/>
    <circle cx="204" cy="134" r="7" fill="#fffbed"/>
    <circle cx="152" cy="194" r="10" fill="#ff926b"/>
    <path d="M204 184H266M204 196H266M204 208H266" stroke="#988bc3" stroke-width="4"/>
    <g transform="translate(294 145) rotate(10)">
      <path d="M-14 20V-56A14 14 0 0 1 14-56V20A27 27 0 1 1-14 20Z" fill="#dce8ff"/>
      <path d="M0-25V42" stroke="#f96c50" stroke-width="11"/>
      <circle cy="43" r="16" fill="#f96c50" stroke="none"/>
    </g>`
};

function samplingArt(key) {
  return `<svg class="illustration" viewBox="0 0 420 265" aria-hidden="true">
    <ellipse cx="217" cy="237" rx="128" ry="11" fill="#524483" opacity=".12"/>
    <g stroke="#211e45" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round" fill="none">
      ${samplingDrawings[key] || samplingDrawings.wheel}
      <path d="M58 30Q60 49 77 52Q60 54 58 74Q56 54 39 52Q56 49 58 30Z" fill="#ffcf5e"/>
      <path d="M382 124Q384 140 397 142Q384 144 382 160Q380 144 367 142Q380 140 382 124Z
        M70 172Q72 186 83 188Q72 190 70 204Q68 190 57 188Q68 186 70 172Z" fill="#fff8e6" stroke-width="2.7"/>
      <path d="M36 114H48M42 108V120M357 39H369M363 33V45"/>
    </g></svg>`;
}

function samplingDemo(demo, index = 0) {
  const current = demo.choices[index] || demo.choices[0];
  const buttons = demo.choices.map((choice, i) =>
    `<button type="button" data-command="sample" data-value="${i}" aria-pressed="${current === choice}">${html(choice.label)}</button>`
  ).join('');
  const frames = current.frames.map((frame, i) =>
    `<g transform="translate(${50 + i * 100} 56)">
      <rect x="-47" y="-53" width="94" height="106" rx="13" fill="#fffdf7" stroke="#38355f" stroke-width="2"/>
      <g transform="scale(.385)" fill="none" stroke="#211e45" stroke-linecap="round">${markedWheel(Number(frame.angle))}</g>
      <text y="79" fill="#393657" text-anchor="middle" font-weight="650" font-size="18">${html(frame.seconds)} s</text>
    </g>`
  ).join('');
  const description = current.frames.map(f => `${f.seconds} seconds, dot at the ${f.position}`).join('. ');
  return `<div class="experiment">
    <span class="experiment-tag">${icon('bars')}Try it</span>
    <h2>${html(demo.title)}</h2><p>${html(demo.intro)}</p>
    <div class="switcher"><strong>Time gap</strong>
      <div role="group" aria-label="Time between photos">${buttons}</div>
    </div>
    <div class="comparison" aria-live="polite" aria-atomic="true">
      <svg viewBox="0 0 400 142" width="100%" role="img" aria-label="${html(description)}">${frames}</svg>
      <p>${html(current.summary)}</p>
    </div>
  </div>`;
}
