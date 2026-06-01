// ── STATE ──
let chatHistory = [];
let currentTripId = null;
let sidebarOpen = true;
let isLoading = false;

// ── INIT ──
document.addEventListener('DOMContentLoaded', () => {
  loadSavedTrips();
  checkMobile();
});

function checkMobile() {
  if (window.innerWidth <= 768) {
    sidebarOpen = false;
    document.getElementById('sidebar').classList.remove('open');
    document.getElementById('main').classList.add('full');
  }
}

// ── SIDEBAR ──
function toggleSidebar() {
  const sidebar = document.getElementById('sidebar');
  const main = document.getElementById('main');
  if (window.innerWidth <= 768) {
    sidebar.classList.toggle('open');
  } else {
    sidebarOpen = !sidebarOpen;
    sidebar.classList.toggle('collapsed', !sidebarOpen);
    main.classList.toggle('full', !sidebarOpen);
  }
}

// ── CHAT FLOW ──
function sendFromWelcome() {
  const input = document.getElementById('welcomeInput');
  const msg = input.value.trim();
  if (!msg) return;
  startChat(msg);
}

function quickStart(msg) {
  startChat(msg);
}

function startChat(msg) {
  document.getElementById('welcomeScreen').style.display = 'none';
  document.getElementById('chatScreen').style.display = 'flex';
  document.getElementById('saveBtn').style.display = 'flex';
  document.getElementById('copyBtn').style.display = 'flex';
  currentTripId = null;
  chatHistory = [];
  document.getElementById('chatWindow').innerHTML = '';
  sendChatMessage(msg);
}

function newChat() {
  currentTripId = null;
  chatHistory = [];
  document.getElementById('chatWindow').innerHTML = '';
  document.getElementById('welcomeScreen').style.display = 'flex';
  document.getElementById('chatScreen').style.display = 'none';
  document.getElementById('saveBtn').style.display = 'none';
  document.getElementById('copyBtn').style.display = 'none';
  document.getElementById('topbarTitle').textContent = 'AI Trip Planner';
  document.querySelectorAll('.trip-item').forEach(el => el.classList.remove('active'));
}

function handleKey(e) {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault();
    sendMessage();
  }
}

function autoResize(el) {
  el.style.height = 'auto';
  el.style.height = Math.min(el.scrollHeight, 160) + 'px';
}

function sendHint(hint) {
  document.getElementById('chatInput').value = hint;
  sendMessage();
}

function sendMessage() {
  const input = document.getElementById('chatInput');
  const msg = input.value.trim();
  if (!msg || isLoading) return;
  input.value = '';
  input.style.height = 'auto';
  sendChatMessage(msg);
}

async function sendChatMessage(msg) {
  isLoading = true;
  addMessage('user', msg);
  chatHistory.push({ role: 'user', content: msg });

  const typing = addTyping();

  try {
    const res = await fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message: msg, history: chatHistory, trip_id: currentTripId })
    });
    const data = await res.json();
    removeTyping(typing);

    const reply = data.reply;
    addMessage('ai', reply);
    chatHistory.push({ role: 'model', content: reply });

    // Auto-extract title from first AI message
    if (chatHistory.length === 2) {
      const destMatch = msg.match(/to\s+([A-Z][a-zA-Z\s]+?)(?:\s+for|\s+in|\s+on|$)/i);
      if (destMatch) {
        document.getElementById('topbarTitle').textContent = '✦ ' + destMatch[1].trim();
      }
    }
  } catch (err) {
    removeTyping(typing);
    addMessage('ai', '✦ Sorry, something went wrong. Please check your API key and try again.');
  }
  isLoading = false;
}

function addMessage(role, text) {
  const win = document.getElementById('chatWindow');
  const div = document.createElement('div');
  div.className = `msg ${role}`;

  const avatar = document.createElement('div');
  avatar.className = 'msg-avatar';
  avatar.textContent = role === 'ai' ? '✦' : '👤';

  const content = document.createElement('div');
  content.className = 'msg-content';
  content.textContent = text;

  // Bold formatting for **text**
  content.innerHTML = content.innerHTML
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/\*(.+?)\*/g, '<em>$1</em>');

  div.appendChild(avatar);
  div.appendChild(content);
  win.appendChild(div);
  win.scrollTop = win.scrollHeight;
  return div;
}

function addTyping() {
  const win = document.getElementById('chatWindow');
  const div = document.createElement('div');
  div.className = 'msg ai typing-bubble';
  div.id = 'typingIndicator';
  div.innerHTML = `<div class="msg-avatar">✦</div><div class="msg-content"><span class="dot"></span><span class="dot"></span><span class="dot"></span></div>`;
  win.appendChild(div);
  win.scrollTop = win.scrollHeight;
  return div;
}

function removeTyping(el) {
  if (el && el.parentNode) el.parentNode.removeChild(el);
}

// ── SAVE TRIPS ──
async function saveCurrentTrip() {
  if (chatHistory.length === 0) { showToast('Nothing to save yet!'); return; }

  const firstUser = chatHistory.find(m => m.role === 'user');
  const title = extractTitle(firstUser?.content || 'My Trip');
  const destination = extractDestination(firstUser?.content || '');

  try {
    const res = await fetch('/api/save-trip', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        title,
        destination,
        history: chatHistory,
        summary: firstUser?.content || ''
      })
    });
    const data = await res.json();
    currentTripId = data.trip_id;
    showToast('✦ Trip saved!');
    loadSavedTrips();
  } catch (err) {
    showToast('Could not save trip');
  }
}

