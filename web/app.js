'use strict';

const byId = id => document.getElementById(id);
const html = s => String(s).replace(/[&<>"']/g, c => ({
  '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
})[c]);
const icons = {
  ads: 'M3 6h18v13H3zM7 11h5M7 15h9M15 10l2-2 2 2',
  copy: 'M9 8h11v13H9zM15 5V3H4v12h2',
  wheel: 'M12 3a9 9 0 1 1 0 18 9 9 0 1 1 0-18M12 3v18m-9-9h18',
  calendar: 'M3 5h18v16H3zM3 10h18M8 3v4m8-4v4m-9 8 3 3 6-6',
  video: 'M4 5h16q2 0 2 2v10q0 2-2 2H4q-2 0-2-2V7q0-2 2-2Zm6 4 5 3-5 3Z',
  coat: 'M4 8h16l1 13H3L4 8ZM8 10V7a4 4 0 0 1 8 0v3',
  plant: 'M5 19C0 7 14 7 21 3c0 11-2 18-12 17M3 22l12-11',
  arrow: 'M4 12h16m-6-6 6 6-6 6',
  down: 'M6 9l6 6 6-6',
  bulb: 'M9 18h6m-5 3h4M9 15c0-3-4-3-4-7a7 7 0 1 1 14 0c0 4-4 4-4 7Z',
  tick: 'm5 12 4.5 4.5L19 7',
  cross: 'M6 6l12 12M6 18 18 6',
  again: 'M3 4v6h6M3 10a9 9 0 1 1 1 7',
  save: 'M12 22C6 19 4 15 4 11V5l8-3 8 3v6c0 4-4 9-8 11ZM8 12l3 3 5-6',
  swap: 'M3 7h17l-4-4M21 17H4l4 4',
  chat: 'M6 4h12a3 3 0 0 1 3 3v8a3 3 0 0 1-3 3h-8l-6 4v-5a3 3 0 0 1-1-2V7a3 3 0 0 1 3-3ZM8 9h8m-8 4h5',
  unsure: 'M5.6 5.6a9 9 0 1 1 0 12.8 9 9 0 0 1 0-12.8ZM9 10h.1M15 10h.1M9.4 15.6l5.2-1.2',
  sure: 'M5.6 5.6a9 9 0 1 1 0 12.8 9 9 0 0 1 0-12.8ZM9 10h.1M15 10h.1M8.5 14a4.4 4.4 0 0 0 7 0',
  list: 'M8 6h12M8 12h12M8 18h12M3 6h.1M3 12h.1M3 18h.1',
  bars: 'M4 20V9h3v11zm7 0V4h3v16zm7 0v-8h3v8z'
};
function icon(name) {
  return `<svg aria-hidden="true" viewBox="0 0 24 24"><path d="${icons[name]}"/></svg>`;
}
const topics = {video:'Videos', coat:'Shopping', plant:'Plants', ads:'Ads'};
const subjects = {
  Late:['Subway delays', 'rail'], Sold:['Book sales', 'books'], Won:['School prizes', 'medal'],
  Damaged:['Parcel damage', 'parcel'], Bruised:['Apple harvest', 'fruit'], 'Late starts':['Movie times', 'cinema']
};
const stages = ['First look', 'Compare', 'Apply'];
const confidenceLabels = { sure:'Sure', unsure:'Unsure', unknown:'No rating' };
const main = byId('lesson');
const panel = byId('panel');
let data;
let home = false;
let sampleIndex = 0;
let historyFetch;
let historyRowsData = [];
const formatDay = iso => new Intl.DateTimeFormat('en-US', {
  month:'short', day:'numeric', year:iso?.slice(0,4) === data.today.date.slice(0,4) ? undefined : 'numeric',
  timeZone:'UTC'
}).format(new Date(iso + 'T12:00:00Z'));
const say = text => { byId('announce').textContent = text };

let busy = false;
let offline = false;
let confidence = 'unknown';
let choice = null;
let base = null;
let alternate = false;
const explanations = new Map();
let showHint = true;
let shortcuts = true;
let pendingNotice = false;
let posting = false;

function steps(v) {
  if (home || v.review) {
    byId('progress').innerHTML = home ? '' :
      '<span class="day-progress">' + (v.practice ? 'Extra practice' : 'One-question review') + '</span>';
    return;
  }
  byId('progress').innerHTML = '<ol aria-label="Lesson progress">' + stages.map((name, i) => {
    const done = v.results.some(r => !r.practice && r.step === i + 1);
    const current = !done && v.step === i+1;
    return `<li class="${done ? 'done' : current ? 'current' : ''}" ${current ? 'aria-current="step"' : ''}>
      <span>${done ? icon('tick') + '<span class="sr">Completed</span>' : i+1}</span>${name}</li>`;
  }).join('') + '</ol>';
}

function topicPicker(v, restart = false) {
  return `<div class="topics" role="group" aria-label="Choose a topic">${
    Object.entries(topics).filter(([k]) => restart || k !== 'ads' || v.edition === 2).map(([key,label]) => `
    <button type="button" data-command="${restart ? 'restart' : 'scene'}" data-value="${key}" ${
      restart ? '' : 'aria-pressed="' + (v.scene === key) + '"'}>${icon(key)}${label}</button>`).join('')
  }</div>`;
}

function facts(q) {
  if (!q.groups) return "";
  if (q.groups[0].total === null) {
    const blocks = q.groups.map((g,i) => `<i class="group-${i}"></i>`.repeat(g.hits)).join('');
    const labels = q.groups.map((g,i) =>
      `<span class="group-${i}">${html(g.label)} <b>${g.hits}</b></span>`).join('');
    return `<div class="pictogram"><div class="ten ${q.event === 'Signups' ? 'signups' : ''}" aria-hidden="true">${blocks}</div>
      <div class="legend">${labels}</div></div>`;
  }
  const rows = q.groups.map((g,i) => `<tr><th scope="row"><span class="group-${i}">${html(g.label)}</span></th>
      <td>${g.total}</td><td>${g.hits}</td></tr>`).join('');
  return `<table><caption class="sr">Counts in ${html(q.unit)}</caption><thead>
    <tr><th scope="col">Group</th><th scope="col">Total</th><th scope="col">${html(q.event)}</th></tr>
    </thead><tbody>${rows}</tbody></table>`;
}

