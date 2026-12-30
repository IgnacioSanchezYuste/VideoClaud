import { $, T, L, h, icono, boton, pide, estado, avisa, intenta, elige, campo, galeria, suelta, sube, ventana, pregunta, trabaja, n1, corto, cuando, pesa, REDES, ESTADOS, estiloDe, videoDe } from '/web/comun.js'
import { marcaDe, ordenador, sinIA } from '/web/asistente.js'
import { calendario, sale, elDia, deClave, clave } from '/web/calendario.js'

const cabeza = (t, sub, ...mas) => h('header', h('div', h('h1', t), sub && h('p.suave-t', { style: { marginTop: '8px', fontSize: '16px' } }, sub)), mas)
const seccion = (t, dentro, ...mas) => h('section.seccion', h('header', h('h2', t), mas), dentro)
const pagina = (hoja, ...x) => hoja.replaceChildren(h('div.pagina', x))
const conIA = (f) => () => (estado.ia?.dentro ? intenta(f) : sinIA())

const enEspera = (v) => !!v.espera && ['idea', 'guion', 'grabado'].includes(v.estado)
/** Los últimos primero; los que esperan a algo, al final */
const enOrden = (l) => [...l].reverse().sort((a, b) => enEspera(a) - enEspera(b))
export function tarjeta(v) {
  const E = ESTADOS(), anda = trabaja(v.id), falta = v.estado === 'guion' && v.planos, espera = enEspera(v)
  return h('a.video', { href: '#/video/' + v.id }, h('div.foto', v.portada || v.mini ? h('img', { src: v.portada || v.mini, alt: '', loading: 'lazy' }) : v.gancho ? h('span.dicho', '«' + v.gancho + '»') : icono({ idea: 'idea', ia: 'ia', largo: 'largo' }[v.tipo] || 'camara', 34), h('span.sello' + (anda ? '.anda' : '.' + v.estado), anda ? T('En marcha', 'Working') : espera ? T('En espera', 'On hold') : E[v.estado])),
    h('div', h('b', v.titulo), h('small', espera ? T('Hasta: ', 'Until: ') + v.espera : falta ? T(`${v.hechos} de ${v.planos} planos`, `${v.hechos} of ${v.planos} shots`) : [v.id, v.que, v.estilo && v.estilo !== 'auto' && L(estiloDe(v.estilo)?.nombre)].filter(Boolean).join(' · '))))
}
const PUERTAS = () => [['clips', T('He grabado algo', "I've filmed something"), T('Suelta tus clips y sale un vídeo', 'Drop your clips, get a video'), 'camara'], ['idea', T('Tengo una idea', 'I have an idea'), T('Te escribo el guion y qué grabar', "I'll write the script and shot list"), 'idea'], ['ia', T('Hazlo tú entero', 'You make it all'), T('Voz, dibujos, mapas y datos, sin grabar', 'Voice, drawings, maps and data, no filming'), 'ia'], ['largo', T('Tengo un vídeo largo', 'I have a long video'), T('Le saco los mejores cortos', "I'll cut the best shorts"), 'largo'], ['copia', T('Me gusta este estilo', 'I like this style'), T('Dame un vídeo y lo aprendo', "Give me a video and I'll learn it"), 'paleta']]

