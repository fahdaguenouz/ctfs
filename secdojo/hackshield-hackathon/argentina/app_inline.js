
const API = '/api/v1';
let token = localStorage.getItem('inkdrop_token');
let currentUser = JSON.parse(localStorage.getItem('inkdrop_user') || 'null');
let entries = [];
let currentEntry = null;
let saveTimer = null;
let isDirty = false;

// ===== VIEWS =====
function showView(name) {
  document.querySelectorAll('.view').forEach(v => v.classList.remove('active'));
  document.getElementById('view-' + name).classList.add('active');
}

// ===== TOAST =====
function showToast(msg, isError) {
  const t = document.getElementById('toast');
  t.textContent = msg;
  t.className = 'toast show' + (isError ? ' error' : '');
  setTimeout(() => t.className = 'toast', 3000);
}

// ===== USER MENU =====
function toggleMenu() {
  document.getElementById('userDrop').classList.toggle('open');
}
document.addEventListener('click', e => {
  if (!e.target.closest('.user-menu')) document.getElementById('userDrop')?.classList.remove('open');
});

// ===== AUTH: LOGIN =====
document.getElementById('login-form').addEventListener('submit', async e => {
  e.preventDefault();
  const err = document.getElementById('login-error');
  err.style.display = 'none';
  const email = document.getElementById('l-email').value.trim();
  const password = document.getElementById('l-pass').value;
  try {
    const res = await fetch(API + '/login', {
      method: 'POST', headers: {'Content-Type':'application/json'},
      body: JSON.stringify({ email, password })
    });
    const data = await res.json();
    if (!res.ok) { err.textContent = data.error; err.style.display = 'block'; return; }
    token = data.access_token;
    currentUser = data.user;
    localStorage.setItem('inkdrop_token', token);
    localStorage.setItem('inkdrop_user', JSON.stringify(currentUser));
    initApp();
  } catch(e) { err.textContent = 'Network error'; err.style.display = 'block'; }
});

// ===== AUTH: REGISTER =====
document.getElementById('register-form').addEventListener('submit', async e => {
  e.preventDefault();
  const err = document.getElementById('register-error');
  const suc = document.getElementById('register-success');
  err.style.display = 'none'; suc.style.display = 'none';
  const full_name = document.getElementById('r-name').value.trim();
  const email = document.getElementById('r-email').value.trim();
  const password = document.getElementById('r-pass').value;
  const password2 = document.getElementById('r-pass2').value;
  if (password !== password2) { err.textContent = 'Passwords do not match'; err.style.display = 'block'; return; }
  try {
    const res = await fetch(API + '/signup', {
      method: 'POST', headers: {'Content-Type':'application/json'},
      body: JSON.stringify({ email, password, full_name })
    });
    const data = await res.json();
    if (!res.ok) { err.textContent = data.error; err.style.display = 'block'; return; }
    if (data.message) {
      suc.innerHTML = '✓ ' + data.message + '<br><small>Check your inbox for the verification link.</small>';
      suc.style.display = 'block';
      document.getElementById('register-form').reset();
    } else if (data.access_token) {
      token = data.access_token; currentUser = data.user;
      localStorage.setItem('inkdrop_token', token);
      localStorage.setItem('inkdrop_user', JSON.stringify(currentUser));
      initApp();
    }
  } catch(e) { err.textContent = 'Network error'; err.style.display = 'block'; }
});

// ===== APP INIT =====
function initApp() {
  showView('app');
  renderUserInfo();
  loadEntries();
}

function getInitials(name) {
  if (!name) return '?';
  return name.split(' ').map(w => w[0]).join('').toUpperCase().slice(0,2);
}

function renderUserInfo() {
  if (!currentUser) return;
  const initials = getInitials(currentUser.full_name);
  document.getElementById('side-avatar').textContent = initials;
  document.getElementById('side-name').textContent = currentUser.full_name || currentUser.email;
  document.getElementById('side-plan').textContent = (currentUser.plan || 'free') + ' plan';
  document.getElementById('top-avatar').textContent = initials;
  document.getElementById('top-name').textContent = (currentUser.full_name || '').split(' ')[0] || 'User';
}

