import { $, T, L, h, icono, boton, pide, estado, rico, avisa, intenta, cargaIconos, ventana } from '/web/comun.js'
import { inicio, videos, ideas, resultados, marca, ajustes } from '/web/paginas.js'
import { bienvenida, entrevista } from '/web/asistente.js'
import { abreVideo, cierraVideo, llega, contexto } from '/web/video.js'

// ---------------------------------------------------------------- barra
const PAGINAS = () => [['inicio', T('Inicio', 'Home'), 'casa'], ['videos', T('Vídeos', 'Videos'), 'montar'], ['ideas', T('Ideas', 'Ideas'), 'idea'], ['resultados', T('Resultados', 'Results'), 'numeros'], ['marca', T('Tu canal', 'Your channel'), 'paleta'], ['ajustes', T('Ajustes', 'Settings'), 'engranaje']]
const COLORES = ['#d9ff2b', '#ff8a5c', '#7fd4ff', '#ffd45c', '#c9a2ff', '#63e6a4']
export function barra() {
  const aqui = location.hash.slice(2).split('/')[0] || 'inicio', actual = estado.canales.find((c) => c.actual)
  const logo = document.createElement('div'); logo.innerHTML = estado.producto.icono ? `<img src="${estado.producto.icono}" width="28" height="28" alt="">` : '<svg width="28" height="28" viewBox="0 0 32 32"><rect width="32" height="32" rx="9" fill="#d9ff2b"/><path d="M12 9.5v13l11-6.5z" fill="#0d0d0f"/></svg>'
  $('#barra').replaceChildren(
    h('a.marca', { href: '#/inicio' }, logo.firstChild, h('b', estado.producto.nombre)),
    h('nav', { 'aria-label': T('Secciones', 'Sections') }, PAGINAS().map(([k, t, i]) => h('a', { href: '#/' + k, title: t, 'aria-current': aqui === k || (k === 'videos' && ['video', 'nuevo'].includes(aqui)) ? 'page' : undefined }, icono(i, 19), h('span', t)))),
    h('div.hueco'),
    !estado.propio && actual ? boton('', cambiaCanal, { clase: 'canal', titulo: T('Cambiar de canal', 'Switch channel') }) : '')
  if (!estado.propio && actual) $('#barra .canal').append(h('i', { style: { background: actual.color || COLORES[estado.canales.indexOf(actual) % 6] } }, (actual.nombre || '?')[0].toUpperCase()), h('span', actual.nombre))
}
function cambiaCanal() {
  const nombre = h('input', { placeholder: T('Nombre del canal nuevo', 'Name of the new channel') })
  const d = ventana(T('Tus canales', 'Your channels'), h('div.rejilla', estado.canales.map((c, i) => boton('', () => intenta(async () => { if (!c.actual) await pide('canal', { nombre: c.id }); d.cierra(); location.hash = '#/inicio'; await carga() }), { clase: 'canal' + (c.actual ? ' principal' : '') }))),
    h('div.botones', h('div', { style: { flex: 1 } }, nombre), boton(T('Crear canal', 'Create channel'), () => intenta(async () => { if (!nombre.value.trim()) return nombre.focus(); await pide('canal', { nombre: nombre.value, nuevo: true }); d.cierra(); await carga(); location.hash = '#/bienvenida' }), { clase: 'principal', ic: 'mas' })))
  d.querySelectorAll('.rejilla button').forEach((b, i) => { const c = estado.canales[i]; b.style.justifyContent = 'flex-start'; b.append(h('i', { style: { background: c.color || COLORES[i % 6], width: '26px', height: '26px', borderRadius: '8px', display: 'grid', placeItems: 'center', color: '#000', fontWeight: 700, fontStyle: 'normal' } }, c.nombre[0].toUpperCase()), h('span', c.nombre)) })
}

