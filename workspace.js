const el = id => document.getElementById(id)
const out = el('out')
let tab = 'search', sequence = 0, library = null
function add(parent, tag, text) {
  const node = document.createElement(tag)
  if (text != null) node.textContent = text
  parent.append(node)
  return node
}
function source(parent, file, page, label) {
  const link = add(parent, 'a', label + ' · p. ' + page + ' ↗')
  link.href = '/paper?file=' + encodeURIComponent(file) + '#page=' + page
  link.target = '_blank'
  link.rel = 'noopener'
}
function detail(parent, title, text) {
  const d = add(parent, 'details')
  add(d, 'summary', title)
  add(d, 'pre', text)
}
function select(mode) {
  tab = mode
  sequence++
  out.replaceChildren()
  const compare = mode === 'compare'
  document.querySelectorAll('nav button').forEach(b => b.setAttribute('aria-pressed', b.dataset.mode === mode))
  document.querySelectorAll('.pair').forEach(label => {
    label.hidden = !compare
    label.firstElementChild.required = compare
  })
  el('q').disabled = el('question').hidden = compare
  el('method').hidden = el('ask').hidden = mode !== 'search'
  el('paper').hidden = mode !== 'tables'
  el('title').textContent = {search:'Chercher dans les articles',tables:'Retrouver un tableau',compare:'Comparer deux erreurs de prédiction'}[mode]
  el('hint').textContent = {search:'Les résultats renvoient aux pages des PDF locaux.',tables:'Recherche dans les légendes et les lignes numériques. Vérifie les colonnes dans le PDF.',compare:'QM9 · MAE en meV · Tableaux publiés dans EGNN et DimeNet++ uniquement.'}[mode]
  el('go').textContent = compare ? 'Comparer' : 'Rechercher'
  el('ask').disabled = false
  const missing = !library?.files.length
  const unavailable = compare && !library?.comparison
  el('go').disabled = el('ask').disabled = missing || unavailable
  el('note').textContent = unavailable ? 'Installe les deux articles QM9 avec python -m experiments.tables.demo puis redémarre le serveur.' :
    missing ? 'Ajoute des PDF dans papers/ puis redémarre le serveur.' : ''
}
function verdict(data) {
  const r = data.result
  const lower = r.lower === 'tie' ? 'Égalité' : r.lower ? 'MAE plus faible publiée pour ' + el(r.lower === 'A' ? 'left' : 'right').value : ''
  add(out, 'h2', {abstain:'Preuves insuffisantes', incompatible:'Partitions différentes', reported:lower}[r.status])
  if (r.status !== 'reported' && lower) add(out, 'p', lower)
  if (r.verdict === 'incompatible') add(out, 'p', 'La légende signale des partitions différentes. Les scores ne permettent pas de conclure à une supériorité à partitions identiques.')
  else if (r.verdict === 'unknown') add(out, 'p', 'Les sources ne confirment pas que les partitions sont identiques.')
  if (r.reason === 'no shared table') add(out,'p','Aucun tableau consulté ne contient les deux valeurs. Vérifie les noms et le budget.')
  add(out, 'small', data.visited.length + ' tableau(x) consulté(s)' + (data.saved ? ' · Mesures enregistrées' : ''))
  for (const obs of data.observations) {
    const a = add(out, 'article')
    const [paper,page] = obs.key.split('/')
    source(a,paper+'.pdf',page,paper)
    if (!obs.rows.length) {add(a,'p','Aucune mesure correspondante.'); continue}
    const table = add(a,'table')
    const header = add(table,'tr')
    for (const title of ['Modèle','Cible','MAE']) add(header,'th',title)
    for (const m of obs.rows) {
      const row = add(table,'tr')
      for (const v of [m.architecture,m.target,m.value+' '+m.unit]) add(row,'td',v)
    }
    const s = obs.rows[0].source
    add(a,'p',s.caption)
    detail(a,'Lignes extraites', [s.header,...new Set(obs.rows.map(m=>m.source.row))].join('\n'))
  }
  if (data.errors.length) el('note').textContent = data.errors.join(' · ')
}
document.querySelectorAll('nav button').forEach(b => b.onclick=()=>select(b.dataset.mode))
el('form').onsubmit = async event => {
  event.preventDefault()
  const id = ++sequence, ask = event.submitter === el('ask')
  const params = new URLSearchParams({q:el('q').value})
  let url, options = {}
  if (tab === 'compare') {
    url = '/compare'
    options = {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({
      left:el('left').value,right:el('right').value,target:el('target').value,
      goal:el('goal').value,tables:Number(el('budget').value)})}
  } else {
    if (tab === 'tables') params.set('file',el('file').value)
    else params.set('mode',el('mode').value)
    url = (ask ? '/answer' : '/'+tab)+'?'+params
    if (ask) options.method = 'POST'
  }
  out.replaceChildren()
  el('note').textContent = 'Analyse en cours…'
  try {
    const res = await fetch(url, options), data = await res.json()
    if (id !== sequence) return
    if (!res.ok) throw Error(typeof data.detail === 'string' ? data.detail : 'Vérifie les champs.')
    el('note').textContent = ''
    if (tab === 'compare') return verdict(data)
    if (ask) {add(out,'small','Synthèse automatique à vérifier'); add(out,'p',data.answer)}
    const hits = tab === 'tables' ? data.tables : ask ? data.hits : data
    if (!hits.length) el('note').textContent = 'Aucun résultat.'
    hits.forEach((hit,i)=>{
      const a = add(out,'article')
      source(a,hit.file || data.file,hit.page,'['+(i+1)+'] '+(hit.file || data.file))
      add(a,'p',hit.caption || hit.text)
      if (hit.score) add(a,"small","Score · "+hit.score)
      if (hit.body) detail(a,'Données du tableau '+hit.number,hit.body)
    })
  } catch (e) {if (sequence === id) el('note').textContent=e.message}
}
el('form').oninput=()=>{sequence++;out.replaceChildren();el('note').textContent=''}
Promise.all(['/library','/status'].map(url=>fetch(url).then(r=>r.json()))).then(([lib,s])=>{
  library=lib
  lib.files.forEach(file=>add(el('file'),'option',file))
  el('status').textContent=lib.files.length+' PDF · '+s.chunks+' passages · '+lib.provider
  select(tab)
  if (s.warnings.length) el('note').textContent += '\n'+s.warnings.join('\n')
}).catch(()=>{el('note').textContent='Serveur indisponible.'})