function experiment(v) {
  // The service only sends this comparison after the first answer.
  const ex = v.feedback.experiment;
  const selected = ex.choices.find(c => c.totals[0] === base) || ex.choices[0];
  const buttons = ex.choices.map(c => `<button type="button" data-command="base" data-value="${c.totals[0]}"
    aria-pressed="${c === selected}">${c.totals[0]}</button>`).join('');
  const rows = v.question.groups.map((g, i) => {
    const percent = 100 * g.hits / selected.totals[i];
    return `<div class="compare-item group-${i}">
      <div><span>${html(g.label)}</span><small>${g.hits} / ${selected.totals[i]}</small>
      <strong>${Number(percent.toFixed(1))}%</strong></div>
      <svg viewBox="0 0 100 3" preserveAspectRatio="none" aria-hidden="true">
        <rect width="100" height="3" fill="#fff" fill-opacity=".85"/>
        <rect width="${percent}" height="3" fill="currentColor"/>
      </svg></div>`;
  }).join('');
  return `<div class="experiment">
      <span class="experiment-tag">${icon('bars')}Try it</span>
      <h2>${html(ex.title)}</h2>
      <p>${html(ex.intro)}</p>
      <div class="switcher"><strong>${html(ex.label)}</strong>
        <div role="group" aria-label="${html(ex.label)}">${buttons}</div></div>
      <div class="comparison" aria-live="polite" aria-atomic="true">${rows}<p>${html(selected.summary)}</p></div>
    </div>`;
}

function casePanel(v) {
  const q = v.question;
  const [title,key] = subjects[q.event] || [topics[v.scene], v.scene];
  const test = v.feedback?.experiment || v.feedback?.demo;
  const intro = v.step === 1 && v.unit === 'rates';
  const label = intro ? topicPicker(v) : `<span class="caption">${html(v.review ? 'New case' :
    v.unit === 'sampling' ? (v.practice ? 'Extra practice' : 'Through the lens') : title)}</span>`;
  const drawing = q.art ? samplingArt(q.art) : key === 'ads' ? samplingArt('mail') : art(key);
  return `<section class="case ${test?'interactive':''} ${intro?'intro':'detail'}" data-topic="${html(q.art || key)}" aria-label="Example">
    ${test ? (v.feedback.demo ? samplingDemo(v.feedback.demo,sampleIndex) : experiment(v)) :
      `${label}${intro ? '<p class="criteria">Same skill, different settings. Pick one.</p>' : ''}<div class="drawing">${drawing}</div>
       <div class="facts"><h2 id="case-title">${html(q.title)}</h2>${facts(q)}</div>`}
  </section>`;
}

function question(v) {
  const q = v.question;
  const options = q.options.map((label,i) => `<label class="option">
    <input type="radio" name="choice" value="${i}" ${choice === i ? 'checked' : ''}>
    <span class="key" aria-hidden="true">${'ABC'[i]}</span><span>${html(label)}</span>
    <span class="radio" aria-hidden="true"></span></label>`).join('');
  const confidenceOptions = ['unsure','sure'].map(key => `
    <button type="button" data-command="confidence" data-value="${key}" aria-pressed="${confidence === key}">
    ${icon(key)}${confidenceLabels[key]}</button>`).join('');
  const label = v.review ? (v.practice ? 'Extra practice · Unscored' : 'Review · 1 of 1') : v.practice ? 'Practice ' + (1 + v.results.filter(r => r.practice).length) + ' of 2' : 'Question ' + v.step + ' of 3';
  const expanded = Boolean(v.hint && showHint);
  return `<section class="task" aria-label="Answer the question">
    ${!data.today.has_history ? '<p class="utility-note">'+icon('save')+'One learner per installation. Anyone with access can see this history.</p>' : ''}
    <div class="question-top"><span class="eyebrow">${label}</span>
      <button type="button" class="hint" data-command="hint" aria-expanded="${expanded}" aria-controls="hint">
        ${icon('bulb')}${expanded ? 'Hide hint' : 'Hint'}</button></div>
    <h1 id="question" tabindex="-1">${html(q.prompt)}</h1>
    <p class="explain-box" id="hint" ${expanded ? '' : 'hidden'}>${html(v.hint || '')}</p>
    <div class="choices" role="radiogroup" aria-labelledby="question" aria-describedby="case-title">${options}</div>
    <div class="confidence" role="group" aria-labelledby="confidence-label">
      <div id="confidence-label">How sure are you? <small>Optional</small></div>
      <div>${confidenceOptions}</div>
    </div>
    <div class="submit-line">
      <button type="button" class="primary" data-command="check">Check answer ${icon('arrow')}</button>
      <p id="pick-error" role="alert" hidden>Choose an answer first.</p>
    </div>
    ${v.practice ? '<button class="back-action" data-command="results">Back to results</button>' : ''}
    ${v.review && !v.practice ? '<button class="back-action" data-command="leave">Back to Today</button>' : ''}
  </section>`;
}

function picked(choiceLabel, solution, correct) {
  return `<div class="picks">
    <p><span>Your choice</span><strong>${html(choiceLabel)}</strong></p>${correct ? '' :
      `<p><span>Correct answer</span><strong>${html(solution)}</strong></p>`}
  </div>`;
}

function resultStatus(ok) {
  return `<span class="status ${ok ? 'correct' : 'miss'}">${icon(ok?'tick':'cross')}${ok ? 'Correct' : 'Not quite'}</span>`;
}

