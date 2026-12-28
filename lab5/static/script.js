const select = selector => document.querySelector(selector);
const chat = select('#chat');
const field = select('textarea');
const statusLine = select('#status');
const provider = select('#provider');
const temperature = select('#temp');
const key = () => 'assistant-' + provider.value;
let historyItems = [];

function show(role, content) {
  const block = document.createElement('article');
  block.className = role;
  const author = document.createElement('b');
  author.textContent = role === 'user' ? 'Вы' : provider.selectedOptions[0].text;
  block.append(author, document.createTextNode(content));
  chat.append(block);
  chat.scrollTop = chat.scrollHeight;
}

function restore() {
  chat.replaceChildren();
  historyItems = JSON.parse(localStorage.getItem(key()) || '[]');
  historyItems.forEach(item => show(item.role, item.content));
  statusLine.textContent = historyItems.length ? '' : 'Задайте вопрос, чтобы начать диалог.';
}

provider.onchange = restore;
temperature.oninput = () => select('output').value = temperature.value;
select('#clear').onclick = () => {
  localStorage.removeItem(key());
  restore();
};
select('form').onsubmit = async event => {
  event.preventDefault();
  const question = field.value.trim();
  if (!question || !select('#limit').reportValidity()) return;
  const controls = document.querySelectorAll('button,textarea,select,input');
  controls.forEach(control => control.disabled = true);
  show('user', question);
  statusLine.textContent = 'Модель готовит ответ…';
  try {
    // Передаём четыре последние пары, полная история хранится в браузере.
    const response = await fetch('/ask', {
      method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({question, history: historyItems.slice(-8),
        temperature: Number(temperature.value), limit: Number(select('#limit').value),
        provider: provider.value})
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error);
    show('assistant', data.answer);
    historyItems.push({role: 'user', content: question}, {role: 'assistant', content: data.answer});
    field.value = '';
    statusLine.textContent = '';
    try {
      localStorage.setItem(key(), JSON.stringify(historyItems));
    } catch {
      statusLine.textContent = 'История доступна только до перезагрузки страницы.';
    }
  } catch (error) {
    chat.lastElementChild.remove();
    statusLine.textContent = error.message || 'Ошибка соединения';
  } finally {
    controls.forEach(control => control.disabled = false);
    field.focus();
  }
};
restore();