// ---------------------------------------------------------------- inicio
export function inicio(hoja) {
  const l = estado.tablero, tuyo = []
  for (const v of l) {
    if (trabaja(v.id)) continue
    const s = sale(v), lejos = s && !s.fijo ? Math.round((deClave(s.dia) - deClave(clave(new Date()))) / 864e5) : 99
    const para = lejos < 0 ? T(' · tenía que haber salido ya', ' · it should be out by now') : lejos === 0 ? T(' · sale hoy', ' · goes out today') : lejos < 7 ? T(` · sale el ${elDia(deClave(s.dia), { weekday: 'long' })}`, ` · goes out on ${elDia(deClave(s.dia), { weekday: 'long' })}`) : ''
    const va = (icono_, t, que, tab, bot) => tuyo.push(h('div.tarea', icono(icono_, 22), h('div', h('b', t), h('p', `${v.id} · ${v.titulo}${para}`)), boton(bot, () => (location.hash = `#/video/${v.id}/${tab}`), { clase: 'principal' })))
    if (v.propuestas) va('pregunta', T('Elige cómo lo contamos', 'Choose how we tell it'), '', '', T('Verlas', 'See them'))
    else if (v.estado === 'guion' && v.planos > v.hechos && !v.espera) va('camara', T(`Te faltan ${v.planos - v.hechos} planos por grabar`, `${v.planos - v.hechos} shots left to film`), '', 'clips', T('Grabar', 'Film'))
    else if (v.estado === 'listo') va('cohete', T('Listo para publicar', 'Ready to publish'), '', 'publicar', T('Verlo', 'Watch it'))
  }
  const hora = new Date().getHours(), hola = hora < 6 ? T('Trabajando tarde', 'Up late') : hora < 13 ? T('Buenos días', 'Good morning') : hora < 21 ? T('Buenas tardes', 'Good afternoon') : T('Buenas noches', 'Good evening')
  const ideas_ = h('div', { hidden: true }), hueco = h('div', { hidden: true })
  pagina(hoja, cabeza(T('¿Qué hacemos hoy?', 'What are we making today?'), `${hola}, ${estado.perfil.nombre}.`),
    h('div.puertas', PUERTAS().map(([k, t, s, i]) => h('button', { type: 'button', onclick: () => (location.hash = '#/nuevo/' + k) }, icono(i, 28), h('b', t), h('small', s)))),
    hueco, estado.problema && h('div.tarea', icono('aviso', 22), h('div', h('p', estado.problema))),
    estado.ia && !estado.ia.dentro && h('div.tarea', icono('ia', 22), h('div', h('b', T('Conecta la IA', 'Connect the AI')), h('p', T('Entra con tu cuenta de Claude para que edite sola. Sin ella puedes montar a mano.', 'Sign in with your Claude account so it can edit on its own. Without it you can edit by hand.'))), boton(T('Conectar', 'Connect'), sinIA, { clase: 'principal' })),
    tuyo.length > 0 && seccion(T('Te toca a ti', 'Your turn'), h('div.seccion', tuyo.slice(0, 5))), ideas_,
    l.length < 2 && !estado.ocultaEjemplos && ejemplos(),
    l.length ? seccion(T('Tus vídeos', 'Your videos'), h('div.videos', enOrden(l).filter((v) => v.estado !== 'descartado').slice(0, 10).map(tarjeta)), l.length > 10 && h('a', { href: '#/videos' }, T('Verlos todos', 'See them all'))) : '',
    estado.piloto.length ? seccion(T('Lo que hago por mi cuenta', 'What I do on my own'), h('div.fichitas', estado.piloto.map((p) => h('span', p.que)))) : '')
  pide('version').then((x) => { if (x.nueva) hueco.replaceWith(novedad(x.nueva)) }).catch(() => {})
  pide('ideas').then((x) => { const v = x.filter((i) => !i.hecha && !i.no).slice(0, 3); if (v.length) ideas_.replaceWith(seccion(T('Ideas para ti', 'Ideas for you'), h('div.rejilla', v.map((i) => idea(i, x, hoja))), h('a', { href: '#/ideas' }, T('Todas', 'All')))) }).catch(() => {})
}

