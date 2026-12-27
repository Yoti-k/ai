const form = document.querySelector('#chat-form');
const input = document.querySelector('#message-input');
const messagesEl = document.querySelector('#messages');
const sendButton = document.querySelector('#send-button');
const clearButton = document.querySelector('#clear-button');
const newChatButton = document.querySelector('#new-chat-button');
const chatHistoryList = document.querySelector('#chat-history-list');
const modelInput = document.querySelector('#model-input');
const temperatureInput = document.querySelector('#temperature-input');
const temperatureValue = document.querySelector('#temperature-value');
const tokensInput = document.querySelector('#tokens-input');
const statusDot = document.querySelector('#status-dot');
const statusText = document.querySelector('#status-text');
const chatsKey = 'ollama-saved-chats';
const ollamaBaseUrl = `http://${window.location.hostname || '127.0.0.1'}:11434`;
let chats = JSON.parse(localStorage.getItem(chatsKey) || '[]');
let activeChatId = localStorage.getItem('ollama-active-chat') || crypto.randomUUID();
let history = chats.find(chat => chat.id === activeChatId)?.messages || [];

const oldHistory = JSON.parse(localStorage.getItem('ollama-chat-history') || '[]');
if (!chats.length && oldHistory.length) {
  history = oldHistory;
  saveChats();
  localStorage.removeItem('ollama-chat-history');
}

const now = () => new Date().toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' });
function saveChats() {
  const existing = chats.find(chat => chat.id === activeChatId);
  const title = history.find(item => item.role === 'user')?.content?.slice(0, 34) || 'Новый чат';
  const chat = { id: activeChatId, title, updatedAt: Date.now(), messages: history };
  chats = existing ? chats.map(item => item.id === activeChatId ? chat : item) : [chat, ...chats];
  localStorage.setItem(chatsKey, JSON.stringify(chats));
  localStorage.setItem('ollama-active-chat', activeChatId);
  renderChatList();
}

function renderChatList() {
  chatHistoryList.innerHTML = '';
  [...chats].sort((a, b) => b.updatedAt - a.updatedAt).forEach(chat => {
    const button = document.createElement('button');
    button.className = `chat-history-item${chat.id === activeChatId ? ' active' : ''}`;
    button.textContent = chat.title;
    button.title = chat.title;
    button.addEventListener('click', () => openChat(chat.id));
    chatHistoryList.append(button);
  });
}

function saveHistory() { saveChats(); }

function addMessage(role, content, options = {}) {
  const article = document.createElement('article');
  article.className = `message ${role === 'user' ? 'user-message' : 'assistant-message'}`;
  const avatar = document.createElement('div'); avatar.className = 'avatar'; avatar.textContent = role === 'user' ? 'Вы' : 'AI';
  const bubble = document.createElement('div'); bubble.className = `bubble${options.error ? ' error' : ''}${options.typing ? ' typing' : ''}`;
  const text = document.createElement('p'); text.textContent = content; bubble.append(text);
  if (!options.typing) { const time = document.createElement('span'); time.className = 'time'; time.textContent = now(); bubble.append(time); }
  article.append(avatar, bubble); messagesEl.append(article); messagesEl.scrollTop = messagesEl.scrollHeight; return article;
}

function restoreHistory() { history.forEach(item => addMessage(item.role, item.content)); }
function setStatus(online) { statusDot.className = online ? 'online' : 'offline'; statusText.textContent = online ? 'Online · Ollama готова' : 'Offline · запустите Ollama'; }

async function checkHealth() {
  try {
    const r = await fetch(`${ollamaBaseUrl}/api/tags`);
    setStatus(r.ok);
  } catch {
    setStatus(false);
  }
}

temperatureInput.addEventListener('input', () => { temperatureValue.textContent = temperatureInput.value; });
input.addEventListener('input', () => { input.style.height = 'auto'; input.style.height = `${Math.min(input.scrollHeight, 130)}px`; });
input.addEventListener('keydown', e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); form.requestSubmit(); } });

form.addEventListener('submit', async e => {
  e.preventDefault(); const message = input.value.trim(); if (!message || sendButton.disabled) return;
  addMessage('user', message); history.push({ role: 'user', content: message }); saveHistory(); input.value = ''; input.style.height = 'auto'; sendButton.disabled = true;
  const typing = addMessage('assistant', 'ИИ думает…', { typing: true });
  try {
      const response = await fetch(`${ollamaBaseUrl}/api/chat`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ model: modelInput.value.trim() || 'llama3.2', messages: [...history.slice(0, -1), { role: 'user', content: message }], stream: false, options: { temperature: Number(temperatureInput.value), num_predict: Number(tokensInput.value) } }) });
     const data = await response.json(); typing.remove();
     if (!response.ok) { addMessage('assistant', data.error || data.message || 'Произошла неизвестная ошибка.', { error: true }); return; }
     const answer = data.message?.content?.trim();
     if (!answer) { addMessage('assistant', 'Модель не вернула текст ответа.', { error: true }); return; }
     addMessage('assistant', answer); history.push({ role: 'assistant', content: answer }); saveHistory();
   } catch { typing.remove(); addMessage('assistant', 'Не удалось подключиться к Ollama. Запустите `ollama serve` и разрешите браузеру доступ к localhost.', { error: true }); }
  finally { sendButton.disabled = false; input.focus(); }
});

function openChat(chatId) {
  const chat = chats.find(item => item.id === chatId);
  if (!chat) return;
  activeChatId = chat.id;
  history = chat.messages || [];
  messagesEl.innerHTML = '';
  if (history.length) restoreHistory();
  else addMessage('assistant', 'Привет! Я локальный ИИ-помощник. Задай мне любой вопрос.');
  renderChatList();
}

function startNewChat() {
  activeChatId = crypto.randomUUID();
  history = [];
  messagesEl.innerHTML = '';
  addMessage('assistant', 'Привет! Я локальный ИИ-помощник. Задай мне любой вопрос.');
  saveChats();
}

clearButton.addEventListener('click', () => {
  chats = chats.filter(chat => chat.id !== activeChatId);
  localStorage.setItem(chatsKey, JSON.stringify(chats));
  startNewChat();
});
newChatButton.addEventListener('click', startNewChat);
if (history.length) { document.querySelector('.welcome-message')?.remove(); restoreHistory(); }
renderChatList();
checkHealth(); setInterval(checkHealth, 15000);
