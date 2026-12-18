(function (root) {
  'use strict';
  const STRINGS = root.COURSE_STRINGS || {};
  // Translate interface text: {0}, {1}... take the arguments; placeholders without an argument are kept for a later replace.
  function t(text, ...args) {
    return (STRINGS[text] || text).replace(/\{(\d)\}/g, (match, index) => (index < args.length ? args[index] : match));
  }
  function normalize(value) {
    return String(value).normalize('NFD').replace(/\p{M}/gu, '').toLowerCase()
      .replace(/\bopc[\s-]*ua\b/g, 'opcua').replace(/[^\p{L}\p{N}#+.]+/gu, ' ').trim();
  }
  function tokens(value) {
    return normalize(value).split(/\s+/).filter(Boolean);
  }
  function matchWord(fieldTokens, word) {
    let best = 0;
    for (const token of fieldTokens) {
      if (token.startsWith(word)) return 1;
      if (word.length >= 4 && token.includes(word)) best = 0.5;
    }
    return best;
  }
  function search(chapters, query) {
    const words = [...new Set(tokens(query))];
    if (!words.length) return [];
    return chapters.map((chapter, index) => {
      const fields = [
        [tokens(`${chapter.number} ${String(chapter.number).padStart(2, '0')} ${chapter.title}`), 12],
        [tokens(chapter.tags.join(' ')), 8],
        [tokens(`${chapter.context} ${chapter.tier}`), 4],
      ];
      const topics = chapter.topics.map(topic => ({ topic, words: tokens(`${topic.title} ${topic.text}`), hits: 0 }));
      let score = 0;
      for (const word of words) {
        let best = 0;
        for (const [field, weight] of fields) best = Math.max(best, matchWord(field, word) * weight);
        for (const entry of topics) {
          const hit = matchWord(entry.words, word);
          if (hit) { entry.hits += hit; best = Math.max(best, hit * 2); }
        }
        if (!best) return null;
        score += best;
      }
      const matched = topics.filter(entry => entry.hits).sort((a, b) => b.hits - a.hits).slice(0, 3).map(entry => entry.topic);
      return { chapter, score, index, topics: matched };
    }).filter(Boolean).sort((a, b) => b.score - a.score || a.index - b.index);
  }
  function withTags(chapters, tags) {
    return chapters.filter(chapter => tags.every(tag => chapter.tags.includes(tag)));
  }
  function route(ids, hash) {
    if (!hash || hash === '#') return 0;
    try { return ids.indexOf(decodeURIComponent(hash.replace(/^#/, ''))); } catch { return -1; }
  }
  const api = { normalize, search, withTags, route, t };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  if (!root.document) return;
  root.Course = api;
  const doc = root.document;
  doc.documentElement.classList.add('js');
  const query = doc.querySelector('#course-search');
  const editable = 'input, textarea, select, [contenteditable]';

  function storageWarning(error, what) {
    if (error.name !== 'SecurityError' && error.name !== 'QuotaExceededError') throw error;
    console.warn(`${what} cannot be stored; browser storage is unavailable.`, error.name);
  }
  function readStore(key) {
    try { return root.localStorage.getItem(key); } catch (error) { storageWarning(error, key); return null; }
  }
  function writeStore(key, value) {
    try { root.localStorage.setItem(key, value); } catch (error) { storageWarning(error, key); }
  }

  // Switching language keeps the current slide or tier and does not repeat the prerequisite reminder.
  doc.querySelectorAll('.lang-switch a').forEach(link => link.addEventListener('click', () => {
    link.hash = root.location.hash;
    writeStore('optix-course-switched', doc.body.dataset.chapter);
  }));

  // One animation style for everyone: isometric blocks.
  doc.documentElement.dataset.anim = 'b';
  doc.addEventListener('keydown', event => {
    if (!query || event.key !== '/' || event.ctrlKey || event.metaKey || event.altKey) return;
    if (event.target.closest(editable) || doc.querySelector('dialog[open]')) return;
    event.preventDefault();
    query.focus();
    query.select();
  });

  if (doc.body.classList.contains('home-page')) home();
  else chapter();

  function home() {
    const chapters = root.COURSE_DATA || [];
    const blocks = Array.from(doc.querySelectorAll('.tier-block'));
    const tiers = doc.querySelector('.tiers');
    const resultsList = doc.querySelector('[data-search-results]');
    const status = doc.querySelector('[data-search-status]');
    const clear = doc.querySelector('[data-clear-search]');
    const chips = Array.from(doc.querySelectorAll('.chip'));
    const showTags = doc.querySelector('[data-show-tags]');
    const selected = new Set();
    const tiles = new Map(Array.from(doc.querySelectorAll('.chapter-tile')).map(tile => [tile.dataset.chapter, tile]));
    const homes = Array.from(tiers.querySelectorAll('.chapter-list')).map(list => [list, Array.from(list.children)]);
    const storeKey = 'optix-course-tiers';
    let collapsed = {};
    try { collapsed = JSON.parse(readStore(storeKey) || '{}') || {}; } catch { /* corrupt value: keep every tier expanded */ }

    function setBlock(block, expanded, persist) {
      const button = block.querySelector('.block-toggle');
      button.setAttribute('aria-expanded', String(expanded));
      doc.getElementById(button.getAttribute('aria-controls')).hidden = !expanded;
      if (!persist) return;
      if (expanded) delete collapsed[block.id]; else collapsed[block.id] = true;
      writeStore(storeKey, JSON.stringify(collapsed));
    }
    blocks.forEach(block => {
      setBlock(block, !collapsed[block.id], false);
      block.querySelector('.block-toggle').addEventListener('click', event => {
        setBlock(block, event.currentTarget.getAttribute('aria-expanded') !== 'true', true);
      });
    });
    doc.querySelector('[data-expand-all]').addEventListener('click', () => blocks.forEach(block => setBlock(block, true, true)));
    doc.querySelector('[data-collapse-all]').addEventListener('click', () => blocks.forEach(block => setBlock(block, false, true)));
    function reveal(hash) {
      const block = blocks.find(item => '#' + item.id === hash);
      if (!block) return;
      if (tiers.hidden) clearFilters();
      setBlock(block, true, true);
      block.scrollIntoView({ block: 'start' });
    }
    doc.querySelectorAll('.tier-nav a').forEach(link => link.addEventListener('click', () => reveal(link.hash)));
    root.addEventListener('hashchange', () => reveal(root.location.hash));

    function pattern(value) {
      const parts = [...new Set(tokens(value))].map(word => {
        const escaped = word === 'opcua' ? 'opc[\\s-]*ua' : word.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
        return word.length >= 4 ? escaped : `(?<![\\p{L}\\p{N}])${escaped}`;
      });
      return parts.length ? new RegExp(parts.join('|'), 'giu') : null;
    }
    function highlight(element, regex) {
      const walker = doc.createTreeWalker(element, NodeFilter.SHOW_TEXT);
      const nodes = [];
      while (walker.nextNode()) if (!walker.currentNode.parentElement.closest('.visually-hidden')) nodes.push(walker.currentNode);
      for (const node of nodes) {
        const text = node.nodeValue;
        const matches = [...text.matchAll(regex)];
        if (!matches.length) continue;
        const fragment = doc.createDocumentFragment();
        let last = 0;
        for (const match of matches) {
          const mark = doc.createElement('mark');
          mark.textContent = match[0];
          fragment.append(text.slice(last, match.index), mark);
          last = match.index + match[0].length;
        }
        fragment.append(text.slice(last));
        node.replaceWith(fragment);
      }
    }
    function reset(tile) {
      tile.querySelectorAll('mark').forEach(mark => mark.replaceWith(mark.textContent));
      tile.normalize();
      const matches = tile.querySelector('.tile-matches');
      matches.hidden = true;
      matches.querySelector('ul').replaceChildren();
    }
    function syncChips() {
      chips.forEach(chip => chip.setAttribute('aria-pressed', String(selected.has(chip.dataset.tag))));
    }
    function runFilter() {
      const text = query.value.trim();
      const tags = [...selected];
      tiles.forEach(reset);
      syncChips();
      const url = new URL(root.location.href);
      url.searchParams.delete('q');
      url.searchParams.delete('tag');
      if (!text && !tags.length) {
        homes.forEach(([list, items]) => list.append(...items));
        resultsList.replaceChildren();
        resultsList.hidden = true;
        tiers.hidden = false;
        clear.hidden = true;
        status.textContent = status.dataset.default;
        root.history.replaceState(null, '', url);
        return;
      }
      const pool = withTags(chapters, tags);
      const results = text ? search(pool, text) : pool.map(chapter => ({ chapter, topics: [] }));
      const regex = text ? pattern(text) : null;
      resultsList.replaceChildren(...results.map(result => {
        const tile = tiles.get(result.chapter.id);
        if (result.topics.length) {
          const matches = tile.querySelector('.tile-matches');
          matches.querySelector('ul').replaceChildren(...result.topics.map(topic => {
            const item = doc.createElement('li');
            const link = doc.createElement('a');
            link.href = topic.href;
            link.textContent = topic.title;
            item.append(link);
            return item;
          }));
          matches.hidden = false;
        }
        if (regex) highlight(tile, regex);
        return tile;
      }));
      resultsList.hidden = !results.length;
      tiers.hidden = true;
      clear.hidden = false;
      const filters = (text ? [`“${text}”`] : []).concat(tags).join(' + ');
      status.textContent = !results.length ? t('No chapter matches {0}.', filters)
        : results.length === 1 ? t('1 chapter matches {0}', filters) : t('{0} chapters match {1}', results.length, filters);
      if (text) url.searchParams.set('q', text);
      tags.forEach(tag => url.searchParams.append('tag', tag));
      root.history.replaceState(null, '', url);
    }
    function clearFilters() {
      query.value = '';
      selected.clear();
      runFilter();
    }
    doc.querySelector('.search-form').addEventListener('submit', event => { event.preventDefault(); runFilter(); });
    query.addEventListener('input', runFilter);
    clear.addEventListener('click', () => { clearFilters(); query.focus(); });
    chips.forEach(chip => chip.addEventListener('click', () => {
      if (!selected.delete(chip.dataset.tag)) selected.add(chip.dataset.tag);
      runFilter();
    }));
    if (showTags) showTags.addEventListener('click', () => {
      const on = showTags.getAttribute('aria-pressed') !== 'true';
      showTags.setAttribute('aria-pressed', String(on));
      showTags.textContent = on ? t('Hide tags') : t('Show tags');
      doc.body.classList.toggle('show-tags', on);
    });
    doc.querySelectorAll('.tag[data-tag]').forEach(button => button.addEventListener('click', () => {
      query.value = button.dataset.tag;
      runFilter();
      root.scrollTo(0, 0);
      query.focus();
    }));
    const params = new URL(root.location.href).searchParams;
    const known = new Set(chips.map(chip => chip.dataset.tag));
    params.getAll('tag').filter(tag => known.has(tag)).forEach(tag => selected.add(tag));
    query.value = params.get('q') || '';
    if (query.value || selected.size) runFilter();
    else if (root.location.hash) reveal(root.location.hash);
  }

  function chapter() {
    const deck = doc.querySelector('.deck');
    if (!deck) return;
    const slides = Array.from(deck.querySelectorAll('article.slide'));
    const ids = slides.map(slide => slide.id);
    const topicIds = [...new Set(slides.map(slide => slide.dataset.topicId))];
    const previous = deck.querySelector('[data-prev]');
    const next = deck.querySelector('[data-next]');
    const progress = deck.querySelector('[data-progress]');
    const routeError = deck.querySelector('.route-error');
    const nextChapter = deck.querySelector('.next-chapter');
    const sourcesButton = deck.querySelector('[data-sources-open]');
    const sourcesDialog = doc.querySelector('.sources-dialog');
    const prerequisites = doc.querySelector('.prerequisites');
    const sidebar = doc.querySelector('.topic-sidebar');
    const currentChapter = sidebar.querySelector('.nav-chapter[data-current]');
    const toggle = doc.querySelector('.topics-toggle');
    let selected = -1;

    // Scroll the sidebar just enough to show the current slide link, or center it when it is below the fold.
    function revealActive(center) {
      const link = sidebar.querySelector('[data-slide-link][aria-current]');
      if (!link) return;
      const box = link.getBoundingClientRect();
      const frame = sidebar.getBoundingClientRect();
      if (center) { if (box.bottom > frame.bottom) sidebar.scrollTop += box.top - frame.top - (frame.height - box.height) / 2; }
      else if (box.top < frame.top) sidebar.scrollTop -= frame.top - box.top + 8;
      else if (box.bottom > frame.bottom) sidebar.scrollTop += box.bottom - frame.bottom + 8;
    }
    // Keep the tiers in view, unless the current chapter starts in the lower half: then bring it to the top.
    function revealChapter() {
      const offset = sidebar.scrollTop + currentChapter.getBoundingClientRect().top - sidebar.getBoundingClientRect().top;
      sidebar.scrollTop = offset > sidebar.clientHeight / 2 ? offset - 8 : 0;
      revealActive(true);
    }
    function focusSlide() {
      const active = slides[selected];
      if (!active) return;
      const heading = active.querySelector('h2');
      heading.tabIndex = -1;
      heading.focus({ preventScroll: true });
    }
    function show(focus) {
      const index = route(ids, root.location.hash);
      selected = index;
      routeError.hidden = index !== -1;
      slides.forEach((slide, number) => {
        slide.hidden = number !== index;
        const references = slide.nextElementSibling;
        if (references && references.classList.contains('references')) references.hidden = number !== index;
      });
      previous.disabled = index <= 0;
      next.disabled = index < 0 || index === slides.length - 1;
      nextChapter.hidden = index !== slides.length - 1;
      sourcesButton.disabled = index < 0;
      if (index < 0) { progress.textContent = t('Unknown slide'); return; }
      const active = slides[index];
      progress.textContent = t('Topic {0} of {1} · Slide {2} of {3}', topicIds.indexOf(active.dataset.topicId) + 1, topicIds.length, index + 1, slides.length);
      sidebar.querySelectorAll('[data-slide-link]').forEach(link => {
        if (link.dataset.slideLink === active.id) link.setAttribute('aria-current', 'step');
        else link.removeAttribute('aria-current');
      });
      currentChapter.closest('.nav-tier').open = true;
      currentChapter.open = true;
      revealActive();
      doc.dispatchEvent(new CustomEvent('course:slide', { detail: { slide: active } }));
      if (focus) focusSlide();
    }
    function move(delta) {
      const destination = selected + delta;
      if (destination >= 0 && destination < slides.length) root.location.hash = ids[destination];
    }
    // Full screen shows the slide and the bar below it. The browser itself leaves it with Esc, or when the chapter changes.
    const fullscreenButton = deck.querySelector('[data-fullscreen]');
    function toggleFullscreen() {
      if (doc.fullscreenElement) doc.exitFullscreen();
      else if (doc.fullscreenEnabled) deck.requestFullscreen().catch(error => console.warn('Full screen is not available.', error.name));
    }
    fullscreenButton.hidden = !doc.fullscreenEnabled;
    fullscreenButton.addEventListener('click', toggleFullscreen);
    doc.addEventListener('fullscreenchange', () => fullscreenButton.setAttribute('aria-pressed', String(doc.fullscreenElement === deck)));
    previous.addEventListener('click', () => move(-1));
    next.addEventListener('click', () => move(1));
    root.addEventListener('hashchange', () => show(true));
    toggle.addEventListener('click', () => {
      const expanded = toggle.getAttribute('aria-expanded') !== 'true';
      toggle.setAttribute('aria-expanded', String(expanded));
      sidebar.classList.toggle('is-open', expanded);
      if (expanded) revealChapter();
    });
    sidebar.addEventListener('click', event => {
      const link = event.target.closest('[data-slide-link]');
      if (!link) return;
      sidebar.classList.remove('is-open');
      toggle.setAttribute('aria-expanded', 'false');
      if (link.hash === root.location.hash) show(true);
    });
    sourcesButton.addEventListener('click', () => {
      const active = slides[selected];
      const references = active.nextElementSibling;
      sourcesDialog.querySelector('[data-sources-topic]').textContent = active.dataset.topicTitle;
      sourcesDialog.querySelector('[data-sources-list]').replaceChildren(...Array.from(references.querySelectorAll('li'), item => item.cloneNode(true)));
      sourcesDialog.showModal();
    });
    sourcesDialog.addEventListener('close', () => sourcesButton.focus());
    doc.addEventListener('keydown', event => {
      if (doc.querySelector('dialog[open]') || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
      if (event.target.closest(editable) || root.getSelection().toString()) return;
      if (event.key.toLowerCase() === 'f') { event.preventDefault(); if (!event.repeat) toggleFullscreen(); return; }
      const back = event.key === 'ArrowLeft' || event.key === 'PageUp';
      if (back || event.key === 'ArrowRight' || event.key === 'PageDown') { event.preventDefault(); move(back ? -1 : 1); }
    });
    if (!root.location.hash && ids.length) root.history.replaceState(null, '', '#' + ids[0]);
    show(false);
    revealChapter();
    const switched = readStore('optix-course-switched') === doc.body.dataset.chapter;
    if (switched) root.localStorage.removeItem('optix-course-switched');
    if (prerequisites && !switched) {
      prerequisites.addEventListener('close', focusSlide);
      prerequisites.showModal();
    }
  }
})(typeof window === 'undefined' ? globalThis : window);
