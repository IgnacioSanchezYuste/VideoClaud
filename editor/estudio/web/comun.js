// Lo que usan todas las pantallas
export const $ = (s, d = document) => d.querySelector(s)
export const $$ = (s, d = document) => [...d.querySelectorAll(s)]
export const estado = { tablero: [], charla: [], cola: { trabajos: [] }, piloto: [], preguntas: [], estilos: [], perfil: {}, marca: {}, canales: [], redes: {}, idioma: 'es' }
/** Lo que lee la persona, en su idioma */
export const T = (es, en) => (estado.idioma === 'en' ? en : es)
export const L = (x) => (typeof x === 'string' ? x : Array.isArray(x) ? T(x[0], x[1]) : x?.[estado.idioma] ?? x?.es ?? '')

// Lo que no hay no se pinta, tampoco con las funciones del navegador: sin esto, un `x && h(…)` acaba escribiendo «false» o «undefined» en la página
const hay = (x) => x !== null && x !== undefined && x !== false
for (const k of ['append', 'prepend', 'replaceChildren']) {
  const suya = Element.prototype[k]
  Element.prototype[k] = function (...xs) { return suya.apply(this, xs.flat(4).filter(hay)) }
}

/** h('button.grande', {onclick}, 'texto', nodo…) */
export function h(que, props, ...hijos) {
  const [tag, ...clases] = que.split('.')
  const n = document.createElement(tag || 'div')
  if (clases.length) n.className = clases.join(' ')
  if (props !== null && props !== undefined && (typeof props !== 'object' || props instanceof Node || Array.isArray(props))) { hijos.unshift(props); props = null }
  for (const [k, v] of Object.entries(props || {})) {
    if (v === undefined || v === null || v === false) continue
    if (k.startsWith('on')) n.addEventListener(k.slice(2), v)
    else if (k === 'style' && typeof v === 'object') for (const [a, b] of Object.entries(v)) a.startsWith('--') ? n.style.setProperty(a, b) : (n.style[a] = b)
    else if (k === 'class') n.className += ' ' + v
    else if (k in n && !['list', 'form', 'width', 'height'].includes(k)) n[k] = v
    else n.setAttribute(k, v === true ? '' : v)
  }
  n.append(...hijos)
  return n
}

// ---- iconos: los mismos de la biblioteca de los vídeos
let dibujos = {}
export const cargaIconos = async () => { dibujos = await (await fetch('/editor/banco/iconos/iconos.json')).json() }
const NOMBRES = { ojo: 'eye', cubo: 'box', tijeras: 'scissors', montar: 'clapperboard', lupa: 'search', portada: 'image', bien: 'check', lista: 'list', lapiz: 'pencil', guardar: 'download', engranaje: 'settings', mal: 'x', play: 'play', pausa: 'pause', inicio: 'skip-back', deshacer: 'undo-2', rehacer: 'redo-2', basura: 'trash', mas: 'plus', movil: 'smartphone', camara: 'video', parar: 'square', enviar: 'arrow-up', casa: 'house', numeros: 'chart-no-axes-column', carpeta: 'folder', copiar: 'copy', fuera: 'external-link', zona: 'smartphone', sonido: 'volume-2', reloj: 'clock', calendario: 'calendar-days', campana: 'bell', idea: 'lightbulb', paleta: 'palette', escoba: 'brush-cleaning', libro: 'book-open', pregunta: 'message-circle-question-mark', musica: 'audio-lines', ia: 'sparkles', nota: 'message-square', texto: 'type', subs: 'captions', micro: 'mic', pantalla: 'monitor', sube: 'upload', fotos: 'images', aviso: 'info', abajo: 'chevron-down', der: 'chevron-right', izq: 'chevron-left', atras: 'arrow-left', sigue: 'arrow-right', panel: 'panel-right', gente: 'users', cohete: 'rocket', estrella: 'star', capas: 'layers', largo: 'scissors-line-dashed', cine: 'film', mundo: 'globe', otra: 'refresh-cw', enlace: 'link', idiomas: 'languages', bandera: 'flag', candado: 'lock', mueve: 'grip-vertical', formas: 'shapes', repite: 'repeat', rayo: 'zap', disco: 'hard-drive', persona: 'user-round', manos: 'hand', prohibido: 'ban', caja: 'package' }
export function icono(n, tam = 18) {
  const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg'), d = dibujos[NOMBRES[n] || n] || dibujos.circle
  for (const [k, v] of Object.entries({ viewBox: '0 0 24 24', width: tam, height: tam, fill: 'none', stroke: 'currentColor', 'stroke-width': 2, 'stroke-linecap': 'round', 'stroke-linejoin': 'round', 'aria-hidden': 'true', class: 'icono' })) s.setAttribute(k, v)
  s.innerHTML = d ? d[0] : ''
  return s
}
export const boton = (texto, onclick, { clase = '', ic, titulo, tam, ...mas } = {}) => h('button', { type: 'button', class: clase, onclick, title: titulo, 'aria-label': texto ? undefined : titulo, ...mas }, ic && icono(ic, tam), texto && h('span', texto))