// ===== ENTRIES =====
async function loadEntries() {
  try {
    const res = await fetch(API + '/entries', { headers: {'Authorization': 'Bearer ' + token} });
    if (res.status === 401) { doLogout(); return; }
    const data = await res.json();
    entries = data.entries || [];
    renderEntryList(entries);
    if (entries.length > 0) selectEntry(entries[0]._id);
    else showEmptyState();
  } catch(e) { showToast('Failed to load entries', true); }
}

function renderEntryList(list) {
  const el = document.getElementById('entry-list');
  if (list.length === 0) {
    el.innerHTML = '<div style="padding:20px;text-align:center;color:var(--text-muted);font-size:13px">No entries yet.<br>Click ＋ New Entry to get started.</div>';
    return;
  }
  el.innerHTML = list.map(e => `
    <div class="entry-item ${currentEntry && currentEntry._id === e._id ? 'active' : ''}" onclick="selectEntry('${e._id}')" data-id="${e._id}">
      <div class="entry-title">${esc(e.title || 'Untitled')}</div>
      <div class="entry-preview">${esc(stripHtml(e.content || '').slice(0, 80))}</div>
      <div class="entry-date">${formatDate(e.updated_at || e.created_at)}</div>
    </div>
  `).join('');
}

function filterEntries(q) {
  if (!q) { renderEntryList(entries); return; }
  const low = q.toLowerCase();
  renderEntryList(entries.filter(e => (e.title||'').toLowerCase().includes(low) || (e.content||'').toLowerCase().includes(low)));
}

function selectEntry(id) {
  if (isDirty && currentEntry) saveEntry();
  currentEntry = entries.find(e => e._id === id);
  if (!currentEntry) return;
  document.getElementById('empty-state').style.display = 'none';
  document.getElementById('editor-container').style.display = '';
  document.getElementById('editor-title').value = currentEntry.title || '';
  document.getElementById('editor-content').innerHTML = currentEntry.content || '<p><br></p>';
  document.getElementById('editor-date').textContent = formatDateLong(currentEntry.created_at);
  updateWordCount();
  updateSaveStatus(true);
  renderEntryList(entries);
}

function showEmptyState() {
  document.getElementById('empty-state').style.display = '';
  document.getElementById('editor-container').style.display = 'none';
  currentEntry = null;
}

// ===== CREATE ENTRY =====
async function createNewEntry() {
  if (isDirty && currentEntry) await saveEntry();
  try {
    const res = await fetch(API + '/entries', {
      method: 'POST', headers: {'Authorization':'Bearer '+token, 'Content-Type':'application/json'},
      body: JSON.stringify({ title: 'Untitled', content: '' })
    });
    if (res.status === 401) { doLogout(); return; }
    const data = await res.json();
    entries.unshift(data.entry);
    renderEntryList(entries);
    selectEntry(data.entry._id);
    document.getElementById('editor-title').focus();
    document.getElementById('editor-title').select();
  } catch(e) { showToast('Failed to create entry', true); }
}

// ===== SAVE =====
function onEditorInput() {
  isDirty = true;
  updateSaveStatus(false);
  updateWordCount();
  clearTimeout(saveTimer);
  saveTimer = setTimeout(saveEntry, 1500);
}

document.getElementById('editor-title')?.addEventListener('input', () => {
  isDirty = true;
  updateSaveStatus(false);
  clearTimeout(saveTimer);
  saveTimer = setTimeout(saveEntry, 1500);
});

async function saveEntry() {
  if (!currentEntry || !isDirty) return;
  const title = document.getElementById('editor-title').value.trim() || 'Untitled';
  const content = document.getElementById('editor-content').innerHTML;
  try {
    await fetch(API + '/entries/' + currentEntry._id, {
      method: 'PUT', headers: {'Authorization':'Bearer '+token, 'Content-Type':'application/json'},
      body: JSON.stringify({ title, content })
    });
    currentEntry.title = title;
    currentEntry.content = content;
    currentEntry.updated_at = new Date().toISOString();
    isDirty = false;
    updateSaveStatus(true);
    renderEntryList(entries);
  } catch(e) { showToast('Failed to save', true); }
}

function updateSaveStatus(saved) {
  const el = document.getElementById('save-status');
  if (saved) el.innerHTML = '<span class="saved-dot"></span> Saved';
  else el.innerHTML = '<span class="saved-dot unsaved-dot"></span> Unsaved';
}