/** Pone la versión nueva: el programa se cierra, se vuelve a abrir solo y la página se recarga */
async function actualiza(v) {
  if (!(await pregunta(T(`¿Pongo la versión ${v.version}?`, `Install version ${v.version}?`), T('La app se cierra y se vuelve a abrir sola. Tus vídeos no se tocan.', 'The app closes and opens again by itself. Your videos are not touched.'), T('Actualizar', 'Update')))) return
  const d = ventana(T('Actualizando…', 'Updating…'), h('p', T('Un momento. Si se abre otra ventana, es la app de vuelta.', 'One moment. If another window opens, it is the app coming back.')))
  const r = await intenta(() => pide('actualiza', {})); if (!r) return d.cierra()
  if (r.instala) d.querySelector('p').textContent = T('Está bajando las piezas nuevas. Puede tardar unos minutos: lo ves en la ventana que se ha abierto.', 'Downloading new parts. It can take a few minutes: you can follow it in the window that opened.')
  const mira = async () => { const x = await fetch('/api/version').then((q) => q.json()).catch(() => null); x?.version === r.version ? location.reload() : setTimeout(mira, 1200) }
  setTimeout(mira, 2500)
}
const novedad = (v) => h('div.tarea', icono('cohete', 22), h('div', h('b', T(`Hay una versión nueva: ${v.version}`, `New version available: ${v.version}`)), v.novedades.length > 0 && h('p', v.novedades.join(' · '))), boton(T('Actualizar', 'Update'), () => actualiza(v), { clase: 'principal' }))
/** Abre la muestra de un estilo como si fuera un vídeo tuyo */
const abreEjemplo = (id) => intenta(async () => { const r = await pide('ejemplo', { estilo: id }); location.hash = `#/video/${r.id}/editar` })
function ejemplos() {
  const l = ['impacto', 'atlas', 'escaparate', 'charla'].map(estiloDe).filter((e) => e?.video), g = { camara: T('Hablando a cámara', 'Talking to camera'), documental: T('Historia documental', 'Documentary story'), producto: T('Producto y marca', 'Product and brand') }
  return l.length > 0 && seccion(T('¿Vemos antes cómo funciona?', 'Want to see how it works first?'), [h('p.suave-t', T('Abre uno de estos, ya montado, y tócalo todo: textos, planos, estilo, música. No se rompe nada.', "Open one of these, already edited, and play with it all: text, shots, style, music. You can't break anything.")),
    h('div.videos', l.map((e) => { const v = h('video', { src: e.video, poster: e.foto, muted: true, loop: true, playsInline: true, preload: 'none' }); return h('a.video', { href: '#', onclick: (x) => { x.preventDefault(); abreEjemplo(e.id) }, onpointerenter: () => v.play().catch(() => {}), onpointerleave: () => v.pause() }, h('div.foto', v), h('div', h('b', L(e.nombre)), h('small', g[e.grupo] || ''))) }))])
}

// ---------------------------------------------------------------- vídeos
export function videos(hoja) {
  const E = ESTADOS(); let filtro = videos.filtro || ''
  const vista = elige([['', T('Todos', 'All'), 'montar'], ['calendario', T('Calendario', 'Calendar'), 'calendario']], localStorage.vistaVideos || '', (v) => { localStorage.vistaVideos = v; videos(hoja) })
  if (localStorage.vistaVideos === 'calendario') return pagina(hoja, cabeza(T('Vídeos', 'Videos'), null, vista, boton(T('Nuevo', 'New'), () => (location.hash = '#/inicio'), { clase: 'principal', ic: 'mas' })), calendario(() => videos(hoja)))
  const lista = h('div.videos'), busca = h('input', { placeholder: T('Buscar…', 'Search…'), style: { width: '230px' }, oninput: () => pinta() })
  const pinta = () => { const l = enOrden(estado.tablero).filter((v) => (filtro ? v.estado === filtro : v.estado !== 'descartado') && (v.titulo + v.id).toLowerCase().includes(busca.value.toLowerCase())); lista.replaceChildren(...l.map(tarjeta)); vacio.hidden = !!l.length }
  const vacio = h('div.vacio', icono('montar', 40), h('p', T('Aquí no hay nada todavía.', 'Nothing here yet.')), boton(T('Hacer un vídeo', 'Make a video'), () => (location.hash = '#/inicio'), { clase: 'principal', ic: 'mas' }))
  const cuenta = (e) => estado.tablero.filter((v) => v.estado === e).length
  pagina(hoja, cabeza(T('Vídeos', 'Videos'), null, vista, busca, boton(T('Nuevo', 'New'), () => (location.hash = '#/inicio'), { clase: 'principal', ic: 'mas' })),
    elige([['', T('Todos', 'All')], ...Object.entries(E).filter(([k]) => cuenta(k)).map(([k, t]) => [k, `${t} · ${cuenta(k)}`])], filtro, (v) => { filtro = videos.filtro = v; pinta() }), lista, vacio)
  pinta()
}