// ---------------------------------------------------------------- la IA, a la derecha
let pegado = true, arriba = 0
const nodos = new Map()
const IDEAS = () => ({
  sin: [T('¿Qué grabo hoy?', 'What should I film today?'), T('Dame tres ideas sin grabar nada', 'Give me three ideas without filming'), T('¿Qué está funcionando en mi tema?', "What's working in my niche?")],
  video: [T('Más corto', 'Make it shorter'), T('Otro principio', 'Another opening'), T('Más ritmo', 'More pace'), T('Dale otra vuelta', 'Take it further'), T('Que respire más', 'Let it breathe')],
})
function panel() {
  const charla = h('div.charla', { onscroll: () => { if (charla.scrollHeight - charla.scrollTop - charla.clientHeight < 60) pegado = true; else if (charla.scrollTop < arriba - 2) pegado = false; arriba = charla.scrollTop } })
  const texto = h('textarea', { rows: 1, 'aria-label': T('Mensaje', 'Message'), oninput: () => { texto.style.height = 'auto'; texto.style.height = Math.min(170, texto.scrollHeight) + 'px' }, onkeydown: (e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); manda() } } })
  const manda = (t) => {
    const dicho = (t || texto.value).trim(); if (!dicho) return
    const v = contexto(); texto.value = ''; texto.style.height = 'auto'; pegado = true
    const pulir = v && dicho === T('Dale otra vuelta', 'Take it further')
    intenta(() => pide('pide', { tipo: pulir ? 'pulir' : 'libre', video: v?.id, dicho, extra: v?.donde && !pulir ? `${dicho}\n\n(${v.donde})` : pulir ? '' : dicho }))
  }
  $('#ia').replaceChildren(
    h('header', h('i.latido'), h('div', h('b.que'), h('small.uso')), boton('', () => intenta(() => pide('para', {})), { ic: 'parar', titulo: T('Parar', 'Stop'), clase: 'redondo para', hidden: true }), boton('', () => document.body.classList.toggle('sin-ia'), { ic: 'panel', titulo: T('Esconder', 'Hide'), clase: 'redondo suave' })),
    h('div', h('div.avance', { hidden: true }, h('i')), h('div.preguntas')), charla,
    h('div.escribe', h('div.ideas'), h('div.fila', texto, boton('', () => manda(), { ic: 'enviar', titulo: T('Enviar', 'Send'), clase: 'principal redondo' }))))
  $('#ia').manda = manda; $('#ia').texto = texto
  nodos.clear(); for (const m of estado.charla) mensaje(m)
  if (!estado.charla.length) charla.append(h('div.calma', icono('ia', 30), h('p', T('Aquí ves en directo todo lo que hace la IA. Pídele cualquier cambio con tus palabras.', 'Watch everything the AI does here, live. Ask for any change in your own words.'))))
  sugiere(); cola(); preguntas()
  requestAnimationFrame(() => (charla.scrollTop = 1e9))
}
export function sugiere() {
  const v = contexto(), c = $('#ia .ideas'); if (!c) return
  c.replaceChildren(...IDEAS()[v ? 'video' : 'sin'].map((t) => boton(t, () => $('#ia').manda(t))))
  $('#ia').texto.placeholder = v ? T(`Pide un cambio en ${v.id}…`, `Ask for a change in ${v.id}…`) : T('Pide lo que quieras…', 'Ask for anything…')
}
function mensaje(m) {
  const c = $('#ia .charla'); if (!c) return
  let n = nodos.get(m.id)
  const clase = { aviso: 'aviso-m' }[m.quien] || m.quien
  $('.calma', c)?.remove()
  if (!n) { nodos.set(m.id, (n = h('div'))); c.append(n) }
  n.className = `m ${clase} ${m.estado || ''}`
  if (m.quien === 'vc') n.replaceChildren(icono(m.estado === 'hecho' ? 'bien' : m.estado === 'mal' ? 'mal' : m.icono || 'engranaje', 15), h('span', m.texto), ...(m.img ? [h('img', { src: m.img, loading: 'lazy', alt: '', onclick: () => ventana(m.texto, h('img.entera', { src: m.img, style: { maxHeight: 'none', maxWidth: '100%' } })) })] : []))
  else n.replaceChildren(rico(m.texto), ...(m.url ? [h('a', { href: m.url, target: '_blank', rel: 'noreferrer' }, T('Verlo', 'Open it'))] : []))
  while (c.children.length > 260) { const v = c.firstChild; v.remove() }
  ultimo = Date.now(); piensa()
  if (pegado) c.scrollTop = 1e9
}
/** Mientras la IA piensa no hay pasos que contar: que se vea que sigue ahí */
let ultimo = Date.now()
function piensa() {
  const c = $('#ia .charla'), t = estado.cola?.trabajos.find((x) => x.estado === 'en marcha' && x.tipo !== 'orden'); if (!c) return
  const va = t && !estado.charla.slice(-6).some((m) => m.estado === 'haciendo') ? (Date.now() - ultimo) / 1000 : 0
  let n = $('.piensa', c)
  if (va < 3) return n?.remove()
  n ||= h('div.m.vc.haciendo.piensa', icono('ia', 15), h('span'))
  n.lastChild.textContent = `${T('Pensando', 'Thinking')}… ${dura(va)}`
  if (n !== c.lastChild) c.append(n)
  if (pegado) c.scrollTop = 1e9
}
setInterval(piensa, 1000)
const QUE = () => ({ editar: T('Editando', 'Editing'), ia: T('Haciendo', 'Making'), direcciones: T('Pensando cómo contarlo', 'Thinking how to tell it'), guion: T('Escribiendo el guion', 'Writing the script'), largo: T('Sacando los cortos', 'Cutting the shorts'), notas: T('Haciendo tus notas', 'Doing your notes'), pulir: T('Dándole otra vuelta', 'Taking it further'), ganchos: T('Probando principios', 'Trying openings'), textos: T('Escribiendo los textos', 'Writing the captions'), traducir: T('Traduciendo', 'Translating'), carrusel: T('Diseñando el carrusel', 'Designing the carousel'), ideas: T('Buscando ideas', 'Looking for ideas'), nicho: T('Estudiando tu tema', 'Studying your niche'), semanal: T('Preparando la semana', 'Planning the week'), referencia: T('Aprendiendo el estilo', 'Learning the style'), numeros: T('Leyendo los números', 'Reading the numbers'), orden: T('Preparando', 'Preparing'), libre: T('Trabajando', 'Working') })
function cola() {
  const c = estado.cola, t = c.trabajos.find((x) => x.estado === 'en marcha') || c.trabajos[0], P = $('#ia'); if (!P.manda) return
  $('.latido', P).classList.toggle('anda', !!t); $('.para', P).hidden = !t
  $('.que', P).textContent = t ? `${t.tipo === 'orden' ? t.titulo : QUE()[t.tipo] || t.tipo}${t.video ? ' · ' + t.video : ''}` : T('Tu editor', 'Your editor')
  const mas = c.trabajos.length - 1, u = c.uso && Object.values(c.uso)[0]
  $('.uso', P).textContent = t ? (mas > 0 ? T(`y ${mas} más después`, `and ${mas} more after`) : T('Puedes seguir tocando mientras', 'You can keep editing meanwhile')) : u ? T(`Has usado el ${u} % de tu plan`, `${u}% of your plan used`) : T('Listo cuando quieras', 'Ready when you are')
  if (!t) $('.avance', P).hidden = true
}
const PASOS = () => ({ planos: T('Corta los planos', 'Cutting the shots'), capa: T('Dibuja', 'Drawing'), final: T('Junta todo', 'Putting it together'), revisa: T('Revisa', 'Checking'), portada: T('Portada', 'Cover'), sonido: T('Sonido', 'Sound'), hecho: '' })
function avance(a) {
  const n = $('#ia .avance'); if (!n) return
  n.hidden = a.x >= 1; n.firstChild.style.width = a.x * 100 + '%'
  if (a.x < 1 && estado.cola.trabajos.length) $('#ia .uso').textContent = `${PASOS()[a.que] || a.que} · ${Math.round(a.x * 100)} %`
  dispatchEvent(new CustomEvent('vc:avance', { detail: a }))
}
function preguntas() {
  const c = $('#ia .preguntas'); if (!c) return
  c.replaceChildren(...estado.preguntas.map((p) => {
    const otra = h('input', { placeholder: T('O escríbelo tú…', 'Or type your own…'), onkeydown: (e) => { if (e.key === 'Enter' && otra.value.trim()) contesta(otra.value) } })
    const contesta = (r) => intenta(() => pide('respuesta', { id: p.id, respuesta: r }))
    return h('div.pregunta', h('b', p.texto), p.opciones.map((o) => boton(o, () => contesta(o))), otra, boton(T('Decide tú', 'You decide'), () => contesta(T('Decide tú', 'You decide'))))
  }))
  if (estado.preguntas.length) document.body.classList.remove('sin-ia')
}