function updateWordCount() {
  const text = document.getElementById('editor-content')?.innerText || '';
  const words = text.trim().split(/\s+/).filter(w => w.length > 0).length;
  document.getElementById('word-count').textContent = words + ' word' + (words !== 1 ? 's' : '');
}

// ===== EXPORT PDF =====
async function exportPdf() {
  if (!currentEntry) return;
  if (isDirty) await saveEntry();
  try {
    const res = await fetch(API + '/entries/' + currentEntry._id + '/export', {
      headers: {'Authorization':'Bearer '+token}
    });
    if (!res.ok) { const d = await res.json(); showToast(d.error || 'Export failed', true); return; }
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a'); a.href = url;
    a.download = (currentEntry.title || 'export') + '.pdf';
    a.click(); URL.revokeObjectURL(url);
    showToast('PDF exported');
  } catch(e) { showToast('Export failed', true); }
}

// ===== SHARE =====
function shareEntry() {
  if (!currentEntry) return;
  document.getElementById('share-sub').textContent = '"' + (currentEntry.title||'Untitled') + '", Anyone with the link can view.';
  document.getElementById('share-link-row').style.display = 'none';
  document.getElementById('share-action').style.display = '';
  document.getElementById('shareModal').classList.add('open');
}

async function doShare() {
  if (!currentEntry) return;
  if (isDirty) await saveEntry();
  try {
    const res = await fetch(API + '/entries/' + currentEntry._id + '/share', {
      method: 'POST', headers: {'Authorization':'Bearer '+token}
    });
    const data = await res.json();
    if (!res.ok) { showToast(data.error || 'Share failed', true); return; }
    document.getElementById('shareLink').value = data.share_url;
    document.getElementById('share-link-row').style.display = 'flex';
    document.getElementById('share-action').style.display = 'none';
  } catch(e) { showToast('Share failed', true); }
}

function copyShareLink() {
  const inp = document.getElementById('shareLink');
  inp.select(); document.execCommand('copy');
  showToast('Link copied!');
}

function closeShare() { document.getElementById('shareModal').classList.remove('open'); }

// ===== EDITOR COMMANDS =====
function execCmd(cmd, value) {
  document.getElementById('editor-content').focus();
  if (cmd === 'formatBlock') document.execCommand(cmd, false, '<' + value + '>');
  else document.execCommand(cmd, false, value || null);
  onEditorInput();
}

function insertLink() {
  const url = prompt('Enter URL:');
  if (url) { document.execCommand('createLink', false, url); onEditorInput(); }
}

// ===== LOGOUT =====
function doLogout() {
  token = null; currentUser = null; entries = []; currentEntry = null;
  localStorage.removeItem('inkdrop_token');
  localStorage.removeItem('inkdrop_user');
  showView('login');
}

// ===== HELPERS =====
function esc(s) { if (!s) return ''; return s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;'); }
function stripHtml(s) { return s.replace(/<[^>]*>/g, ''); }
function formatDate(d) {
  if (!d) return '';
  try {
    const dt = new Date(d);
    const now = new Date();
    const diff = now - dt;
    if (diff < 60000) return 'Just now';
    if (diff < 3600000) return Math.floor(diff/60000) + ' min ago';
    if (diff < 86400000) return Math.floor(diff/3600000) + 'h ago';
    if (diff < 604800000) return Math.floor(diff/86400000) + 'd ago';
    return dt.toLocaleDateString('en-US', {month:'short', day:'numeric'});
  } catch(e) { return d; }
}
function formatDateLong(d) {
  if (!d) return '';
  try {
    const dt = new Date(d);
    return dt.toLocaleDateString('en-US', {weekday:'long', month:'long', day:'numeric', year:'numeric'});
  } catch(e) { return ''; }
}

// ===== ROUTING =====
document.querySelectorAll('.switch-link a').forEach(a => {
  a.addEventListener('click', e => { e.preventDefault(); showView(a.getAttribute('href').replace('/','') || 'login'); });
});

// Init
const pathMap = {'/login':'login', '/register':'register'};
const route = pathMap[location.pathname];
if (route && !token) { showView(route); }
else if (token && currentUser) { initApp(); }
else { showView('login'); }
