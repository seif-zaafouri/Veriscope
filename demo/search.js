// Loaded only by the static reader. All queries stay in this tab.
const demoIndex = fetch('index.json').then(response => response.json())

function searchPages(index, query) {
  const terms = new Set(query.toLowerCase().match(/[\p{L}\p{N}_]+\+*/gu))
  const scores = index.rows.map(() => 0)
  for (const term of [...terms].sort()) {
    if (!Object.hasOwn(index.weights, term)) continue
    for (const [id, weight] of index.weights[term]) scores[id] += weight
  }
  return index.rows.map((row, id) => ({...row, score: scores[id]}))
    .filter(row => row.score > 0)
    .sort((a, b) => b.score - a.score)
    .map(row => ({...row, score: row.score.toFixed(3)}))
}

function setupDemo() {
  for (const control of document.querySelectorAll(
    '[data-mode=compare], #import, #kinds, #generator, #depth, #ask, #review, #method'
  )) control.style.display = 'none'
  const link = document.createElement('a')
  link.href = 'https://github.com/seif-zaafouri/Veriscope#get-started'
  link.textContent = 'Run locally ↗'
  document.querySelector('nav').append(link)
  el('q').placeholder = 'Try “SQuAD” or “column labels”'
  el('q').value = 'QM9 errors'
  select('search')
  el('form').requestSubmit(el('go'))
}
