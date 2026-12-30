function createReplyFilter(accounts) {
  const handles = new Set(accounts.map(([name]) => name.toLowerCase()));
  const ids = new Set(accounts.map(([, id]) => id));

  function threadId(path) {
    return /^\/(?:[a-z0-9_]{1,15}|i\/web)\/status\/(\d+)\/?$/i.exec(path)?.[1] ?? null;
  }

  function localPath(href) {
    if (!href) return '';
    try {
      const url = new URL(href, 'https://x.com/');
      return url.origin === 'https://x.com' ? url.pathname : '';
    } catch {
      return '';
    }
  }

  function match(root, profile, permalink, userId) {
    const author = /^\/([a-z0-9_]{1,15})\/?$/i.exec(localPath(profile))?.[1]?.toLowerCase();
    const post = /^\/([a-z0-9_]{1,15})\/status\/(\d+)\/?$/i.exec(localPath(permalink));
    if (!root || !author || post?.[1].toLowerCase() !== author) return null;
    // Snowflakes can differ by less than Number's precision.
    if (BigInt(post[2]) <= BigInt(root)) return null;
    const listed = userId ? ids.has(userId) : handles.has(author);
    return listed ? post[2] : null;
  }

  return { threadId, match };
}