// ---------------------------------------------------------------- por dónde se va
export async function carga() {
  Object.assign(estado, await pide('todo'))
  document.documentElement.lang = estado.idioma || 'es'; document.title = estado.producto.nombre
  if (estado.producto.acento) document.documentElement.style.setProperty('--acento', estado.producto.acento)
  if (estado.canal) { barra(); panel() }
}
async function anda() {
  const [que, id, sub] = location.hash.slice(2).split('/'), hoja = $('#hoja')
  if (!estado.canal || !estado.idioma || estado.faltan.includes('que') || que === 'bienvenida') { if (que !== 'bienvenida') history.replaceState(null, '', '#/bienvenida'); document.body.className = 'solo'; cierraVideo(); return bienvenida(hoja, async () => { await carga(); document.body.className = ''; location.hash === '#/inicio' ? anda() : (location.hash = '#/inicio') }) }
  if (que !== 'video') cierraVideo()
  document.body.classList.remove('solo'); document.body.classList.toggle('dentro', que === 'video'); document.body.classList.toggle('preguntando', que === 'nuevo')
  barra(); sugiere()
  hoja.scrollTop = 0
  if (que === 'video') await abreVideo(hoja, id, sub); else if (que === 'nuevo') entrevista(hoja, id || 'clips', sub); else await ({ videos, ideas, resultados, marca, ajustes }[que] || inicio)(hoja)
  sugiere()
}
export const repinta = () => { const q = location.hash.slice(2).split('/')[0]; if (!['video', 'nuevo', 'ajustes', 'marca', 'bienvenida'].includes(q) && !$('dialog[open], .entrevista')) anda() } // a media entrevista no se toca nada: se perdería por dónde iba