// ---------------------------------------------------------------- ideas
function idea(i, todas, hoja) {
  const guarda = () => pide('ideas', { ideas: todas })
  return h('article.idea', h('div.fichitas', i.cuando && h('span', new Date(i.cuando + 'T12:00').toLocaleDateString(estado.idioma, { day: 'numeric', month: 'short' })), i.graba === false && h('span', T('Sin grabar', 'No filming')), i.estilo && h('span', L(estiloDe(i.estilo)?.nombre) || i.estilo), i.esfuerzo && h('span', i.esfuerzo), i.dura && h('span', `≈ ${i.dura} s`)), h('div.gancho', '«' + (i.gancho || i.titulo) + '»'), h('p', i.idea || i.titulo), i.por_que && h('p', h('b', T('Por qué: ', 'Why: ')), i.por_que), i.fuente && /^https?:/.test(i.fuente) && h('a', { href: i.fuente, target: '_blank', rel: 'noreferrer', style: { fontSize: '13px' } }, T('De dónde sale', 'Where it comes from')),
    h('div.botones', boton(T('Hacerlo', 'Make it'), () => intenta(async () => { i.hecha = true; await guarda(); estado.semilla = { cuenta: `${i.titulo}. ${i.idea || ''}`.trim(), titulo: i.titulo, gancho: i.gancho, estilo: i.estilo && estiloDe(i.estilo) ? i.estilo : 'auto', ...(i.dura ? { duracion: i.dura } : {}), ...(i.forma ? { forma: i.forma } : {}) }; location.hash = '#/nuevo/' + (i.graba === false ? 'ia' : 'idea') }), { clase: 'principal' }), boton(T('No', 'No'), () => intenta(async () => { i.no = true; await guarda(); hoja && ideas(hoja) }), { clase: 'suave' })))
}
export async function ideas(hoja) {
  const l = await pide('ideas'), vivas = l.filter((i) => !i.hecha && !i.no), que = h('input', { placeholder: T('¿Sobre algo en concreto? (opcional)', 'About something specific? (optional)') })
  const pideIdeas = conIA(async () => { await pide('pide', { tipo: 'ideas', extra: que.value ? `La persona quiere ideas sobre: ${que.value}` : '' }); avisa(T('Buscando ideas. Aparecerán aquí.', "Looking for ideas. They'll show up here.")); ideas(hoja) })
  pagina(hoja, cabeza(T('Ideas', 'Ideas'), T('Salen de tu tema, de lo que se está moviendo y de lo que te ha funcionado.', "They come from your niche, what's moving right now and what has worked for you.")),
    h('div.botones', h('div', { style: { flex: 1 } }, que), boton(trabaja(null, 'ideas') || trabaja(null, 'nicho') ? T('Buscando…', 'Looking…') : T('Dame ideas', 'Give me ideas'), pideIdeas, { clase: 'principal', ic: 'ia', disabled: trabaja(null, 'ideas') || trabaja(null, 'nicho') })),
    vivas.length ? h('div.rejilla', vivas.map((i) => idea(i, l, hoja))) : h('div.vacio', icono('idea', 40), h('p', T('Todavía no hay ideas. Pide unas cuantas.', 'No ideas yet. Ask for a few.'))))
}

