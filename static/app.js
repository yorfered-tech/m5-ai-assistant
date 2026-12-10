const form = document.getElementById('form');
const imageInput = document.getElementById('image');
const preview = document.getElementById('filePreview');
const question = document.getElementById('question');
const chat = document.getElementById('chat');
const welcome = document.getElementById('welcome');
const send = document.getElementById('send');
const deviceStatus = document.getElementById('deviceStatus');

imageInput.addEventListener('change', () => {
  const file = imageInput.files[0];
  preview.hidden = !file;
  preview.textContent = file ? `📎 ${file.name}` : '';
});

function addMessage(kind, text) {
  welcome.style.display = 'none';
  const el = document.createElement('div');
  el.className = `message ${kind}`;
  const tag = document.createElement('div');
  tag.className = 'tag';
  tag.textContent = kind === 'user' ? 'ВЫ' : 'GEMINI';
  const body = document.createElement('div');
  body.textContent = text;
  el.append(tag, body);
  chat.append(el);
  el.scrollIntoView({ behavior: 'smooth', block: 'end' });
}

form.addEventListener('submit', async (event) => {
  event.preventDefault();
  const file = imageInput.files[0];
  const text = question.value.trim();
  if (!file && !text) {
    addMessage('ai', 'Напиши вопрос или прикрепи фотографию задания.');
    return;
  }

  addMessage('user', file ? `${text || 'Разбери это учебное задание.'}\n📎 ${file.name}` : text);
  send.disabled = true;
  send.textContent = '…';
  const loading = document.createElement('div');
  loading.className = 'message ai';
  loading.textContent = file ? 'Gemini анализирует фотографию…' : 'Gemini готовит объяснение…';
  chat.append(loading);

  try {
    let response;
    if (file) {
      const data = new FormData();
      data.append('image', file);
      data.append('question', text);
      response = await fetch('/api/solve', { method: 'POST', body: data });
    } else {
      response = await fetch('/api/ask', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question: text })
      });
    }
    const result = await response.json();
    loading.remove();
    if (!response.ok) throw new Error(result.error || 'Неизвестная ошибка');
    addMessage('ai', result.answer);
    question.value = '';
    imageInput.value = '';
    preview.hidden = true;
    preview.textContent = '';
  } catch (error) {
    loading.remove();
    addMessage('ai', `Не получилось выполнить запрос: ${error.message}`);
  } finally {
    send.disabled = false;
    send.textContent = '↑';
  }
});

async function refreshStatus() {
  try {
    const response = await fetch('/api/status');
    const status = await response.json();
    if (!status.gemini) deviceStatus.textContent = 'Gemini: нет API-ключа';
    else deviceStatus.textContent = status.device_connected ? 'M5Stick: подключён' : 'M5Stick: не подключён';
  } catch {
    deviceStatus.textContent = 'Сервер недоступен';
  }
}
refreshStatus();
setInterval(refreshStatus, 5000);