function mistakeTools(questionId, reviewIndex) {
  if (!data.coaching) {
    return `<div class="coach-off">AI coaching is off. <button type="button" data-command="setup"
      data-question="${html(questionId)}">How to set it up</button></div>`;
  }
  const suffix = reviewIndex == null ? '' : '-review-' + reviewIndex;
  return `<div class="mistake">
    <button type="button" class="ask-ai" id="ask-ai${suffix}" data-command="explain" data-question="${html(questionId)}"
      aria-controls="ai-note${suffix}" aria-labelledby="ai-action${suffix}" aria-describedby="ai-source${suffix}">
      ${icon('chat')}<span id="ai-action${suffix}">Explain my mistake</span><small id="ai-source${suffix}">Optional AI</small>
    </button>
    <p class="ai-note" id="ai-note${suffix}" role="status" aria-labelledby="ai-source${suffix}" aria-atomic="true"></p>
  </div>`;
}

// A question can appear on the lesson and in the dialog. Update its controls in place.
function showExplanations(root, questionId) {
  for (const button of root.querySelectorAll('.ask-ai')) {
    const id = button.dataset.question;
    if (questionId && questionId !== id) continue;
    if (explanations.has(id)) showExplanation(button, explanations.get(id));
  }
}

function showExplanation(button, {controller, text, open, reason}) {
  const note = byId(button.getAttribute('aria-controls'));
  button.setAttribute('aria-disabled', String(Boolean(controller)));
  if (text) button.setAttribute('aria-expanded', String(open));
  const setup = ['not_configured','unauthorized','no_model'].includes(reason);
  button.dataset.command = setup ? 'setup' : 'explain';
  button.querySelector('span').textContent = setup ? 'How to set up coaching' : text ? (open ? 'Hide AI explanation' : 'Show AI explanation') :
    controller ? 'Explain my mistake' : 'Try again';
  note.classList.toggle('generated', Boolean(text));
  if (controller) note.textContent = 'Preparing an explanation… You can move on at any time.';
  else if (text) note.textContent = open ? text : '';
  else if (reason === 'stale') note.textContent = 'This answer is out of date. Refresh to see your progress.';
  else note.textContent = modelMessages[reason];
  if (reason === 'invalid' && main.contains(button)) {
    alternate = true;
    byId('alternate').hidden = false;
    const alt = main.querySelector('.alternate');
    alt.setAttribute('aria-expanded', 'true');
    alt.innerHTML = icon('swap') + 'Hide explanation' + icon('down');
  }
}

const modelMessages = {
  not_configured: 'AI coaching isn’t set up. You can keep learning with the written explanation.',
  no_model: 'Start the selected chat model in TiinyOS, then check again.',
  unauthorized: 'ThinkWider can’t access the model. Check the agent’s model settings.',
  busy: 'The coach is busy. Try again later or use the written explanation.',
  timeout: 'Local AI took too long to reply.',
  unavailable: 'Local AI is unavailable.',
  invalid: 'We couldn’t verify that explanation. Use the worked example instead.'
};

async function explainMistake(questionId) {
  const v = data.view;
  const missed = v.question.id === questionId && v.feedback?.correct === false;
  const reviewed = v.feedback?.reviews?.some((row, i) =>
    row.question_id === questionId && v.results[i]?.correct === false);
  const explanation = explanations.get(questionId);
  if (!questionId || !(missed || reviewed) || explanation?.controller) return;
  if (explanation?.text) {
    explanation.open = !explanation.open;
    showExplanations(document, questionId);
    return;
  }

  // This request never locks navigation or posts an answer.
  const controller = new AbortController();
  const current = {controller};
  explanations.set(questionId, current);
  showExplanations(document, questionId);
  const timeout = setTimeout(() => controller.abort(), 35000);
  try {
    const res = await fetch('./api/explain', {
      method:'POST', signal:controller.signal, mode:'same-origin', credentials:'same-origin', cache:'no-store',
      headers:{'X-Lesson':'1', Accept:'application/json', 'Content-Type':'application/json'},
      body:JSON.stringify({revision:data.revision, question_id:questionId})
    });
    if (current !== explanations.get(questionId)) return;
    if (res.status === 409) {
      current.reason = 'stale';
      sync();
      return;
    }
    const body = await res.json();
    if (res.ok && body?.source === 'model' && typeof body.cached === 'boolean' &&
        typeof body.text === 'string' && body.text.trim()) {
      current.text = body.text.trim();
      current.open = true;
    } else {
      current.reason = body?.source === 'builtin' && Object.hasOwn(modelMessages, body.reason) ?
        body.reason : res.ok ? 'invalid' : 'unavailable';
    }
  } catch {
    current.reason = controller.signal.aborted ? 'timeout' : 'unavailable';
  } finally {
    clearTimeout(timeout);
    current.controller = null;
    if (current === explanations.get(questionId)) showExplanations(document, questionId);
  }
}

function takeaway(text) {
  return `<aside class="takeaway"><h2>${icon('bulb')}A question for your next AI chat</h2>
    <p>${html(text)}</p><button type="button" data-command="copy" class="copy">${icon('copy')}Copy question</button>
    <small class="copy-warning" role="status"></small></aside>`;
}

async function copyQuestion(button) {
  const box = button.closest('aside');
  const prompt = box.querySelector('p');
  try {
    await navigator.clipboard.writeText(prompt.textContent);
    button.innerHTML = icon('tick') + 'Copied';
    box.querySelector('small').textContent = 'Question copied to clipboard.';
  } catch {
    const range = document.createRange();
    range.selectNodeContents(prompt);
    const selection = window.getSelection();
    selection.removeAllRanges();
    selection.addRange(range);
    box.querySelector('small').textContent = 'Select the question above and copy it manually.';
  }
}