// ---------------------------------------------------------------- resultados
export async function resultados(hoja) {
  const r = await pide('numeros').catch(() => ({ filas: [] })), filas = r.filas || r.videos || []
  const capturas = async (fs) => { for (const f of fs) await sube({ nombre: f.name, para: 'captura' }, f); await pide('pide', { tipo: 'numeros' }); avisa(T('Los estoy leyendo.', "I'm reading them.")) }
  const suma = (k) => filas.reduce((a, f) => a + (+f[k] || 0), 0), mejor = [...filas].sort((a, b) => (+b.visitas || 0) - (+a.visitas || 0))
  pagina(hoja, cabeza(T('Resultados', 'Results'), T('Lo que han hecho tus vídeos, y lo que se aprende de ellos.', 'How your videos did, and what they teach.'), estado.conectado && boton(T('Actualizar', 'Refresh'), (e) => intenta(async () => { await pide('numeros', {}); resultados(hoja) }, e.currentTarget), { ic: 'otra' })),
    filas.length ? [h('div.cifras', [[T('Visitas', 'Views'), 'visitas'], [T('Me gusta', 'Likes'), 'me_gusta'], [T('Compartidos', 'Shares'), 'compartidos'], [T('Guardados', 'Saves'), 'guardados'], [T('Seguidores', 'Followers'), 'seguidores']].map(([t, k]) => h('div', h('small', t), h('b', corto(suma(k)))))),
      seccion(T('Vídeo a vídeo', 'Video by video'), h('div', { style: { overflowX: 'auto' } }, h('table', h('thead', h('tr', [T('Vídeo', 'Video'), T('Red', 'Network'), T('Visitas', 'Views'), T('Lo ven entero', 'Watch it all'), T('Compartidos', 'Shares'), T('Guardados', 'Saves')].map((t) => h('th', t)))), h('tbody', mejor.slice(0, 60).map((f) => h('tr', h('td', h('a', { href: '#/video/' + f.video }, videoDe(f.video)?.titulo || f.video)), h('td', REDES[f.red] || f.red), h('td', corto(+f.visitas || 0)), h('td', f.entero_pct ? n1(f.entero_pct, 0) + ' %' : '—'), h('td', corto(+f.compartidos || 0)), h('td', corto(+f.guardados || 0))))))))]
      : h('div.vacio', icono('numeros', 40), h('p', T('Cuando publiques, aquí verás qué funciona.', "Once you publish, you'll see here what works."))),
    h('div.dos', h('div.caja', h('h3', T('Pasa capturas y yo leo los números', 'Drop screenshots and I read the numbers')), suelta(T('Capturas de tus estadísticas', 'Screenshots of your stats'), (fs) => (estado.ia?.dentro ? intenta(() => capturas(fs)) : sinIA()), { acepta: 'image/*', ic: 'fotos' })),
      h('div.caja', h('h3', T('O que se recojan solos', 'Or collect them automatically')), h('p.suave-t', estado.conectado ? T('Tus redes están conectadas: se recogen cada tres horas.', 'Your accounts are connected: collected every three hours.') : T('Conecta tus redes en Ajustes y también podrás publicar y programar desde aquí.', 'Connect your accounts in Settings and you can also publish and schedule from here.')), !estado.conectado && boton(T('Conectar redes', 'Connect accounts'), () => (location.hash = '#/ajustes'), { ic: 'enlace' }))))
}

