(() => {
  'use strict';
  const filter = createReplyFilter(replyBlocklist);
  const tweet = 'article[data-testid="tweet"]';
  const quote = 'div[role="link"], [data-testid="quoteTweet"]';
  const active = new Map();
  let thread;
  let seenRoot = false;
  let scheduled = false;

  function restore(article) {
    const state = active.get(article);
    if (!state) return;
    state.button.remove();
    if (!state.expanded) article.style.setProperty('display', state.display, state.priority);
    active.delete(article);
  }

  function collapse(article, id, name) {
    const previous = active.get(article);
    if (previous?.id === id && previous.button === article.previousElementSibling) return;
    restore(article);
    const button = document.createElement('button');
    button.type = 'button';
    button.style.cssText = 'display:block;box-sizing:border-box;max-width:100%;padding:10px 16px;' +
      'background:#e8f5ff;color:#08446c;font:inherit;font-size:14px;overflow-wrap:anywhere;' +
      'cursor:pointer;text-align:start;border:0;border-radius:12px;margin:6px 0';
    const state = {
      id, button, expanded: false, display: article.style.display,
      priority: article.style.getPropertyPriority('display')
    };
    function render() {
      button.setAttribute('aria-expanded', String(state.expanded));
      button.textContent = (state.expanded ? '收起' : '展开') + ' @' + name + ' 的回复（本地名单）';
      if (state.expanded) article.style.setProperty('display', state.display, state.priority);
      else article.style.setProperty('display', 'none', 'important');
    }
    button.addEventListener('click', event => {
      event.stopPropagation();
      state.expanded = !state.expanded;
      render();
    });
    active.set(article, state);
    article.before(button);
    render();
  }

  function scan() {
    scheduled = false;
    const root = filter.threadId(location.pathname);
    if (root !== thread) {
      for (const article of active.keys()) restore(article);
      thread = root;
      seenRoot = false;
    }
    if (!root) return;

    const column = document.querySelector('[data-testid="primaryColumn"]');
    const keep = new Set();
    if (column) {
      // The focal post's time is below its body. Replies put it in the byline.
      // Ignore embedded quotes, which can carry their own name and timestamp.
      const rows = column.querySelectorAll(tweet + ', [data-testid="cellInnerDiv"] h2');
      for (const article of rows) {
        if (!article.matches(tweet)) {
          if (seenRoot && !article.closest(tweet)) break;
          continue;
        }
        if (article.parentElement.closest(tweet)) continue;
        const header = article.querySelector('[data-testid="User-Name"]');
        if (!header || header.closest(quote)) continue;
        const time = [...article.querySelectorAll('time')].find(el =>
          el.closest(tweet) === article && !el.closest(quote));
        const link = time?.closest('a[href]');
        if (!link) continue;
        if (link.origin === location.origin && filter.threadId(link.pathname) === root) {
          seenRoot = true;
          continue;
        }
        if (!seenRoot || !header.contains(link)) continue;
        const profile = header.querySelector('a[href]');
        const userId = header.dataset.userId || article.dataset.userId;
        const id = filter.match(root, profile?.href, link.href, userId);
        if (id) {
          collapse(article, id, profile.pathname.split('/')[1]);
          keep.add(article);
        }
      }
    }
    // X recycles timeline cells and can remove the focal post while scrolling.
    for (const article of active.keys()) if (!keep.has(article)) restore(article);
  }

  function schedule() {
    if (scheduled || (!thread && !filter.threadId(location.pathname))) return;
    scheduled = true;
    requestAnimationFrame(scan);
  }

  new MutationObserver(schedule).observe(document.documentElement, {
    subtree: true, childList: true, attributeFilter: ['href', 'data-testid', 'data-user-id', 'role']
  });
  window.addEventListener('popstate', schedule);
  window.navigation?.addEventListener('currententrychange', schedule);
  scan();
})();