function extractTitle(msg) {
  const match = msg.match(/trip to ([A-Za-z\s]+?)(?:\s+for|\s+in|\s+on|$)/i);
  return match ? match[1].trim() : msg.slice(0, 28) + '...';
}

function extractDestination(msg) {
  const match = msg.match(/to ([A-Za-z\s]+?)(?:\s+for|\s+in|\s+on|$)/i);
  return match ? match[1].trim() : '';
}

async function loadSavedTrips() {
  try {
    const res = await fetch('/api/get-trips');
    const trips = await res.json();
    const list = document.getElementById('savedTripsList');

    if (trips.length === 0) {
      list.innerHTML = '<div class="empty-trips">No saved trips yet</div>';
      return;
    }

    list.innerHTML = trips.map(t => `
      <div class="trip-item ${t.id === currentTripId ? 'active' : ''}" onclick="loadTrip('${t.id}')">
        <div class="trip-info">
          <div class="trip-name">✦ ${t.title}</div>
          <div class="trip-date">${t.created_at}</div>
        </div>
        <button class="trip-del" onclick="deleteTrip(event, '${t.id}')" title="Delete">✕</button>
      </div>
    `).join('');
  } catch (err) {}
}

async function loadTrip(id) {
  try {
    const res = await fetch(`/api/get-trip/${id}`);
    const trip = await res.json();
    if (trip.error) return;

    currentTripId = id;
    chatHistory = trip.history || [];

    document.getElementById('welcomeScreen').style.display = 'none';
    document.getElementById('chatScreen').style.display = 'flex';
    document.getElementById('saveBtn').style.display = 'flex';
    document.getElementById('copyBtn').style.display = 'flex';
    document.getElementById('topbarTitle').textContent = '✦ ' + trip.title;

    const win = document.getElementById('chatWindow');
    win.innerHTML = '';
    chatHistory.forEach(msg => addMessage(msg.role === 'user' ? 'user' : 'ai', msg.content));

    loadSavedTrips();

    if (window.innerWidth <= 768) {
      document.getElementById('sidebar').classList.remove('open');
    }
  } catch (err) {}
}

async function deleteTrip(e, id) {
  e.stopPropagation();
  try {
    await fetch(`/api/delete-trip/${id}`, { method: 'DELETE' });
    if (currentTripId === id) newChat();
    loadSavedTrips();
    showToast('Trip deleted');
  } catch (err) {}
}

// ── COPY ITINERARY ──
function copyItinerary() {
  const aiMessages = chatHistory.filter(m => m.role === 'model').map(m => m.content).join('\n\n---\n\n');
  if (!aiMessages) { showToast('No itinerary to copy'); return; }
  navigator.clipboard.writeText(aiMessages).then(() => showToast('📋 Copied to clipboard!')).catch(() => showToast('Could not copy'));
}

// ── EXPLORE MODAL ──
function openExplore() {
  document.getElementById('exploreModal').style.display = 'flex';
}

function closeExploreModal() {
  document.getElementById('exploreModal').style.display = 'none';
}

function closeExplore(e) {
  if (e.target === document.getElementById('exploreModal')) closeExploreModal();
}

async function loadSuggestions() {
  const pref = document.getElementById('prefInput').value.trim();
  if (!pref) { showToast('Enter your preferences first!'); return; }

  const grid = document.getElementById('suggestionsGrid');
  grid.innerHTML = '<div class="suggestions-placeholder">Finding perfect destinations... ✨</div>';

  try {
    const res = await fetch('/api/suggest-destinations', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ preferences: pref })
    });
    const suggestions = await res.json();

    if (!suggestions.length) {
      grid.innerHTML = '<div class="suggestions-placeholder">Could not load suggestions. Try again!</div>';
      return;
    }

    grid.innerHTML = suggestions.map(s => `
      <div class="dest-card" onclick="planFromSuggestion('${s.name}', '${s.duration}')">
        <span class="dest-emoji">${s.emoji || '🌍'}</span>
        <div class="dest-name">${s.name}</div>
        <div class="dest-country">${s.country}</div>
        <div class="dest-tagline">${s.tagline}</div>
        <div class="dest-tags">
          <span class="dest-tag">${s.duration}</span>
          <span class="dest-tag">${s.budget}</span>
        </div>
      </div>
    `).join('');
  } catch (err) {
    grid.innerHTML = '<div class="suggestions-placeholder">Error loading suggestions. Check your API key.</div>';
  }
}

function planFromSuggestion(dest, duration) {
  closeExploreModal();
  startChat(`Plan a ${duration} trip to ${dest} with all details including itinerary, budget, food, accommodation and travel tips`);
}

// ── TOAST ──
function showToast(msg) {
  const toast = document.getElementById('toast');
  toast.textContent = msg;
  toast.classList.add('show');
  setTimeout(() => toast.classList.remove('show'), 2500);
}