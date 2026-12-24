// La vista previa de la app: el mismo código que hace el vídeo, moviéndose con un archivo ligero. Vive en otro origen que la app,
// porque aquí corren también las animaciones que escribe la IA. Se habla con ella por mensajes.
const lienzo = document.getElementById('lienzo')
const nuevo = (id, tag = 'div') => Object.assign(document.createElement(tag), { id })
const directo = nuevo('directo'), video = document.createElement('video'), marca = nuevo('marca'), guia = nuevo('guia'), zonas = nuevo('zonas')
const hoja = document.createElement('style')
hoja.textContent = `html,body{margin:0;background:#000;user-select:none;-webkit-user-select:none;height:100%}
#todo{position:absolute;left:0;top:0;transform-origin:0 0;overflow:hidden}
#directo{position:absolute;left:0;top:0;overflow:hidden}#directo video{display:block;width:100%}
#marca{position:absolute;border:2px solid #d9ff2b;border-radius:4px;pointer-events:none;display:none;box-shadow:0 0 0 1px #0008,inset 0 0 0 1px #0008}
#guia{position:absolute;top:0;bottom:0;width:1px;background:#d9ff2b;display:none;pointer-events:none}
#zonas{position:absolute;inset:0;display:none;pointer-events:none}#zonas i{position:absolute;background:repeating-linear-gradient(45deg,#ff3b3055 0 6px,#ff3b3022 6px 12px)}
body.coge *{cursor:grabbing!important}[data-i]:not([data-i^=p]) .dentro{cursor:grab}`
document.head.append(hoja)
const todo = nuevo('todo')
Object.assign(video, { preload: 'auto', playsInline: true })
directo.append(video); todo.append(directo, lienzo, zonas, guia, marca); document.body.prepend(todo)

let datos = null, lista = false, sucio = true, turno = 0, elegido = null, ultimo = -1, k = 1
const dice = (que, d = {}) => parent.postMessage({ previa: 1, que, ...d }, '*')
const espera = (n, e) => new Promise((s) => n.addEventListener(e, s, { once: true }))
const encaja = () => { if (!datos) return; k = innerWidth / datos.ancho; todo.style.transform = `scale(${k})`; todo.style.width = datos.ancho + 'px'; todo.style.height = datos.alto + 'px' }
addEventListener('resize', () => { encaja(); sucio = true })
video.addEventListener('seeked', () => (sucio = true))
video.addEventListener('ended', () => (sucio = true))

let quiere = {} // adónde ir y si darle al play, si se pide mientras se prepara
async function prepara(m) {
  const mio = ++turno, t = m.t ?? video.currentTime, iba = !video.paused
  lista = false; quiere = {}
  if (video.dataset.src !== m.archivo) {
    video.dataset.src = m.archivo; video.src = m.archivo
    await espera(video, 'loadeddata')
    if (mio !== turno) return
  }
  const antes = document.querySelectorAll('#lienzo video'); antes.forEach((v) => v.pause())
  if (!(await window.preparar(m.datos, video)) || mio !== turno) return
  datos = m.datos
  const n = datos.capas.length, esc = datos.ancho / datos.W
  Object.assign(directo.style, { width: datos.ancho + 'px', height: datos.alto + 'px' }); video.style.height = n * 100 + '%'
  const z = datos.zona
  zonas.replaceChildren(...[[0, 0, datos.W, z.arriba], [0, z.abajo, datos.W, datos.H - z.abajo], [0, z.arriba, z.izq, z.abajo - z.arriba], [z.der, z.arriba, datos.W - z.der, z.abajo - z.arriba]].map(([x, y, w, h]) => { const i = document.createElement('i'); Object.assign(i.style, { left: x * esc + 'px', top: y * esc + 'px', width: w * esc + 'px', height: h * esc + 'px' }); return i }))
  encaja()
  video.currentTime = Math.min(quiere.t ?? t, datos.fotogramas / datos.fps - 0.04)
  lista = true; sucio = true; ultimo = -1
  if (quiere.anda ?? (iba || m.anda)) video.play().catch(() => {})
  dice('preparada', { total: datos.fotogramas / datos.fps })
}

