'use strict';

const byId = id => document.getElementById(id);
const html = s => String(s).replace(/[&<>"']/g, c => ({
  '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
})[c]);
const icons = {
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
const topics = {video:'Videos', coat:'Shopping', plant:'Plants'};
const subjects = {
  Late:['Subway delays', 'rail'], Sold:['Book sales', 'books'], Won:['School prizes', 'medal'],
  Damaged:['Parcel damage', 'parcel'], Bruised:['Apple harvest', 'fruit'], 'Late starts':['Movie times', 'cinema']
};
const stages = ['First look', 'Compare', 'Apply'];
const confidenceLabels = { sure:'Sure', unsure:'Unsure', unknown:'No rating' };
const main = byId('lesson');
const panel = byId('panel');
let data;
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
  byId('progress').innerHTML = '<ol aria-label="Lesson progress">' + stages.map((name, i) => {
    const done = v.results.some(r => !r.practice && r.step === i + 1);
    const current = !done && v.step === i+1;
    return `<li class="${done ? 'done' : current ? 'current' : ''}" ${current ? 'aria-current="step"' : ''}>
      <span>${done ? icon('tick') + '<span class="sr">Completed</span>' : i+1}</span>${name}</li>`;
  }).join('') + '</ol>';
}

function topicPicker(v, restart = false) {
  return `<div class="topics" role="group" aria-label="Choose a topic">${
    Object.entries(topics).map(([key,label]) => `
    <button type="button" data-command="${restart ? 'restart' : 'scene'}" data-value="${key}" ${
      restart ? '' : 'aria-pressed="' + (v.scene === key) + '"'}>${icon(key)}${label}</button>`).join('')
  }</div>`;
}

