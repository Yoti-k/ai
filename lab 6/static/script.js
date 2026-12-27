const form = document.querySelector('#form');
const input = document.querySelector('#input');
const send = document.querySelector('#send');
const messages = document.querySelector('#messages');
const clear = document.querySelector('#clear');
let history = JSON.parse(localStorage.getItem('lab6-gigachat-history') || '[]');

function draw(role, content, error = false) {
  const item = document.createElement('div');
  item.className = `message ${role === 'user' ? 'user' : 'bot'}${error ? ' error' : ''}`;
  item.innerHTML = `<b>${role === 'user' ? 'Вы' : 'GigaChat'}</b>`;
  const text = document.createElement('p'); text.textContent = content; item.append(text);
  messages.append(item); messages.scrollTop = messages.scrollHeight; return item;
}
function save() { localStorage.setItem('lab6-gigachat-history', JSON.stringify(history)); }
function restore() { if (history.length) { messages.innerHTML = ''; history.forEach(item => draw(item.role, item.content)); } }
input.addEventListener('input', () => { input.style.height = 'auto'; input.style.height = `${Math.min(input.scrollHeight, 140)}px`; });
input.addEventListener('keydown', event => { if (event.key === 'Enter' && !event.shiftKey) { event.preventDefault(); form.requestSubmit(); } });
form.addEventListener('submit', async event => {
  event.preventDefault(); const message = input.value.trim(); if (!message || send.disabled) return;
  draw('user', message); history.push({ role: 'user', content: message }); save(); input.value = ''; input.style.height = 'auto'; send.disabled = true;
  const loading = draw('assistant', 'GigaChat печатает…');
  try {
    const response = await fetch('/api/chat', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ message, history: history.slice(0, -1) }) });
    const data = await response.json(); loading.remove();
    if (!response.ok) { draw('assistant', data.error || 'Ошибка запроса.', true); return; }
    draw('assistant', data.answer); history.push({ role: 'assistant', content: data.answer }); save();
  } catch { loading.remove(); draw('assistant', 'Не удалось связаться с сервером Flask.', true); }
  finally { send.disabled = false; input.focus(); }
});
clear.addEventListener('click', () => { history = []; save(); messages.innerHTML = ''; draw('assistant', 'История очищена. Напишите новый вопрос.'); });
restore();
