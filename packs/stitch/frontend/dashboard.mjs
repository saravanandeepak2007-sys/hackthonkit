// Import from a reviewed same-origin frontend. Tokens stay in the Django page.
export function dashboard(csrf = () => document.querySelector('[name=csrfmiddlewaretoken]')?.value) {
  const itemPath = id => {
    if (!Number.isSafeInteger(id) || id < 1) throw new RangeError('Invalid item ID');
    return 'items/' + id + '/';
  };
  async function request(path, method = 'GET', body, tag) {
    const headers = {Accept: 'application/json'};
    if (method !== 'GET') {
      const token = csrf();
      if (!token) throw new Error('Sign in again');
      headers['X-CSRFToken'] = token;
      if (body !== undefined) headers['Content-Type'] = 'application/json';
    }
    if (method === 'PUT' || method === 'DELETE') {
      if (!/^"[a-f0-9]{64}"$/.test(tag)) throw new Error('Refresh the item version');
      headers['If-Match'] = tag;
    }
    const response = await fetch('/dashboard/api/' + path, {
      method, headers, body: JSON.stringify(body), signal: AbortSignal.timeout(8000),
      credentials: 'same-origin', mode: 'same-origin', redirect: 'error', cache: 'no-store'
    });
    if (!response.ok) {
      throw Object.assign(new Error('Dashboard request failed'), {status: response.status});
    }
    if (response.status === 204) return;
    if (response.headers.get('Content-Type')?.split(';')[0] !== 'application/json') {
      throw new Error('Unexpected response');
    }
    const data = await response.json();
    if (Array.isArray(data)) {
      return {data, tags: JSON.parse(response.headers.get('X-Item-ETags') || '{}'),
              hasNext: response.headers.get('X-Has-Next') === 'true'};
    }
    return {data, tag: response.headers.get('ETag'),
            offset: Number(response.headers.get('X-Item-Offset'))};
  }
  return {
    me: () => request('me/'),
    list(offset = 0) {
      if (!Number.isSafeInteger(offset) || offset < 0 || offset > 1000000) throw new RangeError('Invalid offset');
      return request('items/?offset=' + offset);
    },
    create: ({title, completed}) => request('items/', 'POST', {title, completed}),
    read: id => request(itemPath(id)),
    save: (id, {title, completed}, tag) => request(itemPath(id), 'PUT', {title, completed}, tag),
    remove: (id, tag) => request(itemPath(id), 'DELETE', undefined, tag)
  };
}