// ---- hablar con el programa
export async function pide(ruta, datos, metodo) {
  let r
  try {
    r = await fetch('/api/' + ruta, datos === undefined ? {} : { method: metodo || 'POST', headers: { 'X-VC': '1', 'Content-Type': 'application/json' }, body: JSON.stringify(datos) })
  } catch { throw Error(T('La app está cerrada. Vuelve a abrirla con su acceso directo.', 'The app is closed. Open it again from its shortcut.')) }
  const j = await r.json().catch(() => ({ error: T('No ha contestado bien', 'Bad answer') }))
  if (!r.ok) throw Error(j.error || T('No ha podido ser', "That didn't work"))
  return j
}
/** Sube un archivo grande enseñando por dónde va */
export function sube(cola, archivo, avance) {
  return new Promise((bien, mal) => {
    const x = new XMLHttpRequest()
    x.open('POST', '/api/subir?' + new URLSearchParams(cola)); x.setRequestHeader('X-VC', '1')
    x.upload.onprogress = (e) => avance?.(e.loaded / e.total)
    x.onload = () => { let j = {}; try { j = JSON.parse(x.responseText) } catch { /* vacío */ } x.status === 200 ? bien(j) : mal(Error(j.error || T('No se ha podido subir', 'Upload failed'))) }
    x.onerror = () => mal(Error(T('Se ha cortado la subida', 'The upload was cut off')))
    x.send(archivo)
  })
}
export function avisa(texto, { mal, accion, hacer } = {}) {
  const n = h('div.aviso' + (mal ? '.mal' : ''), icono(mal ? 'aviso' : 'bien'), h('span', texto), accion && boton(accion, () => { hacer(); n.remove() }, { clase: 'suave' }))
  const a = $('#avisos'); a.replaceChildren(n)
  // con una ventana abierta, lo de fuera queda borroso y no se puede tocar: el aviso va dentro de ella y por encima de todo
  ;([...document.querySelectorAll('dialog[open]')].pop() || document.body).append(a); a.showPopover?.()
  setTimeout(() => n.remove(), mal || accion ? 9000 : 4500)
}
export const intenta = async (f, bot) => { bot?.classList.add('pensando'); try { return await f() } catch (e) { avisa(e.message, { mal: true }) } finally { bot?.classList.remove('pensando') } }

// ---- números y fechas
export const loc = () => (estado.idioma === 'en' ? 'en-GB' : 'es-ES')
export const n1 = (x, d = 1) => Number(x).toLocaleString(loc(), { maximumFractionDigits: d })
export const corto = (x) => (x >= 1e6 ? n1(x / 1e6) + ' M' : x >= 1e4 ? n1(x / 1e3, 0) + (estado.idioma === 'en' ? 'k' : ' mil') : n1(x, 0))
export const seg = (t) => { t = Math.max(0, t || 0); const m = Math.floor(t / 60), s = t - m * 60; return `${m}:${s.toFixed(1).padStart(4, '0').replace('.', estado.idioma === 'en' ? '.' : ',')}` }
export const dura = (t) => (t >= 60 ? `${Math.floor(t / 60)} min ${Math.round(t % 60) || ''}`.trim() + (Math.round(t % 60) ? ' s' : '') : `${n1(t, t < 10 ? 1 : 0)} s`)
export const cuando = (iso) => (iso ? new Date(iso).toLocaleString(loc(), { weekday: 'long', day: 'numeric', month: 'long', hour: '2-digit', minute: '2-digit' }) : '')
export const pesa = (b) => (b > 1e9 ? n1(b / 1e9) + ' GB' : n1(b / 1e6, 0) + ' MB')

