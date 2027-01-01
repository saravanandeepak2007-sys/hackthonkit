// Run in the browser on an empty disposable loopback dashboard with edit permissions.
// This creates two synthetic rows and leaves them in the disposable database.
(async () => {
  const assert = (ok, label) => { if (!ok) throw Error(label); };
  const rows = () => document.querySelectorAll('#list li');
  const first = selector => rows()[0].querySelector(selector);
  async function save(index) {
    rows()[index].querySelector('form').requestSubmit();
    for (let i = 0; i < 200 && busy; i++) await new Promise(resolve => setTimeout(resolve, 50));
    assert(!busy, 'save timeout');
  }
  assert(location.hostname === '127.0.0.1' && !busy && !(await request('')).length, 'use a fresh local account');
  await request('', 'POST', {title:'first', completed:false});
  await request('', 'POST', {title:'second', completed:false});
  await run();
  first('textarea').value = 'draft\nline two';
  first('input').click();
  rows()[1].querySelector('textarea').value = 'changed';
  await save(1);
  const [a, b] = await request('');
  assert(a.title === 'first' && !a.completed && b.title === 'changed', 'only second row should be saved');
  function checkDraft() {
    assert(first('textarea').value === 'draft\nline two' && first('input').checked, 'lost draft');
  }
  checkDraft();
  const fetchOriginal = window.fetch;
  try {
    window.fetch = async () => { throw new TypeError('offline'); };
    await save(0);
    assert(notice.textContent.includes('unavailable'), 'expected network error');
    checkDraft();
  } finally {
    window.fetch = fetchOriginal;
  }
  await request(a.id + '/', 'PUT', {title:'newer', completed:false}, a.tag);
  await save(0);
  assert(notice.textContent.includes('Another edit'), 'expected stale write rejection');
  checkDraft();
  await run();
  checkDraft();
  assert(first('form button').disabled && first('p').textContent.includes('newer'), 'missing conflict');
  first(':scope > button:last-child').click();
  assert(first('textarea').value === 'newer' && !first('input').checked, 'explicit discard');
  assert((await request(''))[0].title === 'newer', 'lost remote version');
  return 'drafts passed';
})();