function facts(q) {
  if (q.groups[0].total === null) {
    const blocks = q.groups.map((g,i) => `<i class="group-${i}"></i>`.repeat(g.hits)).join('');
    const labels = q.groups.map((g,i) =>
      `<span class="group-${i}">${html(g.label)} <b>${g.hits}</b></span>`).join('');
    return `<div class="pictogram"><div class="ten" aria-hidden="true">${blocks}</div>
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
  const test = v.feedback?.experiment;
  const label = v.step === 1 ? topicPicker(v) : `<span class="caption">${html(title)}</span>`;
  return `<section class="case ${test?'interactive':''} ${v.step === 1?'intro':'detail'}" data-topic="${key}" aria-label="Example">
    ${test ? experiment(v) : `${label}<div class="drawing">${art(key)}</div>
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
  const label = v.practice ? 'Practice ' + (1 + v.results.filter(r => r.practice).length) + ' of 2' : 'Question ' + v.step + ' of 3';
  const expanded = Boolean(v.hint && showHint);
  return `<section class="task" aria-label="Answer the question">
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
  const suffix = reviewIndex == null ? '' : '-review-' + reviewIndex;
  return `<div class="mistake">
    <button type="button" class="ask-ai" id="ask-ai${suffix}" data-command="explain" data-question="${html(questionId)}"
      aria-controls="ai-note${suffix}" aria-labelledby="ai-action${suffix}" aria-describedby="ai-source${suffix}">
      ${icon('chat')}<span id="ai-action${suffix}">Explain my mistake</span><small id="ai-source${suffix}">Local AI</small>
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
  button.querySelector('span').textContent = text ? (open ? 'Hide AI explanation' : 'Show AI explanation') :
    controller ? 'Explain my mistake' : 'Try again';
  note.classList.toggle('generated', Boolean(text));
  if (controller) note.textContent = 'Preparing an explanation… You can move on at any time.';
  else if (text) note.textContent = open ? text : '';
  else if (reason === 'stale') note.textContent = 'This answer is out of date. Refresh to see your progress.';
  else note.textContent = modelMessages[reason] + ' You can use the lesson explanation above.';
}

const modelMessages = {
  not_configured: 'Local AI isn’t set up.',
  no_model: 'No local model is available.',
  unauthorized: 'The lesson can’t access the local model.',
  busy: 'Local AI is busy.',
  timeout: 'Local AI took too long to reply.',
  unavailable: 'Local AI is unavailable.',
  invalid: 'We couldn’t verify the AI explanation.'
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

function feedback(v) {
  const f = v.feedback;
  const opts = v.question.options;
  const round = v.step === 3;
  const next = round ? (v.can_retry ? 'retry' : 'restart-menu') : 'next';
  const nextLabel = round ? (v.can_retry ? 'Try another example' : 'New round') : 'Next question';
  return `<section class="task feedback" aria-label="Feedback">
    <div class="question-top">${resultStatus(f.correct)}
      <span class="step-note">${v.practice ? 'Extra practice' : 'Question ' + v.step + ' of 3'}</span>
    </div>
    <h1 tabindex="-1">${html(f.headline)}</h1>
    <p class="reason">${html(f.explanation)}</p>
    ${picked(opts[f.selected], opts[f.answer], f.correct)}
    <button type="button" class="alternate" data-command="alternate" aria-expanded="${alternate}" aria-controls="alternate">
      ${icon('swap')}${alternate ? 'Hide explanation' : 'Explain it another way'}${icon('down')}</button>
    <p class="explain-box" id="alternate" ${alternate?'':'hidden'}>${html(f.alternate)}</p>
    ${f.correct === false ? mistakeTools(v.question.id) : ''}
    ${f.takeaway ? `<aside class="takeaway" aria-labelledby="takeaway-title">
      <h2 id="takeaway-title">${icon('bulb')}A question for your next AI chat</h2>
      <p>${html(f.takeaway)}</p>
    </aside>` : ''}
    ${round ? `<div class="round">
      <span>Round complete</span><span>${v.results.filter(r=>!r.practice && r.correct).length} of 3 correct on the first try</span>
    </div>` : ''}
    <div class="actions">
      <button type="button" class="primary" data-command="${next}">${nextLabel} ${icon('arrow')}</button>
      ${round ? `<div class="round-actions">
        <button type="button" data-command="review">${icon('list')}Review answers</button>
        ${v.can_retry ? `<button type="button" data-command="restart-menu">${icon('again')}New round</button>` : ''}
      </div>` : ''}
    </div>
  </section>`;
}

function rowTitle(r, i) {
  return r.practice ? 'Practice ' + (i-2) : 'Question ' + r.step + ' · ' + stages[r.step-1];
}

function historyRows(results, reviews) {
  if (!results.length) return '<p class="quiet">Check your first answer to see it here.</p>';
  return `<ol class="history-list">${results.map((r,i) => {
    const label = `<div class="history-row"><div><strong>${rowTitle(r,i)}</strong>
      <small>${confidenceLabels[r.confidence]} · ${r.hinted?'Hint used':'No hint'}</small></div>
      ${resultStatus(r.correct)}</div>`;
    const entry = reviews?.[i];
    if (!entry) return '<li>' + label + '</li>';
    return `<li><details class="review-item">
      <summary>${label}${icon('down')}</summary>
      <div class="review-body"><p>${html(entry.title)}</p>${facts(entry)}<h3>${html(entry.prompt)}</h3>
       ${picked(entry.choice, entry.solution, r.correct)}
       <p>${html(entry.explanation)}</p><p class="quiet">${html(entry.alternate)}</p>
       ${r.correct === false && entry.question_id ? mistakeTools(entry.question_id, i) : ''}
      </div>
    </details></li>`;
  }).join('')}</ol>`;
}

function showPanel(type) {
  const v = data?.view;
  let title, content;
  if (type === 'help') {
    title = 'How it works';
    content = `<div class="guide">
      <h3>Find the question you didn’t know to ask.</h3>
      <p>It’s hard to ask AI about a gap you haven’t noticed. Start with a decision. When the facts change, see which question you wish you’d asked sooner.</p>
      <h3>Pick a topic</h3>
      <p>Start with videos, shopping, or plants. Each round has three questions based on sample data.</p>
      <h3>Check your thinking</h3>
      <p>Change your choice as often as you like before you check it. A hint or an “Unsure” on question 2 gives you more practice with the same skill.</p>
      <h3>Ask local AI</h3>
      <p>“Explain my mistake” shares this question, the correct answer, your choice, confidence and hint use with the configured local model. The app keeps replies in memory only. AI can make mistakes. It doesn’t grade your answers.</p>
      <h3>Take another shot</h3>
      <p>After question 3, review your answers or try up to two extra examples. Your first result stays in History.</p>
      <h3>Come back later</h3>
      <p>The app saves checked answers and hints on the device running the lesson. One installation shares one history. Unchecked choices disappear on reload.</p>
      <label class="shortcut-toggle"><input type="checkbox" id="keys" ${shortcuts?'checked':''}>Keyboard shortcuts for this visit</label>
      <p>Press A, B, or C to choose an answer. Press Enter to check it. Press Escape to close a dialog.</p>
    </div>`;
  } else if (type === 'restart-menu') {
    title = 'Choose your next topic';
    content = `<p class="quiet">Start a fresh set of three questions. History keeps your earlier results.</p>${topicPicker(v, true)}`;
  } else if (type === 'review') {
    title = 'Review answers';
    content = `<p class="quiet">Round ${v.round} · ${topics[v.scene]} · Select a question to see your choice and the explanation.</p>
      ${historyRows(v.results, v.feedback?.reviews)}`;
  } else {
    title = 'History';
    const note = v.round > v.previous_rounds.length + 1 ? '<p class="quiet">Showing the first round and ten most recent past rounds.</p>' : '';
    content = `<h3 class="round-title">Round ${v.round} · ${topics[v.scene]}</h3>
      ${historyRows(v.results,v.feedback?.reviews)}
      ${note}${v.previous_rounds.map(r => `<details class="past"><summary>Round ${r.round} · ${topics[r.scene]}${icon('down')}</summary>
        ${historyRows(r.results)}</details>`).join('')}`;
  }
  byId('panel-title').textContent = title;
  byId('panel-content').innerHTML = content;
  showExplanations(panel);
  if (type === 'review') {
    const row = panel.querySelector('.review-item:has(.miss)') || panel.querySelector('.review-item');
    if (row) row.open = true;
  }
  panel.showModal();
  panel.scrollTop = 0;
}

function footer() {
  const v = data?.view;
  const save = offline ? 'Disconnected' : busy ? 'Syncing…' : !v ? '' :
    v.feedback ? 'Progress saved' : choice !== null ? 'Choice not submitted' :
    data.revision ? 'Progress saved' : 'Answers save automatically';
  byId('save').innerHTML = icon('save') + save;
  byId('shortcuts').innerHTML = shortcuts && v && !offline && !v.feedback ?
    '<kbd>A</kbd><kbd>B</kbd><kbd>C</kbd> to select <kbd class="enter">Enter</kbd> to check' : '';
}

function render(focus, value) {
  const v = data.view;
  steps(v);
  main.innerHTML = `<article class="board ${v.feedback ? 'checked' : ''}">${casePanel(v)}${v.feedback ? feedback(v) : question(v)}</article>`;
  showExplanations(main);
  footer();
  const heading = main.querySelector('h1');
  if (focus === 'stage') {
    if (document.documentElement.scrollTop > 0) window.scrollTo(0,0);
    heading.focus({preventScroll:true});
    byId('announce').textContent = v.feedback ? (v.feedback.correct ? 'Correct. ' : 'Not quite. ') + v.feedback.headline : v.question.title;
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
  byId('history').disabled = !data || busy;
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
  if (changed || (next.view.feedback && data?.revision !== next.revision)) {
    choice = base = null;
    confidence = 'unknown';
    alternate = false;
    showHint = true;
  }
  const update = changed || data?.revision !== next.revision;
  data = next;
  offline = false;
  if (update) {
    for (const entry of explanations.values()) entry.controller?.abort();
    explanations.clear();
    if (panel.open && panel.querySelector('.review-item')) panel.close();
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
      showPanel(command);
      break;
    case 'hint':
      if (v.hint) {
        showHint = !showHint;
        render(command);
      } else sync({type:command});
      break;
    case 'check': check(); break;
    case 'scene':
      if (v.scene !== value) sync({type:command,scene:value});
      break;
    case 'next':
    case 'retry': sync({type:command}); break;
  }
});
byId('history').addEventListener('click', () => showPanel('history'));
byId('help').addEventListener('click', () => showPanel('help'));
byId('refresh').addEventListener('click', () => offline ? sync() : notify());

panel.addEventListener('click', e => {
  const explain = e.target.closest('[data-command="explain"]');
  if (explain && !offline && !busy) explainMistake(explain.dataset.question);
  const topic = e.target.closest('[data-command="restart"]');
  if (topic && !offline && !busy) {
    panel.close();
    sync({type:'restart', scene:topic.dataset.value});
  }
  if (e.target === panel) {
    const bounds = panel.getBoundingClientRect();
    if (e.clientX < bounds.left || e.clientX > bounds.right ||
        e.clientY < bounds.top || e.clientY > bounds.bottom) panel.close();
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
      busy || offline || !data || !shortcuts || data.view.feedback) return;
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