// ---------------------------------------------------------------- el canal
export async function marca(hoja) {
  const k = await pide('conocimiento'), p = estado.perfil
  const guarda = (d) => intenta(async () => { estado.perfil = await pide('perfil', d); avisa(T('Guardado', 'Saved')) })
  const txt = (c, t, filas = 2) => campo(t, h('textarea', { rows: filas, value: p[c] || '', onchange: (e) => guarda({ [c]: e.target.value }) }))
  const m = { ...estado.marca, colores: [] }, caja = h('div'), pintaMarca = () => caja.replaceChildren(marcaDe(m, () => { pintaMarca(); if (m.color) intenta(async () => { estado.marca = await pide('marca', { color: m.color, color2: m.color2 || '' }) }) }))
  pintaMarca()
  const saber = (n, t, sub, vacio) => { const a = h('textarea', { rows: 7, value: k[n] || '', placeholder: vacio, onchange: () => intenta(async () => { await pide('conocimiento', { nombre: n, texto: a.value }); avisa(T('Guardado', 'Saved')) }) }); return h('div.caja', h('div', h('h3', t), h('small', sub)), a) }
  pagina(hoja, cabeza(T('Tu canal', 'Your channel'), T('Todo lo que sé de ti. Cuanto mejor esté esto, mejores salen los vídeos.', 'Everything I know about you. The better this is, the better your videos.'), boton(T('Repasar las preguntas', 'Go over the questions'), () => (location.hash = '#/bienvenida'), { ic: 'lista' })),
    seccion(T('Quién eres', 'Who you are'), h('div.dos', txt('que', T('De qué hablas', 'What you talk about')), txt('publico', T('Para quién', 'Who for')), txt('nunca', T('Lo que no puede salir nunca', 'What must never appear')), txt('gustan', T('Cuentas y vídeos que te gustan', 'Accounts and videos you like')))),
    seccion(T('Tu marca', 'Your brand'), caja),
    seccion(T('Tus estilos', 'Your styles'), galeria(null, (id) => estilo(id, hoja), {}), boton(T('Aprender uno de un vídeo', 'Learn one from a video'), () => (location.hash = '#/nuevo/copia'), { ic: 'ia' })),
    seccion(T('Lo que voy aprendiendo', "What I'm learning"), h('div.tres', saber('gustos', T('Tus gustos', 'Your taste'), T('Se apuntan solos cuando me corriges', 'Noted down when you correct me'), T('Nada de emojis. Los títulos, siempre arriba.', 'No emojis. Titles always on top.')), saber('aprendido', T('Lo que dicen los números', 'What the numbers say'), T('Se escribe con tus resultados', 'Written from your results'), ''), saber('nicho', T('Tu tema', 'Your niche'), T('Qué funciona y qué está muy visto', "What works and what's overdone"), '')),
      boton(T('Estudiar mi tema', 'Study my niche'), conIA(async () => { await pide('pide', { tipo: 'nicho' }); avisa(T('Me pongo a ello', 'On it')) }), { ic: 'ia' })))
}
function estilo(id, hoja) {
  const e = estiloDe(id), nombre = h('input', { placeholder: T('Nombre de tu estilo', 'Name of your style') }), pal = structuredClone(Object.values(e.paletas)[0] || {})
  const cols = h('div.botones', ['fondo', 'tinta', 'acento', 'acento2'].map((k) => campo({ fondo: T('Fondo', 'Background'), tinta: T('Letra', 'Text'), acento: T('Destaca', 'Accent'), acento2: T('Segundo', 'Second') }[k], h('input', { type: 'color', value: pal[k] || '#ffffff', style: { width: '64px', height: '42px', padding: '3px' }, onchange: (x) => (pal[k] = x.target.value) }))))
  const d = ventana(L(e.nombre), h('div.dos', e.video ? h('video', { src: e.video, autoplay: true, loop: true, controls: true, playsInline: true, style: { maxHeight: '58vh', borderRadius: '14px' } }) : h('p', L(e.lema)), h('div.seccion', h('p', L(e.lema)), e.video && e.ejemplo && boton(T('Abrir este vídeo en el editor', 'Open this video in the editor'), () => { d.cierra(); abreEjemplo(id) }, { ic: 'montar', titulo: T('Para ver cómo está hecho y tocarlo', "To see how it's made and play with it") }), h('h3', T('Hazlo tuyo', 'Make it yours')), h('small', T('Los mismos movimientos, con tus colores. Se guarda en tu galería.', 'Same motion, your colours. Saved to your gallery.')), nombre, cols, boton(T('Guardar como mío', 'Save as mine'), (x) => intenta(async () => { estado.estilos = (await pide('estilopropio', { nombre: nombre.value, parte_de: id, paletas: { mia: pal } })).estilos; d.cierra(); avisa(T('Ya está en tu galería', "It's in your gallery")); marca(hoja) }, x.currentTarget), { clase: 'principal' }))))
}