// ---------------------------------------------------------------- avisar cuando algo acaba y no se está mirando
const LISTO = () => ({ editar: T('El montaje está listo', 'The edit is ready'), ia: T('El vídeo está montado', 'The video is edited'), pulir: T('Le he dado otra vuelta', "I've taken it further"), direcciones: T('Tienes tres maneras de contarlo', 'Three ways to tell it are ready'), guion: T('El guion está escrito', 'The script is ready'), largo: T('Los cortos están sacados', 'Your shorts are ready'), notas: T('Tus notas están hechas', 'Your notes are done'), entregar: T('El vídeo está hecho', 'Your video is ready'), carrusel: T('El carrusel está listo', 'The carousel is ready'), ideas: T('Tienes ideas nuevas', 'You have new ideas'), nicho: T('He estudiado tu tema', "I've studied your niche"), referencia: T('El estilo está aprendido', 'The style is ready'), ganchos: T('Tienes otros tres principios', 'Three other openings are ready'), traducir: T('La traducción está lista', 'The translation is ready') })
function avisaFuera(texto, donde) {
  if (!document.hidden) return
  document.title = '● ' + texto
  if (window.Notification?.permission !== 'granted') return
  const n = new Notification(estado.producto.nombre, { body: texto, tag: donde })
  n.onclick = () => { focus(); location.hash = donde; n.close() }
}
document.addEventListener('visibilitychange', () => { if (!document.hidden && estado.producto) document.title = estado.producto.nombre })
/** La primera vez que algo va a tardar, se ofrece a avisar. Una sola vez. */
function ofreceAvisar() {
  if (window.Notification?.permission !== 'default' || localStorage.avisos || !estado.cola.trabajos.some((t) => ['editar', 'ia', 'largo', 'entregar', 'direcciones', 'nicho'].includes(t.hace))) return
  localStorage.avisos = 'preguntado'
  setTimeout(() => avisa(T('Tardo unos minutos. ¿Te aviso cuando acabe?', 'This takes a few minutes. Shall I let you know when it is done?'), { accion: T('Avísame', 'Notify me'), hacer: () => Notification.requestPermission() }), 1500)
}

function escucha() {
  const e = new EventSource('/api/eventos')
  let cortado = false
  e.onopen = () => { if (cortado) carga().then(repinta); cortado = false }
  e.onerror = () => { cortado = true }
  e.onmessage = async (x) => {
    const { tipo, datos } = JSON.parse(x.data)
    if (tipo === 'charla') { const i = estado.charla.findIndex((m) => m.id === datos.id); i < 0 ? estado.charla.push(datos) : (estado.charla[i] = datos); mensaje(datos) }
    else if (tipo === 'cola') { estado.cola = datos; cola(); dispatchEvent(new CustomEvent('vc:cola')); ofreceAvisar() }
    else if (tipo === 'preguntas') { if (datos.length > estado.preguntas.length) avisaFuera(T('Tengo una pregunta para ti', 'I have a question for you'), location.hash); estado.preguntas = datos; preguntas() }
    else if (tipo === 'hecho') { if (datos.bien && LISTO()[datos.hace]) avisaFuera(LISTO()[datos.hace] + (datos.video ? ` · ${estado.tablero.find((v) => v.id === datos.video)?.titulo || datos.video}` : ''), datos.video ? `#/video/${datos.video}` : '#/inicio'); llega(tipo, datos) }
    else if (tipo === 'avance') avance(datos)
    else if (tipo === 'tablero') { clearTimeout(escucha.r); (escucha.v ||= new Set()); (datos.videos || []).forEach((v) => escucha.v.add(v)); escucha.r = setTimeout(async () => { const videos = [...escucha.v]; escucha.v = null; try { Object.assign(estado, await pide('tablero')) } catch { return } repinta(); llega('tablero', { ...datos, videos }); dispatchEvent(new CustomEvent('vc:tablero', { detail: videos })) }, 150) }
    else if (tipo === 'canal') { await carga(); repinta() }
    else if (tipo === 'ideas' && location.hash.startsWith('#/ideas')) anda()
    else llega(tipo, datos)
  }
}
addEventListener('hashchange', () => anda().catch((e) => avisa(e.message, { mal: true })))
addEventListener('dragover', (e) => e.preventDefault()); addEventListener('drop', (e) => e.preventDefault())
try { await cargaIconos(); await carga(); escucha(); await anda() } catch (e) { console.error(e); document.body.className = 'solo'; $('#hoja').replaceChildren(h('div.pagina', h('h1', e.message))) }