function feedback(v) {
  const f = v.feedback;
  const opts = v.question.options;
  const round = !v.review && v.step === 3;
  const next = (round || v.review) ? 'finish' : 'next';
  const nextLabel = v.review ? 'Back to Today' : round ? 'Finish' : 'Next question';
  const stage = v.practice ? 'Extra practice' : v.review ? 'Review' : 'Question ' + v.step + ' of 3';
  const score = v.results.filter(r=>!r.practice && r.correct).length;
  return `<section class="task feedback" aria-label="Feedback">
    <div class="question-top">${resultStatus(f.correct)}<span class="step-note">${stage}</span></div>
    <h1 tabindex="-1">${html(f.headline)}</h1>
    <p class="reason">${html(f.explanation)}</p>
    ${picked(opts[f.selected], opts[f.answer], f.correct)}
    <button type="button" class="alternate" data-command="alternate" aria-expanded="${alternate}" aria-controls="alternate">
      ${icon('swap')}${alternate ? 'Hide explanation' : 'Explain it another way'}${icon('down')}</button>
    <p class="explain-box" id="alternate" ${alternate?'':'hidden'}>${html(f.alternate)}</p>
    ${f.correct === false && v.coach ? mistakeTools(v.question.id) : ''}
    ${f.context ? `<p class="insight">${html(f.context)}</p>` : ''}
    ${round ? `<div class="round">
      <span>${v.replay ? 'Practice round' : 'Lesson complete'}</span><span>${score} of 3 correct on the first try</span>
    </div>
    <p class="insight">${html(f.insight)}${f.next_date ?
      `<span>${v.replay ? 'Original plan kept' : 'Next review'} · ${formatDay(f.next_date)}</span>` : ''}</p>
    ${takeaway(f.takeaway)}` : ''}
    <div class="actions">
      ${f.reinforce ? '<button class="soft" data-command="reinforce">Try an unscored example</button>' : ''}
      <button type="button" class="primary" data-command="${next}">${nextLabel} ${icon('arrow')}</button>
      ${round ? `<div class="round-actions">
        <button type="button" data-command="review">${icon('list')}Review answers</button>
        ${v.can_retry ? `<button type="button" data-command="retry">${icon('again')}Extra practice</button>` : ''}
      </div>` : ''}
    </div>
  </section>`;
}

function rowTitle(r, i) {
  if (r.practice && r.delay) return 'Extra practice · Unscored';
  if (r.delay) return 'Review · Day +' + r.delay + (r.late ? ' · Late' : '');
  return r.practice ? 'Practice ' + (i-2) : 'Question ' + r.step + ' · ' + stages[r.step-1];
}

function historyRows(results, reviews) {
  if (!results.length) return '<p class="quiet">Check your first answer to see it here.</p>';
  return `<ol class="history-list">${results.map((r,i) => {
    const label = `<div class="history-row"><div><strong>${rowTitle(r,i)}</strong>
      <small>${r.date ? formatDay(r.date) + ' · ' : ''}${confidenceLabels[r.confidence]} · ${r.hinted?'Hint used':'No hint'}</small></div>
      ${resultStatus(r.correct)}</div>`;
    const entry = reviews?.[i];
    if (!entry) return '<li>' + label + '</li>';
    return `<li><details class="review-item" data-qid="${html(entry.question_id)}">
      <summary>${label}${icon('down')}</summary>
      <div class="review-body"><p>${html(entry.title)}</p>${facts(entry)}<h3>${html(entry.prompt)}</h3>
       ${picked(entry.choice, entry.solution, r.correct)}
       <p>${html(entry.explanation)}</p><p class="quiet">${html(entry.alternate)}</p>
       ${r.correct === false && entry.coach && entry.question_id && panel.dataset.kind === 'review' ? mistakeTools(entry.question_id, i) : ''}
      </div>
    </details></li>`;
  }).join('')}</ol>`;
}

function paintCalendar(t) {
  const demo = byId('demo');
  demo.hidden = !t.preview;
  if (!t.preview) return;
  const distance = t.next_date && (Date.parse(t.next_date) - Date.parse(t.date)) / 86400000;
  const jump = (days, label) => days > 0 && days <= 31 && t.offset + days <= 90 ?
    `<button type="button" data-days="${days}">${label}</button>` : '';
  demo.innerHTML = `<strong>Practice calendar · ${formatDay(t.date)} · Day ${t.offset+1}</strong>
    ${jump(1,'Next day')}${distance > 1 && t.completed ? jump(distance,'Jump to ' + formatDay(t.next_date)) : ''}
    ${t.offset === 90 ? '<span>End of preview. Clear History in Help to start again.</span>' : ''}`;
}

