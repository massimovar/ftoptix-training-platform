/**
 * Quiz Engine — FT Optix Training Quiz App
 * Supports: single-choice, multi-choice, true/false
 * With leaderboard score submission
 */
(function () {
  'use strict';

  // --- State ---
  let questions = [];
  let currentIndex = 0;
  let answers = []; // per question: null, option index, index array (multi-choice) or boolean (true/false)
  let playerName = '';
  let dayNumber = 0;
  let submissionId = 0;

  // --- DOM refs ---
  const namePrompt = document.getElementById('namePrompt');
  const playerNameInput = document.getElementById('playerNameInput');
  const btnStartQuiz = document.getElementById('btnStartQuiz');
  const progressWrapper = document.getElementById('progressWrapper');
  const quizContainer = document.getElementById('quizContainer');
  const resultsContainer = document.getElementById('resultsContainer');
  const reviewContainer = document.getElementById('reviewContainer');
  const progressBar = document.getElementById('progressBar');
  const progressText = document.getElementById('progressText');
  const scoreCircle = document.getElementById('scoreCircle');
  const scoreValue = document.getElementById('scoreValue');
  const scoreDetail = document.getElementById('scoreDetail');
  const scoreFeedback = document.getElementById('scoreFeedback');
  const submissionStatus = document.getElementById('submissionStatus');
  const resultsTitle = document.getElementById('resultsTitle');
  const btnReview = document.getElementById('btnReview');
  const btnRetry = document.getElementById('btnRetry');

  // --- Init ---
  function init() {
    dayNumber = parseInt(new URLSearchParams(window.location.search).get('day'), 10);
    if (!dayNumber || dayNumber < 1 || dayNumber > 4) {
      namePrompt.innerHTML = '<p class="error">Invalid quiz day. <a href="index.html">Go back</a></p>';
      return;
    }
    document.title = `Day ${dayNumber} Quiz — FT Optix Training`;

    // Restore player name from session
    const saved = sessionStorage.getItem('quiz-player');
    if (saved) playerNameInput.value = saved;

    btnStartQuiz.addEventListener('click', startQuiz);
    playerNameInput.addEventListener('keydown', (e) => {
      if (e.key === 'Enter') startQuiz();
    });
  }

  async function startQuiz() {
    const name = playerNameInput.value.trim();
    if (!name) {
      playerNameInput.classList.add('input-error');
      playerNameInput.focus();
      return;
    }
    playerName = name;
    sessionStorage.setItem('quiz-player', playerName);

    try {
      const resp = await fetch(`data/day${dayNumber}.json`);
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      questions = (await resp.json()).questions || [];
      if (questions.length === 0) throw new Error('No questions found');
    } catch (err) {
      quizContainer.innerHTML = `<p class="error">Failed to load quiz: ${escapeHtml(err.message)}. <a href="index.html">Go back</a></p>`;
      quizContainer.classList.remove('hidden');
      namePrompt.classList.add('hidden');
      return;
    }

    answers = new Array(questions.length).fill(null);
    namePrompt.classList.add('hidden');
    progressWrapper.classList.remove('hidden');
    progressText.classList.remove('hidden');
    quizContainer.classList.remove('hidden');
    renderQuestion();
  }

  // --- Render Question ---
  function renderQuestion() {
    const q = questions[currentIndex];
    const total = questions.length;
    progressBar.style.width = (currentIndex / total) * 100 + '%';
    progressText.textContent = `Question ${currentIndex + 1} / ${total}`;

    quizContainer.innerHTML = `<div class="question-card${q.bonus ? ' bonus-card' : ''}">` +
      (q.bonus ? '<div class="bonus-badge">🎉 Bonus — does not count toward your score</div>' : '') +
      `<div class="question-number">Question ${currentIndex + 1}</div>` +
      `<h3 class="question-text">${escapeHtml(q.question)}</h3>` +
      renderOptions(q) +
      '<div class="question-nav">' +
      (currentIndex > 0 ? '<button class="btn btn-secondary" onclick="QuizEngine.prev()">← Previous</button>' : '<span></span>') +
      (currentIndex < total - 1
        ? '<button class="btn btn-primary" onclick="QuizEngine.next()">Next →</button>'
        : '<button class="btn btn-primary" onclick="QuizEngine.finish()">Finish Quiz</button>') +
      '</div></div>';
  }

  // Input values are JSON literals (option index or true/false); a saved answer is rendered pre-checked.
  function renderOptions(q) {
    const multi = q.type === 'multi-choice';
    const trueFalse = q.type === 'true-false';
    const saved = [].concat(answers[currentIndex]).map(String); // unanswered (null) matches no value
    const options = (trueFalse ? ['True', 'False'] : q.options).map((opt, i) => {
      const value = String(trueFalse ? i === 0 : i);
      return `<label class="option-label">
        <input type="${multi ? 'checkbox' : 'radio'}" name="q${currentIndex}" value="${value}"${saved.includes(value) ? ' checked' : ''} onchange="QuizEngine.saveAnswer()">
        <span class="option-text">${escapeHtml(opt)}</span>
      </label>`;
    });
    return (multi ? '<p class="hint">Select all that apply</p>' : '') +
      `<div class="options" data-type="${multi ? 'multi' : 'single'}">${options.join('')}</div>`;
  }

  function saveAnswer() {
    const checked = quizContainer.querySelectorAll(`input[name="q${currentIndex}"]:checked`);
    const values = Array.from(checked, el => JSON.parse(el.value));
    answers[currentIndex] = questions[currentIndex].type === 'multi-choice' ? values : values.length ? values[0] : null;
  }

  // --- Navigation ---
  function move(step) {
    saveAnswer();
    const target = currentIndex + step;
    if (target < 0 || target >= questions.length) return;
    currentIndex = target;
    renderQuestion();
  }

  // --- Finish & Score ---
  function finish() {
    saveAnswer();
    progressBar.style.width = '100%';
    progressText.textContent = 'Complete';
    quizContainer.classList.add('hidden');
    resultsContainer.classList.remove('hidden');

    // Bonus questions do not count toward the score
    const scoredTotal = questions.filter(q => !q.bonus).length;
    const correct = questions.filter((q, i) => !q.bonus && isCorrect(q, answers[i])).length;
    const pct = Math.round((correct / scoredTotal) * 100);
    scoreValue.textContent = pct + '%';
    scoreDetail.textContent = `${correct} / ${scoredTotal} correct`;

    const [grade, feedback] = pct >= 80 ? ['pass', 'Great job! You passed.']
      : pct >= 60 ? ['warn', 'Almost there — review the topics you missed.']
      : ['fail', 'You need more practice. Review the training material.'];
    scoreCircle.className = `score-circle score-${grade}`;
    scoreFeedback.textContent = feedback;

    resultsTitle.textContent = `Day ${new URLSearchParams(window.location.search).get('day')} — Results`;
    submitScore(correct, scoredTotal);
  }

  async function submitScore(score, total) {
    const attemptId = ++submissionId;
    submissionStatus.textContent = 'Submitting score...';
    let status = 'Score recorded on the leaderboard.';
    try {
      const response = await fetch('/api/scores', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ player: playerName, day: dayNumber, score, total }),
      });
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      if ((await response.json()).ok !== true) throw new Error('Missing score acknowledgement');
    } catch (e) {
      status = 'Score submission not confirmed. Your calculated result is shown above.';
      console.warn('Could not submit score:', e.message);
    }
    // A Retry started meanwhile makes this response stale
    if (attemptId === submissionId) submissionStatus.textContent = status;
  }

  function isCorrect(q, answer) {
    if (answer == null) return false;
    if (q.type !== 'multi-choice') return answer === q.answer;
    return Array.isArray(answer) && JSON.stringify([...answer].sort()) === JSON.stringify([...q.answer].sort());
  }

  // --- Review ---
  btnReview.addEventListener('click', () => {
    const hidden = reviewContainer.classList.toggle('hidden');
    if (!hidden) renderReview();
    btnReview.textContent = hidden ? 'Review Answers' : 'Hide Review';
  });

  btnRetry.addEventListener('click', () => {
    submissionId++;
    submissionStatus.textContent = '';
    currentIndex = 0;
    answers = new Array(questions.length).fill(null);
    resultsContainer.classList.add('hidden');
    reviewContainer.classList.add('hidden');
    quizContainer.classList.remove('hidden');
    btnReview.textContent = 'Review Answers';
    renderQuestion();
  });

  function renderReview() {
    reviewContainer.innerHTML = questions.map((q, i) => {
      const correct = isCorrect(q, answers[i]);
      return `<div class="review-item ${correct ? 'review-correct' : 'review-wrong'}">` +
        `<div class="review-status">${correct ? '✓' : '✗'}</div><div class="review-body">` +
        `<p class="review-question"><strong>Q${i + 1}:</strong> ${escapeHtml(q.question)}</p>` +
        `<p class="review-your-answer">Your answer: <span>${formatAnswer(q, answers[i])}</span></p>` +
        (correct ? '' : `<p class="review-correct-answer">Correct: <span>${formatAnswer(q, q.answer)}</span></p>`) +
        (q.explanation ? `<p class="review-explanation">${escapeHtml(q.explanation)}</p>` : '') +
        '</div></div>';
    }).join('');
  }

  function formatAnswer(q, answer) {
    if (answer == null) return '<em>No answer</em>';
    if (q.type === 'true-false') return answer ? 'True' : 'False';
    return [].concat(answer).map(i => escapeHtml(q.options[i])).join(', ');
  }

  // --- Utilities ---
  function escapeHtml(str) {
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
  }

  // --- Public API ---
  window.QuizEngine = { next: () => move(1), prev: () => move(-1), finish, saveAnswer };
  init();
})();
