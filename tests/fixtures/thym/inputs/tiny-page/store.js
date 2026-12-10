// Where Tiny list keeps its things: this browser's localStorage, as JSON.
export const KEY = 'tiny-list';

/** The saved list, or an empty one when nothing is saved or what is saved cannot be read. */
export function load() {
  try {
    const found = JSON.parse(localStorage.getItem(KEY) || '[]');
    return Array.isArray(found) ? found : [];
  } catch (error) {
    return [];
  }
}

/** Save the list. */
export function save(list) {
  localStorage.setItem(KEY, JSON.stringify(list));
}