function todayPage(t) {
  const cards = [];
  function tile(type, drawing, tag, title, note, action, label, id = '', secondary = '') {
    cards.push(`<article class="tile ${type}">
      <figure>${drawing}</figure><span class="eyebrow">${tag}</span>
      <h2>${html(title)}</h2><p>${html(note)}</p>
      <div class="tile-actions"><button class="${type === 'primary-tile' ? 'primary' : 'soft'}"
        data-command="${action}" data-value="${id}">${label} ${icon('arrow')}</button>${secondary}</div></article>`);
  }
  const v = data.view;
  const resume = !t.complete || (t.in_practice && !v.feedback);
  if (resume) {
    const kind = t.in_practice ? 'Extra practice' : t.replay ? 'Practice round' : 'Lesson ' + (t.completed + 1);
    const step = t.in_practice ? 'Your first result is saved.' :
      'Question ' + t.step + ' of 3' + (v.feedback ? ' · Your answer is saved.' : ' · Pick up where you left off.');
    tile('primary-tile', t.current === 'sampling' ? samplingArt('wheel') :
      v.scene === 'ads' ? samplingArt('mail') : art(v.scene), kind, t.current_title, step,
      'local', t.has_history ? 'Resume' : 'Begin');
  }
  for (const [i, check] of t.due.entries()) {
    const fresh = !check.resumed;
    tile(cards.length ? 'soft-tile' : 'primary-tile', i ? art('parcel') : art('books'),
      'One-question review' + (t.due.length > 1 ? ' · ' + (i+1) : ''),
      fresh ? 'Try a fresh case' : 'Return to your review',
      fresh ? 'Make a decision in a different setting. After you answer, see how it connects to an earlier lesson.' :
      'This is the same question you opened earlier. If you used a hint, that stays on record.',
      'begin-review', fresh ? 'Try it' : 'Resume', check.id,
      `<button class="later" data-command="later" data-value="${check.id}">Later</button>`);
  }
  if (t.can_start) {
    tile(cards.length ? 'soft-tile' : 'primary-tile', samplingArt('wheel'), 'Lesson 2 · 3 questions',
      t.next_title, 'A yellow dot stays in the same spot in every photo. What was the wheel doing?',
      resume ? 'confirm-start' : 'start', 'Start lesson');
  } else if (t.new_date && t.complete && t.new_date > t.date) {
    tile('soft-tile',samplingArt('wheel'),'Lesson 2 · ' + formatDay(t.new_date), t.next_title,
      'Your next lesson opens on ' + formatDay(t.new_date) + '. Until then, try a different example of today’s skill.',
      'restart-menu', 'Practice again');
  }
  const upcoming = t.next_date && t.next_date > t.date ? 'Next review on ' + formatDay(t.next_date) + '.' : '';
  if (!t.due.length && t.completed && !resume && !t.can_start) {
    const done = t.completed === t.total;
    const note = upcoming || (done ? 'You’ve reached the end of this two-lesson preview. You can revisit any example.' :
      'See what changed your mind and take a question into your next conversation.');
    const title = done ? 'You’ve finished both lessons' : 'That’s it for today';
    tile('primary-tile',art('medal'), done ? '2 lessons complete' : 'Lesson 1 complete',
        title, note, 'history','See your progress');
    if (!done) cards.reverse();
  }
  return `<section class="journey">
    <header><div><span class="date">${formatDay(t.date)}</span><h1 tabindex="-1">Today</h1></div>
      <div class="journey-progress">${t.completed} of ${t.total} lessons complete
        ${[1,2].map(i => `<i class="${t.completed>=i?'filled':''}"></i>`).join('')}</div>
    </header>
    ${t.done_today ? `<p class="note-line">${t.done_today} ${t.done_today === 1 ? 'review' : 'reviews'} completed today.</p>` : ''}
    ${t.later ? '<p class="note-line" role="status">Set aside for today. Missed reviews won’t count as mistakes.</p>' : ''}
    <div class="tiles">${cards.join('')}</div>
    <div class="library">
      ${t.complete ? `<button data-command="results">${icon('list')}Last results</button>` : ''}
      ${t.complete && !(t.new_date && t.new_date > t.date) ?
        `<button data-command="restart-menu">${icon('again')}Practice again</button>` : ''}
      ${(resume || t.can_start) && upcoming ? `<span class="quiet">${upcoming}</span>` : ''}
    </div>
  </section>`;
}

function dialog(kind, title, content) {
  panel.dataset.kind = kind;
  byId('panel-title').textContent = title;
  byId('panel-content').innerHTML = content;
  if (!panel.open) panel.showModal();
  panel.scrollTop = 0;
}

function showPanel(type, arg) {
  const v = data?.view;
  const t = data?.today;
  if (type === 'help') {
    const city = new Intl.DateTimeFormat().resolvedOptions().timeZone;
    const zones = new Set([t?.zone, city, 'Local', 'UTC', ...(Intl.supportedValuesOf?.('timeZone') || [])]);
    dialog(type,'How it works',`<div class="guide">
      <h3>Three decisions. One question to take with you.</h3>
      <p>Pick one of four settings for the same skill. Try changing the evidence. After three questions, copy a question to use in your next conversation. Copying never sends it anywhere.</p>
      <h3>What changes tomorrow?</h3>
      <p>A wrong answer, hint or Unsure brings a new case the day after you finish. Solve all three on your own without choosing Unsure and you’ll see it in three days. Come back to Today for the second lesson and up to two reviews per day.</p>
      <p>Extra practice keeps your first answers and review dates intact. Later hides a review for today. If its window closes, it counts as missed.</p>
      <h3>Optional AI coaching</h3>
      <p>On supported mistakes, “Explain my mistake” shares this question, its answer, your choice, confidence and hint use with the configured model. Replies stay in memory and may be wrong. The lesson always decides your result.</p>
      <h3>One learner per installation</h3>
      <p>${t?.preview ? 'This temporary calendar is separate from your saved lessons. Closing the preview server discards it.' :
        'Checked answers and hints stay on the device running ThinkWider.'} Anyone with access can view or clear this history. Unchecked choices disappear on reload.</p>
      ${t ? `<label for="zone">Learning time zone</label>
        <div class="settings-row"><select id="zone">${[...zones].filter(Boolean).map(z =>
          `<option value="${html(z)}" ${z === t.zone ? 'selected' : ''}>${z === 'Local' ? 'Lesson device time' : html(z)}</option>`).join('')}</select>
          <button data-command="zone">Save time zone</button></div>
        <p>Today is ${formatDay(t.date)} here. Existing dates stay the same.</p>` : ''}
      <label class="shortcut-toggle"><input type="checkbox" id="keys" ${shortcuts?'checked':''}>Keyboard shortcuts for this visit</label>
      <p>Press A, B or C to choose. Enter checks your answer. Escape closes a dialog.</p>
      ${t ? '<button class="danger" data-command="clear">Clear learning history…</button>' : ''}
    </div>`);
  } else if (type === 'clear') {
    dialog(type,'Clear learning history?',`<div class="guide">
      <p>This permanently clears answers, hints, reviews and saved progress for everyone using this installation. Your time zone stays the same.</p>
      <div class="settings-row"><button data-command="help">Cancel</button>
      <button class="warn" data-command="erase">Clear all history</button></div></div>`);
  } else if (type === 'setup') {
    dialog(type,'Set up AI coaching',`<div class="guide">
      <p>Both Mac preview launchers use written explanations only. You can finish the entire course without a model.</p>
      <h3>For a Tiiny installation</h3>
      <p>Ask the owner to verify the local model connection, access key and selected model in the agent settings. Start that chat model in TiinyOS. After settings change, reopen the lesson.</p>
      <button data-command="dismiss">Back to the lesson</button>
      ${!data.coaching ? '' : `<button data-command="recheck" data-question="${html(arg)}">Check again after setup</button>`}</div>`);
  } else if (type === 'restart-menu') {
    dialog(type,'Practice again',`<p class="quiet">Choose a setting for three practice questions. Your first answers and review dates stay the same.</p>
      ${topicPicker(v,true)}${t.completed === t.total ? `<div class="topics"><button data-command="restart" data-value="wheel">${icon('wheel')}The wheel in the photo</button></div>` : ''}`);
  } else if (type === 'confirm-start') {
    dialog(type,'Move on to lesson 2?',`<div class="guide"><p>This ends your optional practice. All checked answers stay in History.</p>
      <button data-command="dismiss">Keep practicing</button>
      <button data-command="start">End practice and start lesson 2</button></div>`);
  } else if (type === 'review') {
    dialog(type,'Review answers',`<p class="quiet">Round ${v.round} · ${html(t.current_title)}</p>${historyRows(v.results, v.feedback.reviews)}`);
    showExplanations(panel);
    const row = panel.querySelector('.review-item:has(.miss)') || panel.querySelector('.review-item');
    if (row) row.open = true;
  }
}

