const demo = typeof demoIndex !== 'undefined'
const el = id => document.getElementById(id)
const out = el('out')
let activeChat = null, turns = []
let tab = 'search', sequence = 0, library = null
function add(parent, tag, text) {
  const node = document.createElement(tag)
  if (text != null) node.textContent = text
  parent.append(node)
  return node
}
function source(parent, file, page, label, highlight) {
  const button = add(parent,'button',label+' · p. '+page+' ↗')
  button.onclick = () => read(file,page,true,highlight)
}
function detail(parent, title, text) {
  const d = add(parent, 'details')
  add(d, 'summary', title)
  add(d, 'pre', text)
}
function select(mode) {
  cancelChat()
  tab = mode
  correctionOption()
  el("selection").hidden = mode !== "tables" || !el("selection").childElementCount
  el('depth').hidden = el('dialog').hidden = el('generator').hidden = mode !== 'search'
  el('threadbar').hidden = mode !== 'search' || !el('dialog').childElementCount
  annotate('',null)
  sequence++
  out.replaceChildren()
  const compare = mode === 'compare'
  document.querySelector('.molecule').toggleAttribute('hidden', !compare)
  document.querySelectorAll('nav button').forEach(b => b.setAttribute('aria-pressed', b.dataset.mode === (mode === 'tables' ? 'search' : mode)))
  document.querySelectorAll('.pair').forEach(label => {
    label.hidden = !compare
    label.firstElementChild.required = compare
  })
  el('catalog').hidden = mode !== 'library'
  el('form').hidden = mode === 'library'
  el('kinds').hidden = compare || mode === 'library'
  document.querySelectorAll('[data-kind]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.kind===mode))
  el('q').disabled = el('question').hidden = compare
  el('method').hidden = el('review').hidden = el('ask').hidden = mode !== 'search'
  el('locate').hidden = el('paper').hidden = mode !== 'tables'
  el('tablepage').disabled = mode !== 'tables'
  locatePage()
  el('title').textContent = {library:'My papers',search:'Search',tables:'Search',compare:'QM9 comparison'}[mode]
  if (mode === 'library') {
    el('hint').textContent = library?.files.length ? '' : 'Import a PDF to start reading.'
    el('note').textContent = ''
    return
  }
  el('hint').textContent = {search:'Open a result to read the original page.',tables:'Search captions and numeric rows. Check column alignment in the PDF.',compare:'Compare the reported errors in EGNN and DimeNet++ on QM9.'}[mode]
  el('go').textContent = compare ? 'Compare' : mode==='search' && el('multi').checked ? 'Explore' : 'Search'
  if (mode === 'search') el('multi').onchange()
  el('ask').disabled = false
  const missing = !library?.files.length
  const unavailable = compare && !library?.comparison
  el('go').disabled = el('review').disabled = el('ask').disabled = missing || unavailable
  el('note').textContent = unavailable ? 'Run python -m experiments.tables.demo from the repository, then restart the server to load both papers.' :
    missing ? 'Import a PDF in the library.' : ''
}
function verdict(data) {
  const r = data.result
  const lower = r.lower === 'tie' ? 'Tie' : r.lower ? 'Lower reported MAE for ' + el(r.lower === 'A' ? 'left' : 'right').value : ''
  add(out, 'h2', {abstain:'Insufficient evidence', incompatible:'Different data splits', reported:lower}[r.status])
  if (r.status !== 'reported' && lower) add(out, 'p', lower)
  if (r.verdict === 'incompatible') add(out, 'p', 'The caption says the data splits differ. These errors cannot establish which model would perform better on the same test set.')
  else if (r.verdict === 'unknown') add(out, 'p', 'The sources do not confirm matching data splits.')
  if (r.reason === 'no shared table') add(out,'p','No table contained both values. Check the names and table limit.')
  add(out, 'small', data.visited.length + (data.visited.length === 1 ? ' table checked' : ' tables checked') + (data.saved ? ' · Measurements saved' : ''))
  // These overlays are specific to the two digest-checked PDFs.
  const defaultPair = ['left','right'].map(id=>el(id).value.trim().toLowerCase()).sort().join('/') === 'dimenet++/egnn'
  const highlight = defaultPair && r.table ? el('target').value : null
  const shared = data.observations.find(obs=>obs.key===r.table)
  if (shared) {
    const max = Math.max(...shared.rows.map(m=>Number(m.value)), 1)
    const chart = add(out,'div')
    chart.className = 'chart'
    chart.style.marginTop = '24px'
    shared.rows.forEach((m,i)=>{
      const line = add(chart,'div')
      line.className = 'bar'
      add(line,'label',m.architecture).title = m.architecture
      const bar = add(line,'i')
      if (i) bar.id = 'eg'
      bar.style.width = Number(m.value)/max*100 + '%'
      add(line,'strong',m.value+' '+m.unit)
    })
    const [file,page] = shared.key.split('/')
    read(file+'.pdf',Number(page),false,highlight)
  }
  for (const obs of data.observations) {
    const a = add(out, 'article')
    const [paper,page] = obs.key.split('/')
    source(a,paper+'.pdf',Number(page),paper,highlight)
    if (!obs.rows.length) {add(a,'p','No matching measurement.'); continue}
    const table = add(a,'table')
    const header = add(table,'tr')
    for (const title of ['Model','Target','MAE']) add(header,'th',title)
    for (const m of obs.rows) {
      const row = add(table,'tr')
      for (const v of [m.architecture,m.target,m.value+' '+m.unit]) add(row,'td',v)
    }
    const s = obs.rows[0].source
    add(a,'p',s.caption)
    detail(a,'Extracted rows', [s.header,...new Set(obs.rows.map(m=>m.source.row))].join('\n'))
  }
  if (data.errors.length) el('note').textContent = data.errors.join(' · ')
}
document.querySelectorAll('nav button').forEach(b => b.onclick=()=>select(b.dataset.mode))
el('form').onsubmit = async event => {
  event.preventDefault()
  cancelChat()
  const id = ++sequence
  el('review').disabled = false
  if (event.submitter === el('review')) return reviewQuestion(id)
  const synthesize = event.submitter === el('ask')
  if (tab === 'search' && (el('multi').checked || synthesize)) return ask(id,synthesize)
  const params = new URLSearchParams({q:el('q').value})
  let url, options = {}
  if (tab === 'compare') {
    url = '/compare'
    options = {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({
      left:el('left').value,right:el('right').value,target:el('target').value,
      goal:el('goal').value,tables:Number(el('budget').value)})}
  } else {
    if (tab === 'tables') {
      params.set('file',el('file').value)
      if (el('tablepage').value) {
        params.delete('q')
        params.set('page',el('tablepage').value)
      }
    }
    else params.set('mode',el('mode').value)
    url = '/'+tab+'?'+params
  }
  out.replaceChildren()
  el('note').textContent = tab === 'search' && !['fusion','words','chars','bm25'].includes(el('mode').value)
    ? 'Searching… Embedding papers for the first time can take a few minutes.'
    : 'Working…'
  try {
    let data
    if (demo) {
      data = searchPages(await demoIndex, params.get('q'))
    } else {
      const res = await fetch(url, options)
      data = await res.json()
      if (!res.ok) throw Error(typeof data.detail === 'string' ? data.detail : 'Check the form fields.')
    }
    if (id !== sequence) return
    el('note').textContent = ''
    if (tab === 'compare') return verdict(data)
    const hits = tab === 'tables' ? data.tables : data
    if (!hits.length) el('note').textContent = 'No results.'
    if (hits.length) read(hits[0].file || data.file,hits[0].page,false)
    hits.forEach((hit,i)=>{
      const a = add(out,'article')
      source(a,hit.file || data.file,hit.page,'['+(i+1)+'] '+(hit.file || data.file))
      if (hit.caption) add(a,'p',hit.caption)
      else passage(a,hit,params.get('q'))
      if (hit.score) add(a,"small","Score · "+hit.score)
      if (hit.body) {
        showCells(a,hit.measurements || [])
        detail(a,'Table '+hit.number,hit.body)
      }
    })
  } catch (e) {if (sequence === id) el('note').textContent=e.message}
}
el('form').oninput=()=>{cancelChat();sequence++;annotate('',null);out.replaceChildren();el('note').textContent=''}
let current, pageRequest = 0, zoom = 100
const viewer = document.querySelector('.viewer')
const sheet = document.querySelector('.sheet')
const image = sheet.querySelector('img')
const notes = document.querySelector('textarea')

function resize(value) {
  zoom = Math.min(275, Math.max(75, value))
  sheet.style.width = zoom + '%'
  el('fit').textContent = zoom + '%'
  el('focus').setAttribute('aria-pressed', zoom > 100)
}
el('minus').onclick = () => resize(zoom - 25)
el('plus').onclick = () => resize(zoom + 25)
el('fit').onclick = () => resize(100)
el('focus').onclick = () => {
  resize(zoom > 100 ? 100 : 150)
  viewer.scrollLeft = (viewer.scrollWidth - viewer.clientWidth) / 2
}
el('prev').onclick = () => read(current.file, current.page - 1)
el('next').onclick = () => read(current.file, current.page + 1)

function annotate(file,target) {
  sheet.querySelectorAll('.mark').forEach(node=>node.remove())
  if (!target) return
  const mark = (x,y,w,h,cell=false) => {
    const node = add(sheet,'div')
    node.className = cell ? 'mark cell' : 'mark'
    Object.assign(node.style,{left:x/612*100+'%',top:y/792*100+'%',width:w/612*100+'%',height:h/792*100+'%'})
  }
  if (file === '2102.09844.pdf') {
    for (const y of [158,199]) {
      mark(56,y,490,12)
      mark(target==='U'?453:485,y,21,12,true)
    }
    mark(413,224,134,10)
    mark(55,237,190,10)
  } else if (file === '2011.14115.pdf') {
    const y = target==='U'?308:297
    mark(128,y,336,11)
    mark(435,y,25,11,true)
  }
}

async function read(file, page = 1, reveal = true, highlight = null) {
  const id = ++pageRequest
  current = {file, page}
  el('filename').textContent = file
  el('filename').title = file
  el('page').textContent = 'p. ' + page
  el('prev').disabled = el('next').disabled = true
  el('pdf').href = demo ? file + '#page=' + page : '/paper?' + new URLSearchParams({file}) + '#page=' + page
  el('cite').disabled = false
  viewer.hidden = true
  el('empty').hidden = false
  el('empty').textContent = 'Loading…'
  if (reveal && innerWidth <= 800) document.querySelector('.reader').scrollIntoView()
  showFiles()
  try {
    const res = await fetch(demo ? file + '-' + page + '.png' : '/page?' + new URLSearchParams({file,page}))
    if (!res.ok) throw Error('Page unavailable. Open the original PDF.')
    const blob = await res.blob()
    if (id !== pageRequest) return
    if (image.src) URL.revokeObjectURL(image.src)
    image.src = URL.createObjectURL(blob)
    await image.decode()
    if (id !== pageRequest) return
    const total = demo ? library.counts[file] : Number(res.headers.get('X-Pages'))
    el('page').textContent = page + ' / ' + total
    el('prev').disabled = page <= 1
    el('next').disabled = page >= total
    el('empty').hidden = true
    viewer.hidden = false
    try {localStorage.setItem('papertrace:position', JSON.stringify({file,page}))} catch {}
    resize(100)
    annotate(file,highlight)
    viewer.scrollTo(0,highlight && file==='2011.14115.pdf' ? sheet.clientWidth*.26 : 0)
  } catch (e) {
    if (id === pageRequest) el('empty').textContent = e.message
  }
}

const key = 'papertrace:workspace:notes'
try {notes.value = localStorage.getItem(key) || ''} catch {}
notes.oninput = () => {
  try {
    localStorage.setItem(key,notes.value)
    el('saved').textContent = 'Saved in this browser'
  } catch {el('saved').textContent = 'Session only. Export your notes before closing.'}
}
el('cite').onclick = () => {
  notes.value += (notes.value ? '\n' : '') + current.file + ', p. ' + current.page
  notes.oninput()
  notes.focus()
}
el('export').onclick = () => {
  const text = ['# ' + el('title').textContent, out.innerText, tab==='tables' ? el('selection').innerText : '', tab==='search' ? el('dialog').innerText : '', '## Notes', notes.value].join('\n\n')
  const link = document.createElement('a')
  link.href = URL.createObjectURL(new Blob([text], {type:'text/markdown'}))
  link.download = 'Veriscope.md'
  link.click()
  setTimeout(() => URL.revokeObjectURL(link.href), 3000)
}

function passage(parent,hit,query) {
  const text = add(parent,'p')
  text.className = 'excerpt'
  const terms = new Set(query.toLowerCase().match(/[\p{L}\d]{3,}/gu) || [])
  for (const word of hit.text.split(/([\p{L}\d]+)/u)) {
    if (terms.has(word.toLowerCase())) add(text,'mark',word)
    else text.append(word)
  }
  const actions = add(parent,'div')
  actions.className = 'passage-actions'
  const expand = add(actions,'button','Read more')
  expand.setAttribute('aria-expanded','false')
  expand.onclick = () => {
    const open = text.classList.toggle('open')
    expand.textContent = open ? 'Collapse' : 'Read more'
    expand.setAttribute('aria-expanded',String(open))
  }
  expand.hidden = text.scrollHeight <= text.clientHeight
  const save = add(actions,'button','Add to notes')
  const entry = '> '+hit.text+'\n\n'+hit.file+', p. '+hit.page
  save.onclick = () => {
    if (!notes.value.includes(entry)) {
      notes.value += (notes.value ? '\n\n' : '') + entry
      notes.oninput()
    }
    save.textContent = 'Added to notes ✓'
  }
}

function showFiles() {
  const list = el('list')
  list.replaceChildren()
  const files = library.files.filter(f => f.toLowerCase().includes(el('filter').value.toLowerCase()))
  for (const file of files) {
    const row = add(list,'article')
    row.classList.toggle('active', current?.file === file)
    add(row,'button',file).onclick = () => read(file)
    if (demo) continue
    add(row,'button','Tables →').onclick = () => {
      el('tablepage').value = ''
      el('file').value = file
      select('tables')
      el('q').focus()
    }
  }
  if (!files.length && library.files.length) add(list,'article','No matching title.')
}
el('filter').oninput = showFiles
async function reloadLibrary() {
  if (demo) {
    const {counts, rows} = await demoIndex
    library = {files: Object.keys(counts).sort(), counts}
    el('status').textContent = library.files.length + ' sample PDFs · ' + rows.length + ' pages'
    showFiles()
    return
  }
  const [lib,status] = await Promise.all(['/library','/status'].map(url=>fetch(url).then(r=>r.json())))
  library = lib
  const methods = el('mode')
  methods.replaceChildren()
  const option = (key, title) => {add(methods,'option',title).value = key}
  option('fusion','TF-IDF · fusion')
  option('bm25','BM25')
  for (const [model, name, prefix] of [['sentence-transformers','MiniLM',''],['specter','SPECTER','specter_']]) {
    if (!status.models.includes(model)) continue
    option(prefix ? 'specter' : 'dense', name)
    option(prefix+'hybrid', 'BM25 + '+name+' · RRF')
    if (status.models.includes('cross-encoder')) option(prefix+'rerank', name+' · RRF + reranking')
  }
  option('words','TF-IDF · words')
  option('chars','TF-IDF · characters')
  el('file').replaceChildren()
  lib.files.forEach(f=>add(el('file'),'option',f))
  el('status').textContent = lib.files.length ? lib.files.length+' PDF · '+status.chunks+' passages' : 'Text PDFs up to 24 MiB each'
  el('filter').hidden = !lib.files.length
  showFiles()
  select('library')
  el('note').textContent = status.warnings.join('\n')
}
el('import').onclick = () => el('picker').click()
el('picker').onchange = async event => {
  const errors = []
  let first
  el('import').disabled = true
  try {
    for (const file of event.target.files) {
      el('note').textContent = 'Indexing ' + file.name + '…'
      const name = file.name.replace(/\.pdf$/i,'.pdf')
      const res = await fetch('/library?'+new URLSearchParams({file:name}), {
        method:'POST',headers:{'Content-Type':'application/pdf'},body:file
      })
      if (res.ok) first ||= name
      else {
        const {detail} = await res.json()
        errors.push(file.name+' — '+(typeof detail === 'string' ? detail : 'Check the filename.'))
      }
    }
    el('filter').value = ''
    await reloadLibrary()
    if (first) read(first,1,false)
    el('note').textContent += errors.join('\n')
  } catch {el('note').textContent = 'Import interrupted. Refresh the library.'}
  finally {el('import').disabled = false; event.target.value = ''}
}
for (const id of ['cite','prev','next']) el(id).disabled = true
document.querySelectorAll('[data-kind]').forEach(b=>b.onclick=()=>select(b.dataset.kind))
select('library')
reloadLibrary().then(()=>{
  if (demo) return setupDemo()
  let last
  try {last = JSON.parse(localStorage.getItem('papertrace:position'))} catch {}
  if (last && library.files.includes(last.file) && Number.isInteger(last.page)) read(last.file,last.page,false)
  else if (library.files.length) read(library.files[0],1,false)
}).catch(()=>{el('note').textContent='Server unavailable.'})


const provider = el('provider')
if (!demo) fetch('/providers').then(r => r.json()).then(models => {
  const labels = {gguf:'GGUF local',ollama:'Ollama local',openai:'OpenAI',mistral:'Mistral',anthropic:'Claude'}
  for (const [name,model] of Object.entries(models)) {
    add(provider,'option',name==='gguf' ? labels[name] : labels[name]+' · '+model).value = name
  }
  provider.value = models.gguf ? 'gguf' : 'ollama'
  correctionOption()
}).catch(()=>{el('note').textContent='Cannot load model settings.'})

function cancelChat() {
  if (!activeChat) return
  activeChat.abort()
  activeChat.draft.textContent = 'Response interrupted.'
  activeChat = null
  el('stop').hidden = true
  el('note').textContent = ''
}
el('stop').onclick = cancelChat
el('clear').onclick = () => {
  cancelChat()
  turns = []
  el('dialog').replaceChildren()
  el('threadbar').hidden = true
  el('q').value = ''
}

function citedText(node, result) {
  node.replaceChildren()
  const refs = new Map(result.citations.map(c=>[c.id,c]))
  for (const part of result.answer.split(/(\[\d+\])/)) {
    const ref = refs.get(Number(part.slice(1,-1)))
    if (!ref || !/^\[\d+\]$/.test(part)) {
      node.append(document.createTextNode(part))
      continue
    }
    const link = add(node,'button',part)
    link.className = 'ref'
    link.title = ref.file+' · p. '+ref.page
    link.setAttribute('aria-label',link.title)
    link.onclick = () => read(ref.file,ref.page)
  }
}

function correctionOption() {
  el('correction').hidden = tab !== 'search' || !el('multi').checked ||
    !['gguf','ollama'].includes(el('provider').value)
}
provider.onchange = correctionOption
el('multi').onchange = () => {
  correctionOption()
  el('go').textContent = el('multi').checked ? 'Explore' : 'Search'
  if (demo) {
    el('hint').textContent = 'Demo · Search two sample PDFs with BM25. Run locally to import papers or ask a model.'
    return
  }
  el('hint').textContent = el('multi').checked
    ? 'Explore finds sources without a model. Ask generates an answer when the sources cover every topic.'
    : 'Open a result to read the original page.'
}

function routeDetails(card, audit) {
  const details = add(card,'details')
  details.className = 'route'
  add(details,'summary',audit.steps.length+' search'+(audit.steps.length===1?'':'es')+' · Show steps')
  const steps = add(details,'ol')
  for (const step of audit.steps) {
    const item = add(steps,'li',step.query)
    add(item,'small',step.mode+' · '+step.found+' results'+
        (step.missing.length ? ' · missing '+step.missing.join(', ') : ''))
  }
  if (audit.bridges.length) add(details,'p','Shared search term · '+audit.bridges.join(', '))
  for (const task of audit.tasks)
    add(details,'p',task.label+' · '+(task.refs.map(i=>'['+i+']').join(' ') || 'aucune source'))
  if (audit.warning) add(card,'small',audit.warning)
}

async function ask(id,synthesize) {
  const deep = el('multi').checked
  const name = synthesize ? provider.value : 'ollama'
  if (!name) { el('note').textContent = 'Select a model.'; return }
  const external = !['gguf','ollama'].includes(name)
  if (external && !confirm('Send your question, up to three previous exchanges and five excerpts to '+
      provider.selectedOptions[0].textContent+'? API fees may apply.')) return
  const question = el('q').value.trim()
  const card = document.createElement('article')
  el('dialog').prepend(card)
  el('threadbar').hidden = el('stop').hidden = false
  out.replaceChildren()
  add(card,'h2',question)
  const draft = add(card,'p')
  const info = add(card,'small')
  const controller = new AbortController()
  activeChat = controller
  controller.draft = draft
  el('note').textContent = 'Finding passages…'
  let finished = false, passages = []
  try {
    const correct = deep && synthesize && !external && el('correct').checked
    const url = deep ? '/research?synthesize='+synthesize+'&correct='+correct+'&mode=' : '/chat?mode='
    const res = await fetch(url+encodeURIComponent(el('mode').value),{
      method:'POST', headers:{'Content-Type':'application/json'}, signal:controller.signal,
      body:JSON.stringify({provider:name,question,history:synthesize ? turns.slice(-3) : [],allow_external:external})
    })
    if (!res.ok) {
      const err = await res.json()
      throw Error(typeof err.detail==='string' ? err.detail : 'Check your question and model.')
    }
    let pending = ''
    for await (const chunk of res.body.pipeThrough(new TextDecoderStream())) {
      if (controller.signal.aborted || id !== sequence) return
      const lines = (pending+chunk).split('\n')
      pending = lines.pop()
      for (const line of lines) {
        if (!line) continue
        const msg = JSON.parse(line)
        if (msg.type === 'retry') {
          el('note').textContent = 'Checking again…'
          const why = {coverage:'Missing topic',unsupported:'Unverified claim',references:'Missing references'}
          add(card,'small',why[msg.reason]+' · New search « '+msg.query+' »')
        } else if (msg.type === 'audit') {
          routeDetails(card,msg)
        } else if (msg.type === 'sources') {
          passages = msg.hits
          info.textContent = msg.model
          el('note').textContent = 'Drafting · citations pending'
          if (msg.hits.length && (synthesize || !deep)) {
            const list = add(card,'details')
            add(list,'summary','Retrieved passages ('+msg.hits.length+')')
            msg.hits.forEach((h,i)=>{
              const item = add(list,'article')
              source(item,h.file,h.page,'['+(i+1)+'] '+h.file)
              add(item,'p',h.text)
            })
          }
          if (msg.hits.length) read(msg.hits[0].file,msg.hits[0].page,false)
        } else if (msg.type === 'extracts') {
          for (const [i,h] of passages.entries()) {
            const item = add(draft,'span')
            item.className = 'evidence'
            source(item,h.file,h.page,'['+(i+1)+'] '+h.file)
            item.append(document.createTextNode(h.text))
          }
          finished = true
        } else if (msg.type === 'delta') {
          draft.append(document.createTextNode(msg.text))
        } else if (msg.type === 'usage') {
          if (msg.tokens.input != null && msg.tokens.output != null)
            info.textContent += ' · '+msg.tokens.input+' input tokens / '+msg.tokens.output+' output tokens'
          if (external) info.textContent += msg.usd == null ? ' · cost unavailable' : ' · ≈ '+msg.usd.toFixed(6)+' USD'
        } else if (msg.type === 'done') {
          citedText(draft,msg)
          if (msg.claims?.length) {
            draft.replaceChildren()
            for (const check of msg.claims) showClaim(draft,check,msg.citations)
            if (msg.claims.every(c=>c.status==='supported')) turns.push({question,answer:msg.answer})
          }
          info.textContent += ' · Check the cited sources for relevance.'
          el('q').value = ''
          finished = true
        } else if (msg.type === 'abstain' || msg.type === 'error') {
          draft.textContent = msg.message
          if (deep && !synthesize) {
            for (const h of passages) {
              add(draft,'small','Check this excerpt')
              source(draft,h.file,h.page,h.file)
              add(draft,'span','\n'+h.text)
            }
          } else if (passages.length) {
            const first = passages[0]
            add(draft,'small','Top passage · original text')
            source(draft,first.file,first.page,first.file)
            add(draft,'span','\n'+first.text)
          }
          finished = true
        }
      }
    }
    if (!finished) throw Error('Response interrupted.')
  } catch (err) {
    if (!controller.signal.aborted) draft.textContent = err.message
  } finally {
    if (activeChat === controller) {
      activeChat = null
      el('stop').hidden = true
      el('note').textContent = ''
    }
  }
}

// Selections survive another table lookup, including a change of paper.
let pinned = [], comparisonId = 0

function dimension(c) {
  return [c.dataset || 'Unknown dataset',c.target,c.metric,c.unit,c.protocol].filter(Boolean).join(' · ')
}

function showCells(parent, cells) {
  if (!cells.length) {
    add(parent,'small','Could not align columns. Check the original table.')
    return
  }
  const box = add(parent,'div')
  box.className = 'cells'
  const choice = add(box,'select')
  choice.setAttribute('aria-label','Metric and protocol')
  const groups = [...new Set(cells.map(dimension))]
  const keywords = el('q').value.toLowerCase().split(/\s+/)
  const relevant = label => label.toLowerCase().split(/\s+/).filter(x=>keywords.includes(x)).length
  groups.sort((a,b)=>relevant(b)-relevant(a))
  groups.forEach(g=>add(choice,'option',g))
  const rows = add(box,'div')
  choice.onchange = () => {
    rows.replaceChildren()
    const visible = cells.filter(c=>dimension(c)===choice.value)
    for (const c of visible) {
      const row = add(rows,'div')
      row.className = 'row'
      add(row,'span',c.model)
      add(row,'b',c.value+' '+c.unit)
      const pick = add(row,'button','Select')
      pick.setAttribute('aria-label','Select '+c.model+' '+c.value+' '+c.unit)
      pick.onclick = () => {
        if (!pinned.some(m=>m.id === c.id)) pinned = [...pinned.slice(-1), c]
        renderSelection()
      }
    }
    checkForm(rows,visible[0])
    detail(rows,'Header and source rows',[visible[0].header,...new Set(visible.map(c=>c.row))].join('\n'))
  }
  choice.onchange()
}

async function renderSelection() {
  const id = ++comparisonId
  const panel = el('selection')
  panel.replaceChildren()
  panel.hidden = !pinned.length || tab !== 'tables'
  if (!pinned.length) return
  add(panel,'h2','Selected measurements')
  for (const c of pinned) {
    const row = add(panel,'div')
    row.className = 'row'
    add(row,'b',c.model+' · '+c.value+' '+c.unit)
    add(row,'button','Remove').onclick = () => {
      pinned = pinned.filter(m=>m.id !== c.id)
      renderSelection()
    }
    add(panel,'small',dimension(c))
    source(panel,c.file,c.page,c.file+' · table '+c.table)
    detail(panel,'Check row',[c.caption,c.header,c.row].join('\n'))
  }
  if (pinned.length === 1) {
    add(panel,'p','Select a second measurement here or in another paper.')
    return
  }
  const result = add(panel,'p','Checking both sources…')
  const ref = ({file,page,table,id}) => ({file,page,table,id})
  try {
    const res = await fetch('/measurements/compare',{
      method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({left:ref(pinned[0]),right:ref(pinned[1])})
    })
    const data = await res.json()
    if (id !== comparisonId) return
    if (!res.ok) throw Error(typeof data.detail==='string' ? data.detail : 'Check the measurements.')
    const titles = {unknown:'Comparability unknown',incompatible:'Incompatible measurements',reported:'Reported scores'}
    result.replaceChildren()
    add(result,'strong',titles[data.status])
    result.append(document.createTextNode(' · '+data.reason))
  } catch (e) {
    if (id === comparisonId) result.textContent = e.message
  }
}

function locatePage() {
  const direct = tab === 'tables' && Boolean(el('tablepage').value)
  el('q').disabled = tab === 'compare' || direct
  if (tab === 'tables') el('go').textContent = direct ? 'Read page' : 'Search'
}
el('tablepage').oninput = locatePage
el('file').onchange = () => { el('tablepage').value = ''; locatePage() }

function showClaim(parent, check, citations) {
  const box = add(parent,'div')
  box.className = 'claim'
  box.dataset.status = check.status
  const labels = {supported:'Supported',contradicted:'Contradicted',insufficient:'Insufficient evidence'}
  add(box,'strong',labels[check.status])
  const line = add(box,'span')
  citedText(line,{answer:check.text+' '+check.refs.map(n=>'['+n+']').join(' '),citations})
  add(box,'small',check.reason)
  if (check.calibration) {
    const {positive, total, probability} = check.calibration
    const score = probability.toLocaleString('en-US', {style:'percent', maximumFractionDigits:1})
    detail(box, 'What does this mean?',
      `In calibration, ${positive} of ${total} similar claims were correct at the stated precision. Smoothed frequency was ${score}.\n\n` +
      'This describes synthetic examples from ten papers. It cannot tell you the probability that this claim is true.')
  }
  for (const proof of check.evidence) {
    const location = '['+proof.ref+']'+(proof.table ? ' · Table '+proof.table : '')
    detail(box,location+' · View evidence',[proof.context,proof.header,proof.row].filter(Boolean).join('\n'))
  }
}

function checkForm(parent, cell) {
  const panel = add(parent,'details')
  add(panel,'summary','Check a claim')
  const form = add(panel,'form')
  const field = add(form,'input')
  field.setAttribute('aria-label','Claim to check')
  field.required = true
  field.maxLength = 500
  field.value = cell.model+' reports a '+cell.metric+' of '+cell.value+' '+cell.unit+
    ' on '+(cell.dataset || '?')+' '+cell.target+(cell.protocol ? ' ('+cell.protocol+')' : '')
  const submit = add(form,'button','Check table')
  const result = add(panel,'div')
  result.setAttribute('aria-live','polite')
  form.onsubmit = async e => {
    e.preventDefault()
    result.textContent = 'Reading page…'
    field.readOnly = submit.disabled = true
    try {
      const res = await fetch('/verify',{method:'POST',headers:{'Content-Type':'application/json'},
        body:JSON.stringify({file:cell.file,page:cell.page,table:cell.table,text:field.value})})
      const data = await res.json()
      if (!res.ok) throw Error(typeof data.detail==='string'?data.detail:'Invalid claim.')
      result.replaceChildren()
      showClaim(result,data,[{id:1,file:cell.file,page:cell.page}])
    } catch (err) {result.textContent=err.message}
    finally {field.readOnly = submit.disabled = false}
  }
  field.oninput = () => result.replaceChildren()
}

async function reviewQuestion(id) {
  const button = el('review')
  button.disabled = true
  const note = el('note')
  note.textContent = 'Checking sources with Ollama…'
  out.replaceChildren()
  try {
    const response = await fetch('/review', {
      method: 'POST', headers: {'Content-Type':'application/json'},
      body: JSON.stringify({question: el('q').value.trim()})
    })
    if (id !== sequence) return
    if (!response.ok) {
      note.textContent = response.status === 502
        ? 'Check that Ollama is running and the model supports tools.'
        : 'Review unavailable.'
      return
    }
    const report = await response.json()
    if (id !== sequence) return
    note.textContent = report.checks.length
      ? 'Open the cited pages to check the results.'
      : 'No verified claims. Try a more specific question.'
    for (const check of report.checks) {
      const card = add(out, 'article')
      add(card, 'p', check.statement)
      source(card, check.file, check.page, check.file)
    }
    for (const pair of report.comparisons || []) {
      const card = add(out, 'article')
      add(card, 'p', pair.reason)
      for (const cell of [pair.left, pair.right]) {
        source(card, cell.file, cell.page, cell.model+' · '+cell.value+' '+cell.unit)
      }
    }
    detail(out, 'Tool calls', report.steps.join('\n') || 'No calls')
  } catch {
    if (id === sequence) note.textContent = 'Local server unavailable.'
  } finally {
    if (id === sequence) button.disabled = false
  }
}