/** Lo justo de Markdown: negrita, código, enlaces y listas. Nunca HTML ajeno. */
export function rico(texto) {
  const caja = h('div.rico'); let lista = null
  const linea = (s, d) => { for (const t of s.split(/(\*\*.+?\*\*|`[^`]+`|\[[^\]]+\]\([^)\s]+\)|\*[^*\s][^*]*\*)/g)) {
    let m
    if (/^\*\*/.test(t)) d.append(h('b', t.slice(2, -2)))
    else if (/^`/.test(t)) d.append(h('code', t.slice(1, -1)))
    else if ((m = /^\[(.+)\]\((.+)\)$/.exec(t))) d.append(/^https?:/.test(m[2]) ? h('a', { href: m[2], target: '_blank', rel: 'noreferrer' }, m[1]) : h('b', m[1]))
    else if (/^\*[^*]/.test(t) && t.endsWith('*')) d.append(h('em', t.slice(1, -1)))
    else if (t) d.append(t)
  } return d }
  for (const l of String(texto).split('\n')) {
    const m = /^\s*(?:[-*–·]|\d+[.)])\s+(.*)/.exec(l)
    if (m) { if (!lista) caja.append(lista = h('ul')); lista.append(linea(m[1], h('li'))); continue }
    lista = null
    if (l.trim()) caja.append(linea(l.replace(/^#+\s*/, ''), h(/^#/.test(l) ? 'h4' : 'p')))
  }
  return caja
}

// ---- piezas de pantalla
export function ventana(titulo, ...dentro) {
  const quita = () => { const a = $('#avisos'); if (d.contains(a)) { document.body.append(a); a.showPopover?.() } d.remove() }
  const cierra = () => { d.close(); quita() }
  const d = h('dialog.ventana', { onclick: (e) => { if (e.target === d) cierra() }, onclose: quita }, h('header', h('h2', titulo), boton('', cierra, { ic: 'mal', titulo: T('Cerrar', 'Close'), clase: 'redondo' })), h('div.dentro', dentro))
  document.body.append(d); d.showModal(); d.cierra = cierra
  return d
}
/** El código para abrir un vídeo en el móvil y subirle clips desde ahí. Devuelve la ventana. */
export async function desdeElMovil(video, texto, ...mas) {
  const [r, { default: qr }] = await Promise.all([pide('movil', {}), import('/web/qr.js')]), url = r.url + '#' + video, q = qr(0, 'M'); q.addData(url); q.make()
  const s = h('div', { style: { width: '270px', background: '#fff', padding: '12px', borderRadius: '16px', justifySelf: 'center' } }); s.innerHTML = q.createSvgTag({ scalable: true, margin: 0 })
  return ventana(T('Desde el móvil', 'From your phone'), s, h('p', T('Apunta con la cámara. El móvil tiene que estar en la misma wifi que el ordenador. ', 'Point your camera at it. The phone must be on the same wifi as the computer. ') + texto), ...mas, h('details', h('summary', T('¿No se abre?', "Doesn't open?")), h('p.suave-t', T('Si el ordenador pregunta por permisos de red, di que sí a las redes privadas. O escribe esta dirección en el móvil:', 'If the computer asks about network permission, allow private networks. Or type this address on the phone:')), h('code', { style: { overflowWrap: 'anywhere' } }, url)))
}
export const pregunta = (titulo, texto, si) => new Promise((r) => {
  const d = ventana(titulo, h('p', texto), h('div.botones', boton(T('Mejor no', 'Not now'), () => { r(false); d.cierra() }, { clase: 'suave' }), boton(si, () => { r(true); d.cierra() }, { clase: 'principal' })))
  d.addEventListener('close', () => r(false))
})
/** Opciones que se eligen de un toque. ops: [[valor, texto, icono, explicación]] */
export function elige(ops, valor, cambia, { varios = false, clase = '' } = {}) {
  let v = varios ? [...(valor || [])] : valor
  const n = h('div.elige.' + (clase || 'fichas'), { role: varios ? 'group' : 'radiogroup' })
  const pinta = () => n.replaceChildren(...ops.map(([k, t, ic, que]) => {
    const si = varios ? v.includes(k) : v === k
    return h('button' + (si ? '.si' : ''), { type: 'button', role: varios ? 'checkbox' : 'radio', 'aria-checked': String(si), onclick: () => { v = varios ? (si ? v.filter((x) => x !== k) : [...v, k]) : k; pinta(); cambia(v) } }, ic && icono(ic, clase === 'tarjetas' ? 26 : 17), h('span', h('b', t), que && h('small', que)))
  }))
  pinta()
  n.pon = (x) => { v = varios ? [...(x || [])] : x; pinta() }
  return n
}
export const campo = (nombre, n, ayuda) => h(/^(INPUT|TEXTAREA|SELECT)$/.test(n?.tagName) ? 'label.campo' : 'div.campo', h('span', nombre), n, ayuda && h('small', ayuda))
export const REDES = { tiktok: 'TikTok', instagram: 'Instagram', youtube: 'YouTube', facebook: 'Facebook', linkedin: 'LinkedIn', twitter: 'X', threads: 'Threads', pinterest: 'Pinterest' }
export const ESTADOS = () => ({ idea: T('Idea', 'Idea'), guion: T('Por grabar', 'To record'), grabado: T('Con clips', 'Has clips'), montando: T('Montando', 'Editing'), listo: T('Listo', 'Ready'), programado: T('Programado', 'Scheduled'), publicado: T('Publicado', 'Published'), descartado: T('Descartado', 'Dropped') })
export const GRUPOS = () => ({ camara: T('Hablando a cámara', 'Talking to camera'), documental: T('Historia documental', 'Documentary'), producto: T('Producto y marca', 'Product & brand'), propio: T('Tuyos', 'Yours') })
export const videoDe = (id) => estado.tablero.find((v) => v.id === id)
export const estiloDe = (id) => estado.estilos.find((e) => e.id === id)
export const trabaja = (video, tipo) => estado.cola.trabajos.some((t) => (!video || t.video === video) && (!tipo || t.tipo === tipo))
export const soloDeImagen = (l) => [...l].filter((f) => /^(video|image|audio)\//.test(f.type) || /\.(mov|mkv|heic|m4v|3gp|mts|glb|stl)$/i.test(f.name))
/** La foto de un modelo en 3D. La primera vez tarda unos segundos, que hay que dibujarla. */
export const fotoFigura = (id, x, grande) => h('img', { src: `/api/figura/${id}?ruta=${encodeURIComponent(x.ruta)}${grande ? '&grande=1' : ''}`, alt: '', loading: 'lazy' })

/** Un sitio donde soltar archivos o elegirlos */
export function suelta(texto, recibe, { acepta = 'video/*,image/*,audio/*,.mov,.mkv,.heic,.glb,.stl', varios = true, ic = 'sube', sub } = {}) {
  const e = h('input', { type: 'file', multiple: varios, accept: acepta, hidden: true, onchange: () => { recibe([...e.files]); e.value = '' } })
  const n = h('button.suelta', { type: 'button', onclick: () => e.click(), ondragover: (x) => { x.preventDefault(); n.classList.add('encima') }, ondragleave: () => n.classList.remove('encima'), ondrop: (x) => { x.preventDefault(); x.stopPropagation(); n.classList.remove('encima'); recibe([...x.dataTransfer.files]) } }, icono(ic, 34), h('b', texto), sub && h('small', sub), e)
  return n
}
/** Las tarjetas de los estilos: se mueven solas al pasar por encima */
export function galeria(valor, cambia, { auto = false, chica = false, prefiere = [] } = {}) {
  let v = valor, grupo = null
  const n = h('div.galeria' + (chica ? '.chica' : '')), filtros = h('div.elige.fichas'), g = GRUPOS()
  const pinta = () => {
    const tengo = new Set(estado.estilos.map((e) => e.grupo)), hay = [...Object.keys(g), ...tengo].filter((k, i, l) => tengo.has(k) && l.indexOf(k) === i)
    filtros.replaceChildren(...[[null, T('Todos', 'All')], ...hay.map((k) => [k, g[k] || k])].map(([k, t]) => h('button' + (grupo === k ? '.si' : ''), { type: 'button', onclick: () => { grupo = k; pinta() } }, h('span', h('b', t)))))
    const l = estado.estilos.filter((e) => !grupo || e.grupo === grupo).sort((a, b) => prefiere.includes(b.id) - prefiere.includes(a.id) || hay.indexOf(a.grupo) - hay.indexOf(b.grupo))
    n.replaceChildren(...[auto && h('button.estilo.auto' + (!v || v === 'auto' ? '.si' : ''), { type: 'button', onclick: () => { v = 'auto'; pinta(); cambia('auto') } }, h('div.muestra', icono('ia', 40)), h('b', T('Elige tú', 'You choose')), h('small', T('El que mejor le vaya a lo que cuento', 'Whatever suits the story best'))), ...l.map((e) => tarjetaEstilo(e, v === e.id, () => { v = e.id; pinta(); cambia(e.id) }))].filter(Boolean))
  }
  pinta()
  const caja = h('div.con-filtros', filtros, n)
  caja.pon = (x) => { v = x; pinta() }
  return caja
}
export function tarjetaEstilo(e, si, onclick) {
  const p = Object.values(e.paletas || {})[0] || {}
  const vid = e.video && h('video', { src: e.video, poster: e.foto, muted: true, loop: true, playsInline: true, preload: 'none' })
  return h('button.estilo' + (si ? '.si' : ''), { type: 'button', onclick, 'aria-pressed': String(si), onpointerenter: () => vid?.play().catch(() => {}), onpointerleave: () => vid?.pause() },
    h('div.muestra', { style: { background: p.fondo, color: p.tinta } }, vid || h('strong', { style: { fontFamily: `'${e.fuentes?.titulo}'` } }, L(e.nombre))),
    h('b', L(e.nombre)), h('small', L(e.lema)))
}
// Una miniatura que no se ha podido sacar no deja un dibujo roto
for (const x of ['error', 'load']) document.addEventListener(x, (e) => { if (e.target?.tagName === 'IMG') e.target.style.visibility = x === 'error' ? 'hidden' : '' }, true)