function timeline(round) {
  const first = round.rows[round.focus - 1];
  const moments = [['First attempt', first], ...round.checks.filter(c=>c.row).map(c=>
    [c.delay === 7 ? 'One-week review' : c.delay < 7 ? 'Next attempt' : 'Day +' + c.delay, c.row])];
  return `<div class="timeline">${moments.map(([tag,r]) => {
    const why = r.confidence === 'unknown' ? '' : ' · ' + confidenceLabels[r.confidence];
    const outcome = !r.correct ? 'Not quite' : r.hinted ? 'Correct with a hint' : 'Correct without a hint';
    return `<button data-command="jump" data-value="${html(r.question_id)}">
      <span><strong>${tag} · ${formatDay(r.date)}${r.late ? ' · Late' : ''}</strong>
      You chose “${html(r.choice)}”<small>${outcome}${why}</small></span>${icon('arrow')}</button>`;
  }).join('')}</div>`;
}

function pastRound(r) {
  const core = r.rows.filter(x=>!x.practice);
  const score = core.filter(x=>x.correct).length;
  const status = r.completed ? score + ' of 3 correct on the first try' : core.length + ' of 3 answered';
  const results = r.checks.flatMap(c=>[c.row,c.practice].filter(Boolean).map(row=>({...row,delay:c.delay})));
  const progress = {ready:'Ready', later:'Set aside', missed:'Missed', scheduled:'Scheduled'};
  const pending = r.checks.filter(c=>!c.row).map(c =>
    `<p class="note-line">Day +${c.delay} · ${formatDay(c.due)} · ${progress[c.status]}</p>`).join('');
  return `<details class="past"><summary><span>${html(r.title)}
      <small>${formatDay(r.completed || r.rows[0].date)} · ${html(r.scene)}${r.replay?' · Practice round':''}</small>
      <small>${status}</small></span>${icon('down')}</summary>
    ${r.replay?'':timeline(r)}
    ${historyRows(r.rows,r.rows)}
    ${r.checks.length ? `<h3 class="details-label">Follow-up reviews</h3>${results.length ? historyRows(results,results) : ''}${pending}` : ''}
    ${r.takeaway ? takeaway(r.takeaway) : ''}
    ${r.source ? `<p class="source-note">${html(r.source.note)} <a href="${html(r.source.url)}" target="_blank" rel="noopener noreferrer">${html(r.source.title)} ↗</a></p>` : ''}
  </details>`;
}

function showHistory(filter = 'all', date = '') {
  const labels = {all:'All', rates:'Counts & rates', sampling:'Time sampling'};
  const days = [...new Set(historyRowsData.flatMap(r=>[...r.rows,...r.checks.flatMap(c=>[c.row,c.practice])].filter(Boolean).map(x=>x.date)))].sort().reverse();
  const rounds = historyRowsData.filter(r=>(filter === 'all' || filter === r.unit) &&
    (!date || r.rows.some(x=>x.date === date) || r.checks.some(c=>c.row?.date === date || c.practice?.date === date)));
  const filters = Object.entries(labels).map(([k,label]) =>
      `<button data-command="filter" data-value="${k}" aria-pressed="${filter===k}">${label}</button>`).join('');
  dialog('history','History',historyRowsData.length ? `<div class="history-tools">${filters}
      <select id="date-filter" aria-label="Rounds with activity on">
        <option value="">All dates</option>${days.map(d=>`<option ${date===d?'selected':''} value="${d}">${formatDay(d)}</option>`).join('')}
      </select></div>${rounds.map(pastRound).join('') || '<p class="quiet">No answers match these filters.</p>'}` :
    '<p class="quiet">Check your first answer to see it here.</p>');
  const recent = panel.querySelector('.past:has(.timeline)') || panel.querySelector('.past');
  if (recent) recent.open = true;
}

async function openHistory() {
  historyFetch?.abort();
  const ctrl = historyFetch = new AbortController();
  dialog('history','History','<p role="status">Loading your answers…</p>');
  const timer = setTimeout(()=>ctrl.abort(),9000);
  try {
    const res = await fetch('./api/history',{headers:{'X-Lesson':'1', Accept:'application/json'},
      cache:'no-store',credentials:'same-origin',signal:ctrl.signal});
    if (!res.ok) throw new Error();
    const body = await res.json();
    if (ctrl !== historyFetch || !panel.open || panel.dataset.kind !== 'history') return;
    if (body.revision !== data.revision) { panel.close(); sync(); return }
    historyRowsData = body.rounds;
    showHistory();
  } catch {
    if (ctrl === historyFetch && panel.open && panel.dataset.kind === 'history') {
      dialog('history','History','<p class="quiet">Couldn’t load your history.</p><button data-command="history">Try again</button>');
    }
  } finally { clearTimeout(timer) }
}

