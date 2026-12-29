'use strict';

// All of the illustration geometry lives in the package. No remote images.
const drawings = {
  video: `
  <ellipse cx="224" cy="240" rx="142" ry="12" fill="#7152bf" opacity=".14" stroke="none"/>
  <g transform="rotate(-8 176 139)" stroke-width="3.4">
    <rect x="62" y="57" width="245" height="167" rx="22" fill="#221e49"/>
    <rect x="58" y="50" width="245" height="167" rx="21" fill="#fffdf6"/>
    <clipPath id="frame"><rect x="72" y="64" width="217" height="115" rx="11"/></clipPath>
    <g clip-path="url(#frame)" stroke="none">
      <rect x="72" y="64" width="217" height="115" fill="#b5adff"/>
      <circle cx="223" cy="100" r="24" fill="#ffdc70"/>
      <path d="M75 106c4-10 13-10 17-8 3-18 30-19 34-1 10-2 15 3 17 9Zm170-20q2-7 10-7 10-18 23 1 7-2 13 6Z" fill="#f4f1ff"/>
      <path d="M61 158q54-62 110-28t128-25v88H58Z" fill="#8264ee"/>
      <path d="M67 119q36-20 100 24t125-13v62H63Z" fill="#5742cb"/>
      <path d="M68 168q47-4 113-36t124 8v47H68Z" fill="#362b81"/>
      <path d="M87 169q41-4 89-24" stroke="#9883f9" stroke-width="2"/>
    </g>
    <rect x="72" y="64" width="217" height="115" rx="11" stroke-width="2.5"/>
    <circle cx="179" cy="125" r="34" fill="#292449"/>
    <circle cx="179" cy="120" r="34" fill="#ff785a"/>
    <path d="M168 105q0-4 4-2l24 15q4 2 0 5l-24 15q-4 2-4-2Z" fill="#fffdf4" stroke-width="2.8"/>
    <path d="M157 103q5-7 15-9" stroke="#ffb99b" stroke-width="4"/>
    <g stroke-width="2.6">
      <path d="M78 191v12l10-6Z" fill="#262043"/>
      <path d="M100 197h167" stroke="#c7bfeb" stroke-width="5"/>
      <path d="M100 197h55" stroke-width="5" stroke="#6550d8"/>
      <circle cx="155" cy="197" r="6.5" fill="#fdfbf5"/>
    </g>
  </g>
  <g transform="translate(303 169) rotate(18)">
    <circle cx="1" cy="5" r="74" fill="#292548" stroke-width="3.5"/>
    <circle r="74" fill="#35305c" stroke-width="3.5"/>
    <path d="M-30-65Q-9-76 16-70L0 0ZM-12 69Q9 74 27 66L0 0Z" fill="#5a5289" stroke="none"/>
    <g stroke-width="1.7" stroke="#191736">
      <circle r="65"/><circle r="58"/><circle r="51"/><circle r="44"/><circle r="37"/>
    </g>
    <path d="M-59-8a60 60 0 0 1 22-39M-50-7a50 50 0 0 1 15-30M57 15a59 59 0 0 1-20 30" stroke="#aca4d4" stroke-width="2.6"/>
    <circle r="30" fill="#ffbc4f"/><circle r="21" fill="#ffd977" stroke-width="1.8"/>
    <circle r="6" fill="#fffdf8" stroke-width="2.6"/>
  </g>
  <g transform="translate(330 59) rotate(10)" fill="#6551e2" stroke-width="3.3">
    <path d="M-9 20v-47l45-9v44l-7 2v-32l-31 6v34Z"/>
    <ellipse cx="-14" cy="21" rx="13.5" ry="10" transform="rotate(-20 -14 21)"/>
    <ellipse cx="23" cy="12" rx="13.5" ry="10" transform="rotate(-20 23 12)"/>
  </g>
  <g transform="translate(44 58) rotate(-18)" fill="#ffbd54">
    <path d="M-4 1v-27l20 7 1 10L2-14V2Z"/><ellipse cx="-6" cy="4" rx="9" ry="7"/>
  </g>
  <path d="M31 122l-11-5m15-8-10-11m22 5-4-12m343 39 14-7m-9 20 16-2" stroke-width="3.4"/>
  <path d="M55 174q2 17 17 20-15 2-17 20-3-18-18-20 15-3 18-20ZM279 9q2 12 12 14-10 2-12 14-3-12-12-14 10-2 12-14Z" fill="#ffda6b"/>
  <path d="M222 224q2 11 13 14-11 2-13 13-3-11-13-13 10-3 13-14ZM390 71q1 10 10 12-9 2-10 12-2-10-10-12 8-2 10-12Z" fill="#fffdf6" stroke-width="2.5"/>
  <g fill="#6549d5" stroke="none">
    <circle cx="97" cy="38" r="4"/><circle cx="394" cy="195" r="4"/>
    <circle cx="32" cy="161" r="3.5"/><circle cx="310" cy="89" r="3"/>
  </g>`,
  cinema: `
  <g transform="rotate(-7 160 83)">
    <rect x="66" y="63" width="188" height="94" rx="10" fill="#3a335e"/>
    <rect x="65" y="47" width="190" height="24" rx="3" fill="#fff9ed"/>
    <path d="M79 70l18-22h24l-19 22Zm55 0 18-22h24l-19 22Zm55 0 18-22h24l-19 22Z" fill="#443969"/>
    <path d="M85 95h143M85 114h143m-143 19h58" stroke="#fff"/>
    <g transform="rotate(-9 66 47)">
      <rect x="65" y="22" width="190" height="24" rx="3" fill="#fff9ed"/>
      <path d="M79 23l18 22h24l-19-22Zm55 0 18 22h24l-19-22Zm55 0 18 22h24l-19-22Z" fill="#443969"/>
    </g>
  </g>
  <circle cx="231" cy="118" r="44" fill="#ff9966"/><circle cx="231" cy="118" r="36" fill="#fffef4"/>
  <path d="M231 97v21l18 9" stroke-width="5"/>`,
  coat: `
  <path d="M148 31c0-16 19-18 20-6 0 7-10 7-10 16l-70 29h136l-66-29" fill="none" stroke-width="3"/>
  <path d="M119 44l-34 9-39 75 33 12 23-47v63h110V93l24 47 34-12-41-75-35-9Z" fill="#343152"/>
  <path d="M128 37l29 11 30-11 17 25-21-2 8 14-34 30-35-30 8-14-21 2Z" fill="#8579ce"/>
  <path d="M128 37l29 67 30-67q-32 14-59 0" fill="#fff7e5"/>
  <path d="M157 104v52M112 131l23-12M180 119l23 12M50 118l33 12m149 0 32-12" fill="none"/>
  <circle cx="167" cy="113" r="3" fill="#ffcb67"/><circle cx="167" cy="135" r="3" fill="#ffcb67"/>
  <g transform="translate(211 42) rotate(18)"><path d="M0 0h26l17 17v44H0Z" fill="#fdc277"/><circle cx="11" cy="10" r="3" fill="white"/><path d="M10 10Q-23-20-30 0M10 32h22M10 41h15" fill="none"/></g>`,
  plant: `
  <path d="M66 150V78a94 66 0 0 1 188 0v72Z" fill="#fffcf1"/>
  <path d="M76 143V79a84 57 0 0 1 168 0v64Z" fill="#b9e1ff"/>
  <circle cx="209" cy="65" r="18" fill="#ffd681" stroke="none"/>
  <path d="M160 24v124M75 88h169" fill="none" stroke-width="5" stroke="#fff9df"/>
  <path d="M43 151h234v9H43Z" fill="#e7b770"/>
  <path d="m73 107 10 44h39l10-44Zm111 14 8 30h37l10-30Z" fill="#ff855f"/>
  <path d="M102 106Q96 76 125 52M102 100Q94 75 67 72M211 121Q209 92 189 88M212 119q8-36 40-39" fill="none" stroke-width="3"/>
  <path d="M101 93Q87 61 52 67q11 35 49 26M103 96q36 1 39-25-29-6-39 25M209 109q-38 2-40-28 32 0 40 28M215 109q8-26 44-28-10 28-44 28" fill="#40a96e"/>
  <path d="M124 39c1-22 26-12 18 5 21 3 10 23-4 16-4 24-27 12-23-3-21 2-20-20 0-16-3-8 4-12 9-2Z" fill="#ffcf60"/>
  <circle cx="127" cy="52" r="6" fill="#e4843e"/>`,
  rail: `
  <path d="M39 144h238m-219 9h234" fill="none"/>
  <path d="M125 40l23-21 26 21 26-21 23 21" fill="none" stroke-width="3"/>
  <path d="M71 40h143q49 0 60 68v19H45V70q0-30 26-30Z" fill="#fcf8e9"/>
  <path d="M200 54h26q20 3 32 39h-58Zm-139 1h29v34H61Zm47 0h26v34h-26Zm44 0h30v34h-30Z" fill="#363369"/>
  <path d="M45 104h228l1 10H45Z" fill="#8b7ce8"/>
  <circle cx="74" cy="135" r="9" fill="#262345"/><circle cx="229" cy="135" r="9" fill="#262345"/>
  <circle cx="251" cy="104" r="6" fill="#ffd582"/>`,
  parcel: `
  <path d="m59 52 101-36 100 36v74l-100 34-101-34Z" fill="#ffda93"/>
  <path d="m160 85 100-33v74l-100 34Z" fill="#df9359"/>
  <path d="m59 52 101 33v75L59 126Z" fill="#f6bd75"/>
  <path d="M99 38l102 33v32l20-7V65L120 31Z" fill="#fcf9d9"/>
  <path d="m88 81 44 15v31l-44-15Z" fill="#fffef8"/>
  <path d="m96 94 26 9m-26-2 18 6" stroke-width="3"/>
  <path d="M243 35q20-15 10-21m9 24 20-10" fill="none" stroke-width="3"/>`,
  books: `
  <g transform="rotate(-5 160 80)">
    <rect x="81" y="112" width="180" height="35" rx="8" fill="#6555c3"/>
    <rect x="89" y="118" width="172" height="22" rx="6" fill="#fff8e7"/>
    <rect x="51" y="77" width="190" height="35" rx="8" fill="#f8b477"/>
    <rect x="51" y="84" width="182" height="22" rx="6" fill="#fff8e7"/>
    <rect x="82" y="35" width="168" height="42" rx="9" fill="#80cfb3"/>
    <rect x="90" y="42" width="160" height="28" rx="6" fill="#fff8e7"/>
    <path d="M110 56h22v35l-11-10-11 10Z" fill="#ef9263"/>
    <path d="M162 95h53m-93 35h69m-28-74h68" fill="none" stroke="#d6be91"/>
  </g>`,
  medal: `
  <path d="M98 20h40l63 87h-40ZM182 20h40l-63 87h-40Z" fill="#6652d4"/>
  <circle cx="161" cy="106" r="53" fill="#efb569"/>
  <circle cx="161" cy="106" r="42" fill="#ffdb79"/>
  <path d="m161 78 9 18 19 3-14 14 3 19-17-9-18 9 4-19-14-14 19-3Z" fill="#fff8e4"/>`,
  fruit: `
  <path d="M167 78c-13-26-68-36-77 9-8 37 15 85 73 70 65 15 88-59 60-90-9-11-38-9-56 11Z" fill="#ff8468"/>
  <path d="M166 78c3-38-13-53-37-61M163 60Q226 65 221 17 162 17 163 60Z" fill="#66b580" stroke-width="3"/>
  <path d="M107 101c0-14 6-24 22-24" stroke="#ffe7b8" fill="none" stroke-width="7"/>`
};

function art(key) {
  const decorated = key === 'video' ? drawings[key] : `
    <ellipse cx="214" cy="234" rx="128" ry="11" fill="#524483" opacity=".12" stroke="none"/>
    <g transform="translate(5 13) scale(1.28)" stroke-width="2.5">${drawings[key]}</g>
    <path d="M54 44q2 16 16 18-14 3-16 18-2-15-16-18 14-2 16-18ZM381 136q2 13 13 16-11 2-13 16-2-14-13-16 11-3 13-16Z" fill="#ffcf5e"/>
    <path d="M337 35q2 11 12 13-10 2-12 13-2-11-12-13 10-2 12-13ZM60 180q2 11 12 13-10 2-12 13-2-11-12-13 10-2 12-13Z" fill="#fff"/>
    <path d="M22 117h12m-6-6v12m350-37h12m-6-6v12"/>`;
  return `<svg class="illustration" viewBox="0 0 420 265" aria-hidden="true">
    <g fill="none" stroke="#211e45" stroke-width="3" stroke-linejoin="round" stroke-linecap="round">${decorated}</g>
  </svg>`;
}
