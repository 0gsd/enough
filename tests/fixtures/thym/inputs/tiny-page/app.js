// Tiny list's page script: draws the list and answers the page's controls.
import { load, save } from './store.js';

export const LIMIT = 50;
let items = load();

/** The line under the list: how many things are left to do. */
export function countLine(list) {
  const left = list.filter((item) => !item.done).length;
  if (left === 0) return 'Nothing to do.';
  return left === 1 ? '1 thing to do.' : `${left} things to do.`;
}

/** Add a thing to the list; an empty title, or a full list, adds nothing. */
export function addItem(list, title) {
  const text = title.trim();
  if (text === '' || list.length >= LIMIT) return list;
  return [...list, { title: text, done: false }];
}

function render() {
  const ul = document.getElementById('items');
  ul.textContent = '';
  items.forEach((item, index) => {
    const li = document.createElement('li');
    li.textContent = item.title;
    li.className = item.done ? 'done' : '';
    li.addEventListener('click', () => toggle(index));
    ul.appendChild(li);
  });
  document.getElementById('count').textContent = countLine(items);
}

function toggle(index) {
  items[index].done = !items[index].done;
  save(items);
  render();
}

function onSubmit(event) {
  event.preventDefault();
  const input = document.getElementById('title');
  items = addItem(items, input.value);
  input.value = '';
  save(items);
  render();
}

document.getElementById('new').addEventListener('submit', onSubmit);
document.getElementById('clear').addEventListener('click', () => {
  items = items.filter((item) => !item.done);
  save(items);
  render();
});

const only = new URLSearchParams(location.search).get('only');
if (only === 'open') document.body.classList.add('only-open');
render();