function footer() {
  const v = data?.view;
  const save = offline ? 'Disconnected' : busy ? 'Syncing…' : !v ? '' :
    home ? (data.today.has_history ? 'Progress saved' : 'Ready to begin') : v.feedback ? 'Progress saved' : choice !== null ? 'Choice not submitted' :
    data.revision ? 'Progress saved' : 'Answers save automatically';
  byId('save').innerHTML = icon('save') + save;
  byId('shortcuts').innerHTML = shortcuts && v && !home && !offline && !v.feedback ?
    '<kbd>A</kbd><kbd>B</kbd><kbd>C</kbd> to select <kbd class="enter">Enter</kbd> to check' : '';
}

function render(focus, value) {
  const v = data.view;
  steps(v);
  byId('today').setAttribute('aria-current', home ? 'page' : 'false');
  paintCalendar(data.today);
  main.innerHTML = home ? todayPage(data.today) : `<article class="board ${v.feedback?.takeaway?'closing':''} ${v.feedback ? 'checked' : ''}">${casePanel(v)}${v.feedback ? feedback(v) : question(v)}</article>`;
  showExplanations(main);
  footer();
  const heading = main.querySelector('h1');
  if (focus === 'stage') {
    if (document.documentElement.scrollTop > 0) window.scrollTo(0,0);
    heading.focus({preventScroll:true});
    byId('announce').textContent = home ? 'Today' : v.feedback ? (v.feedback.correct ? 'Correct. ' : 'Not quite. ') + v.feedback.headline : v.question.title;
  } else if (focus) {
    const item = Array.from(main.querySelectorAll('button')).find(b => b.dataset.command === focus &&
      (value == null || value === b.dataset.value));
    item?.focus({preventScroll:true});
    if (focus === 'scene') byId('announce').textContent = v.question.title;
    if (focus === 'base') item?.scrollIntoView({block:'nearest'});
    if (focus === 'hint' && showHint) byId('announce').textContent = v.hint;
  }
}

function setBusy(value) {
  busy = value;
  main.setAttribute('aria-busy', String(busy));
  // Keep focused controls in the tab order on passive resync.
  main.querySelectorAll('button,input').forEach(item => { item.disabled = offline || posting });
  byId('history').disabled = !data || busy || offline;
  byId('today').disabled = !data || busy || offline;
  byId('demo').querySelectorAll('button').forEach(b => { b.disabled = busy || offline });
  byId('refresh').disabled = busy;
  footer();
}

function notify(text = '') {
  byId('message').textContent = text;
  byId('notice').hidden = !text;
  byId('refresh').textContent = offline ? 'Reconnect' : 'Dismiss';
  if (text && byId('notice').getBoundingClientRect().top < 0) byId('notice').scrollIntoView({block:'start'});
}

function setData(next, focus, value) {
  const changed = next.view.question.id !== data?.view.question.id;
  if (changed || (next.view.feedback && data?.revision !== next.revision) ||
      (next.revision !== data?.revision && !next.today.has_history && !next.view.hint)) {
    choice = base = null;
    sampleIndex = 0;
    confidence = 'unknown';
    alternate = false;
    showHint = true;
  }
  const dateChanged = next.today.date !== data?.today.date;
  const update = changed || data?.revision !== next.revision || dateChanged || data?.coaching !== next.coaching;
  data = next;
  offline = false;
  if (update) {
    home = next.today.start_home;
    historyRowsData = [];
    historyFetch?.abort();
    for (const entry of explanations.values()) entry.controller?.abort();
    explanations.clear();
    if (panel.open) panel.close();
    render(focus, value);
  }
}

function requestId() {
  return Array.from(crypto.getRandomValues(new Uint8Array(16)), b => b.toString(16).padStart(2,'0')).join('');
}

async function request(action) {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 9000);
  const headers = { 'X-Lesson':'1', Accept:'application/json' };
  const config = { headers, signal:controller.signal, cache:'no-store', credentials:'same-origin' };
  if (action) {
    config.method = 'POST';
    headers['Content-Type'] = 'application/json';
    config.body = JSON.stringify({revision:data.revision, request_id:requestId(), action});
  }
  try {
    const res = await fetch(action ? './api/action' : './api/session', config);
    const body = await res.json();
    if (!res.ok) {
      const error = new Error(body.error || 'Couldn’t read your progress.');
      error.status = res.status;
      throw error;
    }
    if (!Number.isInteger(body.revision) || !body.view?.question) throw new Error('Invalid response');
    return body;
  } finally { clearTimeout(timeout) }
}

async function sync(action) {
  if (busy) return;
  posting = Boolean(action);
  setBusy(true);
  try {
    const next = await request(action);
    const type = action?.type;
    const focus = type === 'hint' || type === 'scene' ? type : data ? 'stage' : '';
    setData(next, focus, action?.scene);
    if (pendingNotice) {
      notify('Connection restored. Check your saved progress before continuing.');
      pendingNotice = false;
    } else notify();
  } catch (err) {
    if (action) {
      // Never replay a submission on a timeout. The service may already have saved it.
      try {
        const current = await request();
        const changed = current.revision !== data.revision;
        setData(current, 'stage');
        notify(changed ? 'Progress changed. You’re seeing the latest saved step.' :
          err.status ? err.message : 'We couldn’t confirm that change. Check your choice and try again.');
        return;
      } catch { /* Wait for a working connection. */ }
      pendingNotice = true;
    }
    offline = true;
    if (!data) main.innerHTML = '<div class="loading">Waiting for the lesson to reconnect.</div>';
    notify(err.status && !action ? err.message :
      action ? 'Connection lost. Reconnect to check whether your answer was saved.' :
      'Can’t reach the lesson. Check the connection to your device.');
  } finally {
    posting = false;
    setBusy(false);
  }
}