// ---------------------------------------------------------------- ajustes
export async function ajustes(hoja) {
  const o = await pide('ordenador'), p = estado.perfil
  const pon = (d, dicho) => intenta(async () => { const r = await pide('ordenador', d); avisa(dicho || T('Guardado', 'Saved')); return r })
  const perfil = (d) => intenta(async () => { estado.perfil = await pide('perfil', d); avisa(T('Guardado', 'Saved')) })
  const si = (t, k, sub) => h('label.si-no', h('input', { type: 'checkbox', checked: p[k], onchange: (e) => perfil({ [k]: e.target.checked }) }), h('span', t, sub && h('small', { style: { display: 'block' } }, sub)))
  const clave = (k, t, url, sub) => { const i = h('input', { type: 'password', placeholder: o.claves[k] ? T('Puesta. Escribe otra para cambiarla', 'Set. Type another to change it') : T('Pega aquí la clave', 'Paste the key here'), autocomplete: 'off' }); return campo(t, h('div.botones', h('div', { style: { flex: 1 } }, i), boton(T('Guardar', 'Save'), (e) => intenta(async () => { const r = await pide('ordenador', { [k]: i.value }); i.value = ''; avisa(r.cuentas ? T(`Conectado: ${Object.keys(r.cuentas).map((x) => REDES[x] || x).join(', ') || 'sin cuentas todavía'}`, `Connected: ${Object.keys(r.cuentas).map((x) => REDES[x] || x).join(', ') || 'no accounts yet'}`) : T('Guardada', 'Saved')); ajustes(hoja) }, e.currentTarget))), h('span', sub, ' ', h('a', { href: url, target: '_blank', rel: 'noreferrer' }, T('Conseguirla', 'Get one')))) }
  pagina(hoja, cabeza(T('Ajustes', 'Settings')),
    seccion(T('La app', 'The app'), h('div.caja', campo(T('Idioma', 'Language'), elige([['es', 'Español'], ['en', 'English']], estado.idioma, (v) => intenta(async () => { await pide('ordenador', { idioma: v }); location.reload() }))),
      campo(T('Modelo de IA', 'AI model'), elige([['', T('El de tu plan', "Your plan's default")], ['opus', T('Opus: el que mejor edita', 'Opus: best editor')], ['sonnet', T('Sonnet: más rápido', 'Sonnet: faster')], ['haiku', T('Haiku: el que menos gasta', 'Haiku: lightest')]], o.modelo, (v) => pon({ modelo: v }))),
      h('label.si-no', h('input', { type: 'checkbox', checked: o.espectador, onchange: (e) => pon({ espectador: e.target.checked }) }), h('span', T('Que cada vídeo lo vea alguien que no sabe nada', 'Have someone who knows nothing watch every video'), h('small', { style: { display: 'block' } }, T('Otro Claude lo ve sin saber de qué va y cuenta lo que ha entendido. Si no se entiende, la IA lo arregla antes de dártelo. Gasta muy poco.', "A second Claude watches it cold and says what it understood. If it isn't clear, the AI fixes it before handing it over. It uses very little.")))),
      h('label.si-no', h('input', { type: 'checkbox', checked: o.arranque, onchange: (e) => pon({ arranque: e.target.checked }) }), T('Abrirla al encender el ordenador', 'Open it when the computer starts')),
      window.Notification && (Notification.permission === 'granted' ? h('p.suave-t', T('Te aviso cuando algo acaba y no lo estás mirando.', "I'll let you know when something finishes while you're away.")) : Notification.permission === 'denied' ? h('p.suave-t', T('Los avisos están bloqueados en el navegador: se cambian en el candado de la barra de direcciones.', 'Notifications are blocked in the browser: change it from the padlock in the address bar.')) : h('div.botones', boton(T('Avisarme cuando algo acabe', 'Notify me when something finishes'), async () => { await Notification.requestPermission(); ajustes(hoja) }, { ic: 'campana' }))))),
    seccion(T('Lo que hago por mi cuenta', 'What I do on my own'), h('div.caja', si(T('Enseñarte tres maneras de contarlo antes de montar', 'Show you three ways to tell it before editing'), 'auto.preguntar'), si(T('Montar un vídeo en cuanto tenga todos sus clips', 'Edit a video as soon as it has all its clips'), 'auto.montar'), si(T('Traerte ideas cada semana', 'Bring you ideas every week'), 'auto.ideas'), si(T('Recoger tus estadísticas', 'Collect your stats'), 'auto.numeros', T('Con las redes conectadas', 'With your accounts connected')), si(T('Guardar una copia en GitHub', 'Back up to GitHub'), 'auto.copia', T('Guiones, montajes y números; los vídeos no', 'Scripts, edits and numbers; not the videos')),
      p['auto.copia'] && campo(T('Repositorio privado para la copia', 'Private repository for the backup'), h('input', { value: o.copia, placeholder: 'https://github.com/usuario/mi-canal', onchange: (e) => pon({ copia: e.target.value }) })))),
    seccion(T('Redes', 'Accounts'), h('div.caja', clave('zernio', 'Zernio', 'https://zernio.com', T('Publica, programa y recoge estadísticas de todas tus redes desde aquí. Sin ella puedes publicar a mano.', 'Publish, schedule and collect stats for all your accounts from here. Without it you can publish by hand.')))),
    seccion(T('Imágenes libres', 'Free footage'), h('div.caja', h('p.suave-t', T('Openverse y Wikimedia Commons funcionan sin clave. Con estas dos, gratis, hay mucho más vídeo.', 'Openverse and Wikimedia Commons work without a key. These two, free, add a lot more video.')), clave('pexels', 'Pexels', 'https://www.pexels.com/api/', ''), clave('pixabay', 'Pixabay', 'https://pixabay.com/api/docs/', ''))),
    seccion(T('Este ordenador', 'This computer'), h('div.caja', ordenador(), h('div.botones', boton(T('Abrir la carpeta del canal', 'Open the channel folder'), () => intenta(() => pide('abrir', { ruta: '.' })), { ic: 'carpeta' }), h('small', o.carpeta)),
      h('div.botones', boton(T('Liberar espacio', 'Free up space'), (e) => intenta(async () => { const r = await pide('libera', { papelera: true }); avisa(T(`Liberados ${pesa(r.bytes)}`, `Freed ${pesa(r.bytes)}`)); ajustes(hoja) }, e.currentTarget), { ic: 'escoba' }), h('small', T(`Lo intermedio ocupa ${pesa(o.ocupa.cache)} y la papelera ${pesa(o.ocupa.papelera)}. Quedan ${pesa(o.ocupa.libre)} libres. No se pierde nada tuyo.`, `Working files take ${pesa(o.ocupa.cache)} and the bin ${pesa(o.ocupa.papelera)}. ${pesa(o.ocupa.libre)} free. Nothing of yours is lost.`))))),
    h('div.botones', h('small', `${estado.producto.nombre} ${estado.producto.version}`), estado.producto.repo && boton(T('Buscar una versión nueva', 'Check for a new version'), (e) => intenta(async () => { const x = await pide('version?ya=1'); x.nueva ? actualiza(x.nueva) : avisa(T('Tienes la última', "You're up to date")) }, e.currentTarget), { clase: 'suave' })))
}
export { pregunta, cuando, $ }
