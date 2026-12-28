const chat = document.querySelector('#chat');
const field = document.querySelector('textarea');
const statusLine = document.querySelector('#status');
chat.scrollTop = chat.scrollHeight;

function appendMessage(role, text) {
  const block = document.createElement('article');
  block.className = role;
  const author = document.createElement('b');
  author.textContent = role === 'user' ? 'Вы' : 'Помощник';
  block.append(author, document.createTextNode(text));
  chat.append(block);
  chat.scrollTop = chat.scrollHeight;
}

async function send(path, payload) {
  const controls = document.querySelectorAll('button,textarea');
  controls.forEach(control => control.disabled = true);
  statusLine.textContent = path === '/chat' ? 'Готовлю ответ…' : 'Удаляю историю…';
  try {
    const response = await fetch(path, {
      method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(payload)
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error);
    if (path === '/clear') {
      chat.replaceChildren();
    } else {
      appendMessage('user', payload.question);
      appendMessage('assistant', data.answer);
      field.value = '';
    }
    statusLine.textContent = 'История сохранена в SQLite.';
  } catch (error) {
    statusLine.textContent = error.message || 'Ошибка соединения';
  } finally {
    controls.forEach(control => control.disabled = false);
    field.focus();
  }
}

document.querySelector('form').onsubmit = event => {
  event.preventDefault();
  const question = field.value.trim();
  if (question) send('/chat', {question});
};
document.querySelector('#clear').onclick = () => {
  if (confirm('Удалить историю этого диалога?')) send('/clear', {});
};