function choose(index, focus) {
  choice = index;
  const radio = main.querySelectorAll('input[name="choice"]')[index];
  radio.checked = true;
  if (focus) radio.focus();
  byId('pick-error').hidden = true;
  footer();
}
function check() {
  if (choice === null) {
    byId('pick-error').hidden = false;
    main.querySelector('input[name="choice"]').focus();
    return;
  }
  sync({type:'answer', question_id:data.view.question.id, choice, confidence});
}

main.addEventListener('change', e => {
  if (e.target.name === 'choice') choose(Number(e.target.value), false);
});
main.addEventListener('click', e => {
  const btn = e.target.closest('button[data-command]');
  if (!btn || busy || offline || !data) return;
  const {command, value} = btn.dataset;
  const v = data.view;
  switch(command) {
    case 'local':
      if (data.today.start_home) sync({type:'resume'});
      else { home = false; render('stage') }
      break;
    case 'history': openHistory(); break;
    case 'reinforce':
    case 'start':
    case 'finish':
    case 'results':
    case 'leave': sync({type:command}); break;
    case 'begin-review':
    case 'later': sync({type:command === 'later' ? 'later' : 'review', id:Number(value)}); break;
    case 'copy': copyQuestion(btn); break;
    case 'setup': showPanel('setup',btn.dataset.question); break;
    case 'sample':
      sampleIndex = Number(value);
      render('sample',value);
      say(main.querySelector('.comparison p').textContent);
      break;
    case 'confidence':
      confidence = confidence === value ? 'unknown' : value;
      main.querySelectorAll('[data-command=confidence]').forEach(b =>
        b.setAttribute('aria-pressed', String(b.dataset.value === confidence)));
      break;
    case 'base':
      base = Number(value);
      render('base',value);
      byId('announce').textContent = main.querySelector('.comparison p').textContent;
      break;
    case 'alternate':
      alternate = !alternate;
      render(command);
      if (alternate) byId('alternate').scrollIntoView({block:'nearest'});
      break;
    case 'explain': explainMistake(btn.dataset.question); break;
    case 'review':
    case 'restart-menu':
    case 'confirm-start':
      showPanel(command);
      break;
    case 'hint':
      if (v.hint) {
        showHint = !showHint;
        render(command);
      } else sync({type:command,question_id:v.question.id});
      break;
    case 'check': check(); break;
    case 'scene':
      if (v.scene !== value) sync({type:command,scene:value});
      break;
    case 'next':
    case 'retry': sync({type:command}); break;
  }
});
byId('today').addEventListener('click', async () => {
  if (!data || busy || offline) return;
  await sync();
  if (offline) return;
  if (data.view.review) sync({type:'leave'});
  else { home = true; render('stage') }
});
byId('demo').addEventListener('click', e => {
  const btn = e.target.closest('button[data-days]');
  if (btn && data.today.preview && !offline && !busy) sync({type:'advance',days:Number(btn.dataset.days)});
});
byId('history').addEventListener('click', openHistory);
byId('help').addEventListener('click', () => showPanel('help'));
byId('refresh').addEventListener('click', () => offline ? sync() : notify());
panel.addEventListener('close', () => {
  historyFetch?.abort();
  historyRowsData = [];
  byId('panel-content').replaceChildren();
});
panel.addEventListener('click', e => {
  if (e.target === panel) {
    const b = panel.getBoundingClientRect();
    if (e.clientX < b.left || e.clientX > b.right || e.clientY < b.top || e.clientY > b.bottom) panel.close();
  }
  const btn = e.target.closest('button[data-command]');
  if (!btn || busy || offline) return;
  const {command, value, question} = btn.dataset;
  switch (command) {
    case 'setup': showPanel(command,question); break;
    case 'help': case 'clear': showPanel(command); break;
    case 'dismiss': panel.close(); break;
    case 'explain': explainMistake(question); break;
    case 'recheck': panel.close(); explainMistake(question); break;
    case 'copy': copyQuestion(btn); break;
    case 'filter':
      showHistory(value,byId('date-filter').value);
      panel.querySelector('[data-command=filter][aria-pressed=true]').focus();
      break;
    case 'jump': {
      const row = [...panel.querySelectorAll('.review-item')].find(x=>x.dataset.qid === value);
      if (row) {
        row.open = true;
        row.querySelector('summary').focus({preventScroll:true});
        row.scrollIntoView({block:'start'});
      }
      break;
    }
    case 'history': openHistory(); break;
    case 'start': panel.close(); sync({type:'start'}); break;
    case 'restart': panel.close(); sync({type:'restart',scene:value}); break;
    case 'zone': {
      const zone = byId('zone').value;
      panel.close();
      sync({type:'zone',zone});
      break;
    }
    case 'erase': panel.close(); sync({type:'clear',confirm:'clear-this-installation'}); break;
  }
});
panel.addEventListener('change', e => {
  if (e.target.id === 'date-filter') {
    showHistory(panel.querySelector('[data-command=filter][aria-pressed=true]').dataset.value,e.target.value);
    byId('date-filter').focus();
  }
});

panel.addEventListener('change', e => {
  if (e.target.id === 'keys') {
    shortcuts = e.target.checked;
    footer();
  }
});
document.addEventListener('keydown', e => {
  if (panel.open || e.repeat || e.altKey || e.ctrlKey || e.metaKey || e.isComposing ||
      busy || offline || home || !data || !shortcuts || data.view.feedback) return;
  const index = ['a','b','c'].indexOf(e.key.toLowerCase());
  if (index !== -1) {
    e.preventDefault();
    choose(index, true);
  } else if (e.key === 'Enter' && !e.target.closest('button') && choice !== null) {
    e.preventDefault();
    check();
  }
});
document.addEventListener('visibilitychange', () => {
  if (!document.hidden && !panel.open) sync();
});
window.addEventListener('pageshow', e => { if (e.persisted) sync() });
window.addEventListener('online', () => { if (offline) sync() });
sync();