const pieza = (i) => document.querySelector(`[data-i="${i}"]`)
function recuadra() {
  const n = elegido !== null && pieza(elegido), d = n && (n.querySelector('.dentro') || n.firstElementChild || n), r = d && n.style.display !== 'none' && d.getBoundingClientRect()
  if (!r || r.width < 2) { marca.style.display = 'none'; return }
  const g = 6
  Object.assign(marca.style, { display: 'block', left: r.left / k - g + 'px', top: r.top / k - g + 'px', width: r.width / k + 2 * g - 4 + 'px', height: r.height / k + 2 * g - 4 + 'px' })
}
function tic() {
  requestAnimationFrame(tic)
  if (!lista) return
  const f = Math.round(video.currentTime * datos.fps)
  if (!sucio && f === ultimo) return
  sucio = false; ultimo = f
  try { window.pintar(video.currentTime) } catch (e) { dice('mal', { error: e.message }) }
  recuadra()
  dice('t', { t: video.currentTime, anda: !video.paused })
}
requestAnimationFrame(tic)

// ---- Tocar lo que se ve: un clic lo marca, arrastrar lo mueve
const bajo = (e) => { for (const n of document.elementsFromPoint(e.clientX, e.clientY)) { const p = n.closest('[data-i]'); if (p && n !== p) return p } }
addEventListener('pointerdown', (e) => {
  if (!lista || e.button) return
  const p = bajo(e), suelta = p && !p.dataset.i.startsWith('p'), caja = suelta && p.classList.contains('caja'), esc = (datos.ancho / datos.W) * k
  const x0 = e.clientX, y0 = e.clientY
  let movido = false, dx = 0, dy = 0
  const mueve = (ev) => {
    if (!movido && Math.hypot(ev.clientX - x0, ev.clientY - y0) < 5) return
    if (!caja) return
    if (!movido) { movido = true; video.pause(); elegido = p.dataset.i; document.body.classList.add('coge') }
    dx = (ev.clientX - x0) / esc; dy = (ev.clientY - y0) / esc
    const centro = p.offsetLeft + dx + p.offsetWidth / 2 - datos.W / 2, imana = Math.abs(centro) < 16
    if (imana) dx -= centro
    guia.style.display = imana ? 'block' : 'none'; guia.style.left = datos.ancho / 2 + 'px'
    for (const n of document.querySelectorAll(`[data-i="${p.dataset.i}"]`)) n.style.translate = `${dx}px ${dy}px`
    recuadra()
  }
  const arriba = (ev) => {
    removeEventListener('pointermove', mueve); removeEventListener('pointerup', arriba); removeEventListener('pointercancel', arriba)
    guia.style.display = 'none'; document.body.classList.remove('coge')
    if (!movido) { dice('toca', { i: p ? p.dataset.i : null, doble: ev.detail > 1 }); return }
    const d = p.querySelector('.dentro'), al = { 'flex-start': 'izq', center: 'centro', 'flex-end': 'der' }[p.style.alignItems] || 'centro'
    dice('mueve', { i: +p.dataset.i, pos: [Math.round(p.offsetLeft + dx), Math.round(p.offsetTop + d.offsetTop + dy)], ancho: Math.round(p.offsetWidth), alinea: al })
  }
  addEventListener('pointermove', mueve); addEventListener('pointerup', arriba); addEventListener('pointercancel', arriba)
})
addEventListener('dblclick', (e) => { const p = lista && bajo(e); if (p) dice('edita', { i: p.dataset.i }) })
addEventListener('keydown', (e) => { dice('tecla', { key: e.key, shift: e.shiftKey, ctrl: e.ctrlKey || e.metaKey }); if (e.key === ' ' || e.key.startsWith('Arrow')) e.preventDefault() })

addEventListener('message', (e) => {
  if (e.source !== parent || !e.data?.previa) return
  const m = e.data
  if (m.que === 'prepara') prepara(m).catch((x) => dice('mal', { error: x.message }))
  else if (!lista && ['ir', 'play', 'pausa'].includes(m.que)) quiere = m.que === 'ir' ? { ...quiere, t: m.t } : { ...quiere, anda: m.que === 'play' }
  else if (m.que === 'ir') { video.currentTime = Math.max(0, Math.min(m.t, (datos?.fotogramas || 1) / 30 - 0.02)); sucio = true }
  else if (m.que === 'play') video.play().catch((x) => dice('mal', { error: x.message }))
  else if (m.que === 'pausa') { video.pause(); sucio = true }
  else if (m.que === 'vel') video.playbackRate = m.v
  else if (m.que === 'elige') { elegido = m.i; sucio = true }
  else if (m.que === 'zonas') { zonas.style.display = m.ve ? 'block' : 'none' }
})
dice('lista')
