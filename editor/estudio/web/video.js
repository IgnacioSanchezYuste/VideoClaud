// La página de un vídeo: guion, clips, editar y publicar
import { sale, clave, publica } from '/web/calendario.js'
import { $, T, L, h, icono, boton, pide, sube, avisa, intenta, estado, elige, campo, ventana, pregunta, suelta, soloDeImagen, estiloDe, trabaja, seg, dura, n1, cuando, REDES, ESTADOS, GRUPOS, fotoFigura, desdeElMovil } from '/web/comun.js'
import { OBJETIVOS, RITMOS, sinIA } from '/web/asistente.js'
import { Editor } from '/web/editor.js'
import { buscaLibre } from '/web/elegir.js'
import { graba } from '/web/grabadora.js'
import { tarjeta } from '/web/paginas.js'

let turno = 0, ed = null, d = null, pest = '', hoja = null, nodo = null, sacando = null
const PEST = () => d?.tipo === 'largo' ? [['clips', T('Cortos', 'Shorts')], ['editar', T('Entero', 'Whole')], ...(d.montaje ? [['publicar', T('Publicar', 'Publish')]] : [])] : [['guion', T('Guion', 'Script')], ['clips', T('Clips', 'Clips')], ['editar', T('Editar', 'Edit')], ['publicar', T('Publicar', 'Publish')]]
export const contexto = () => d && { id: d.id, donde: pest === 'editar' && ed?.vista ? ed.donde() : '' }
export function cierraVideo() { turno++; ed?.cierra(); ed = d = null; pest = '' }
const ia = (tipo, extra = '', dicho) => (estado.ia?.dentro ? intenta(() => pide('pide', { tipo, video: d.id, extra, dicho })) : sinIA())
const repite = () => d && location.hash.includes('/' + d.id) && abreVideo(hoja, d.id, pest)

export async function abreVideo(caja, id, p) {
  hoja = caja
  if (d?.id === id && ed && p === 'editar' && pest === 'editar') return
  const mio = ++turno; let nuevo
  try { nuevo = await pide('video/' + id) } catch (e) { if (mio === turno) caja.replaceChildren(h('div.pagina', h('h1', e.message), h('a', { href: '#/videos' }, T('Ver todos', 'See all')))); return }
  if (mio !== turno) return
  ed?.cierra(); ed = null; d = nuevo
  const pide3 = d.propuestas.length && !d.encargo.propuesta && !trabaja(id, 'direcciones')
  pest = PEST().some(([k]) => k === p) ? p : pide3 ? 'guion' : d.tipo === 'largo' && !d.montaje ? 'clips' : ['listo', 'programado', 'publicado'].includes(d.estado) ? 'publicar' : d.montaje || (d.clips.length && trabaja(id)) ? 'editar' : d.clips.length && !d.guion.planos?.length ? 'clips' : 'guion'
  const titulo = h('input', { value: d.titulo, 'aria-label': T('Título', 'Title'), onchange: () => intenta(() => pide('ficha/' + id, { titulo: titulo.value })) })
  const cuerpo = h('div.cuerpo' + (pest === 'editar' && d.montaje ? '.lleno' : '')); caja.replaceChildren(nodo = h('div.vid', h('header', h('a.redondo', { href: '#/videos', title: T('Todos los vídeos', 'All videos'), style: { display: 'grid', placeItems: 'center' } }, icono('atras')), titulo, h('nav.pestanas', PEST().map(([k, t]) => h('button' + (pest === k ? '.si' : ''), { type: 'button', onclick: () => (location.hash = `#/video/${id}/${k}`) }, t))), h('div.acciones.botones'), boton('', mas, { ic: 'ellipsis', titulo: T('Más', 'More'), clase: 'suave redondo' })), cuerpo))
  acciones()
  await { guion, clips, editar, publicar }[pest](cuerpo)
}
const haciendolo = (...que) => estado.cola.trabajos.some((t) => t.video === d?.id && que.includes(t.hace))
function acciones() {
  const c = nodo && $('.acciones', nodo); if (!c || !d) return
  const anda = haciendolo('entregar', 'montar')
  c.replaceChildren(...(pest === 'editar' && d.montaje ? [d.al_dia ? boton(T('Publicar', 'Publish'), () => (location.hash = `#/video/${d.id}/publicar`), { clase: 'principal', ic: 'cohete' }) : boton(anda ? T('Haciéndolo…', 'Rendering…') : T('Hacer el vídeo', 'Render it'), () => intenta(async () => { await pide('final/' + d.id, { formatos: [] }); avisa(T('En marcha. Puedes seguir con otra cosa.', 'Rendering. Feel free to do something else.')) }), { clase: 'principal', ic: 'montar', disabled: anda })] : []))
}
function mas() {
  const op = (t, sub, ic, f) => h('div.tarea', { style: { cursor: 'pointer' }, onclick: () => { v.cierra(); f() } }, icono(ic, 20), h('div', h('b', t), h('p', sub)))
  const hermano = (que, extra = {}) => intenta(async () => { const r = await pide('hermano/' + d.id, { que, titulo: `${d.titulo} · ${que}`, ...extra }); location.hash = '#/video/' + r.id })
  const v = ventana(d.titulo, op(T('Duplicarlo', 'Duplicate it'), T('Para probar otra cosa sin tocar este', 'Try something else without touching this one'), 'copiar', () => hermano(T('copia', 'copy'))),
    d.montaje && op(T('Hacer otro como este', 'Make another like this'), T('El mismo estilo, arranque, música y cierre, con otra historia', 'Same style, opening, music and ending, with a new story'), 'otra', otroIgual),
    d.montaje && op(T('Probar otros principios', 'Try other openings'), T('Tres versiones que solo cambian los primeros segundos', 'Three versions that only change the first seconds'), 'capas', () => ia('ganchos')),
    d.montaje && op(T('Llevarlo a otro idioma', 'Take it to another language'), T('Subtítulos y textos traducidos, o doblado con voz de IA', 'Translated captions and text, or dubbed with an AI voice'), 'idiomas', traducir),
    d.montaje && op(T('Abrirlo en Premiere, DaVinci o Final Cut', 'Open it in Premiere, DaVinci or Final Cut'), T('Una carpeta con los planos, los gráficos con transparencia, el sonido por pistas y la línea de tiempo', 'A folder with the shots, graphics with transparency, separate audio tracks and the timeline'), 'caja', () => intenta(async () => { await pide('paquete/' + d.id, {}); avisa(T('Lo estoy preparando', 'Preparing it')) })),
    op(T('Abrir su carpeta', 'Open its folder'), T('Con los clips y todo lo demás', 'With the clips and everything else'), 'carpeta', () => intenta(() => pide('abrir', { ruta: 'videos/' + d.carpeta }))),
    d.hermanos.length > 0 && h('div.botones', h('small', T('Sus otras versiones:', 'Its other versions:')), d.hermanos.map((x) => h('a', { href: '#/video/' + x, onclick: () => v.cierra() }, x))),
    !d.espera && ['idea', 'guion', 'grabado'].includes(d.estado) && op(T('Dejarlo en espera', 'Put it on hold'), T('Si aún no se puede grabar: hasta que llegue algo, pase algo o pare de llover', "If you can't film it yet: until something arrives, happens or the rain stops"), 'reloj', () => { const x = h('input', { placeholder: T('que llegue la pieza nueva', 'the new part arrives') }), v = ventana(T('¿A qué hay que esperar?', 'What are you waiting for?'), x, h('div.botones', boton(T('Dejarlo en espera', 'Put it on hold'), () => { if (x.value.trim()) { v.cierra(); espera_(x.value) } }, { clase: 'principal' }))); x.focus() }),
    op(T('Descartarlo', 'Drop it'), T('Sale de la lista, pero no se borra', 'Leaves the list, but is not deleted'), 'bandera', () => intenta(async () => { await pide('ficha/' + d.id, { estado: 'descartado' }); location.hash = '#/videos' })),
    op(T('Tirarlo a la papelera', 'Move to the bin'), T('Con sus clips. Se puede recuperar hasta que la vacíes.', 'With its clips. You can get it back until you empty it.'), 'basura', async () => { if (await pregunta(T('¿A la papelera?', 'Move to the bin?'), d.titulo, T('Tirarlo', 'Bin it'))) intenta(async () => { await pide('borra/' + d.id, {}); location.hash = '#/videos' }) }))
}
const espera_ = (x) => intenta(async () => { await pide('ficha/' + d.id, { espera: x }); repite() })
/** El mismo formato con otra historia: la entrevista empieza ya con este de modelo */
function otroIgual() { estado.semilla = { serie: d.id, formato: d.montaje?.formato || d.encargo.formato, duracion: d.revision?.dura ? Math.round(d.revision.dura) : d.encargo.duracion, objetivo: d.encargo.objetivo }; location.hash = `#/nuevo/${d.tipo === 'ia' ? 'ia' : 'clips'}` }
function traducir() {
  let a = estado.perfil.idioma === 'en' ? 'español' : 'inglés', como = 'subtitulos'
  const v = ventana(T('¿A qué idioma?', 'Which language?'), elige([['inglés', T('Inglés', 'English')], ['español', T('Español', 'Spanish')], ['portugués', T('Portugués', 'Portuguese')], ['francés', T('Francés', 'French')], ['italiano', T('Italiano', 'Italian')], ['alemán', T('Alemán', 'German')]], a, (x) => (a = x)), elige([['subtitulos', T('Con mi voz y subtítulos', 'My voice with captions'), 'subs', T('Se me oye a mí', 'You hear me')], ['doblado', T('Doblado con voz de IA', 'Dubbed with an AI voice'), 'micro', T('Español, inglés, portugués y francés', 'Spanish, English, Portuguese and French')]], como, (x) => (como = x), { clase: 'tarjetas' }), h('p.suave-t', T('Sale como un vídeo nuevo. Este no se toca.', "It comes out as a new video. This one isn't touched.")), h('div.botones', boton(T('Traducir', 'Translate'), () => { v.cierra(); ia('traducir', `al ${a}, ${como === 'doblado' ? 'doblado con voz de IA' : 'con su voz de siempre y los subtítulos y los textos traducidos'}.`) }, { clase: 'principal', ic: 'idiomas' })))
}

/** Lo que llega del servidor mientras se mira un vídeo */
export function llega(tipo, x) {
  if (!d) return
  if (tipo === 'preguntas') return
  if (tipo === 'clip') return x.video === d.id && mirando(x)
  if (tipo === 'montaje' && x.video === d.id) { if (ed) return ed.llega(x); if (pest === 'editar') return repite(); if (!d.montaje) { d.montaje = {}; avisa(T('Ya hay un primer montaje', 'The first cut is ready'), { accion: T('Verlo', 'See it'), hacer: () => (location.hash = `#/video/${x.video}/editar`) }) } return }
  if (tipo === 'dibujo' && (!x.video || x.video === d.id)) return ed?.trae()  // han cambiado una animación hecha a medida: se ve al momento
  if (tipo === 'hecho' && x.video === d.id) { pide('video/' + d.id).then((n) => { if (!d || d.id !== n.id) return; if (ed) { d = n; ed.d = n; ed.notas = n.notas; if (ed.solapa === 'notas') ed.pintaLado(); ed.pinta(); acciones(); if (n.propuestas.length && !n.encargo.propuesta && x.tipo === 'direcciones') avisa(T('Tienes tres maneras de contarlo', 'You have three ways to tell it'), { accion: T('Elegir', 'Choose'), hacer: () => (location.hash = `#/video/${n.id}/guion`) }); else if (n.al_dia && x.tipo !== 'notas') avisa(T('El vídeo está hecho', 'Your video is ready'), { accion: T('Verlo', 'Watch it'), hacer: () => (location.hash = `#/video/${n.id}/publicar`) }) } else if (n.propuestas.length && !n.encargo.propuesta) abreVideo(hoja, n.id, 'guion'); else if (!document.activeElement?.closest?.('.cuerpo textarea')) repite() }).catch(() => {}); return }
  if (tipo === 'tablero' && !ed) cortos()
  if (tipo === 'tablero' && x.videos?.includes(d.id)) { if (ed) pide('video/' + d.id).then((n) => { if (ed && d?.id === n.id) { d = n; ed.d = n; acciones() } }).catch(() => {}); else if (!document.activeElement?.closest?.('.cuerpo textarea, .cuerpo input') && !$('.subida', nodo) && !$('dialog[open], .graba')) repite() }
}
addEventListener('vc:cola', () => { acciones(); cortos() })
/** Cada clip que llega se mira y se escucha solo; aquí se cuenta en su ficha, y al acabar sale lo que ha visto */
function mirando(x) {
  if (pest !== 'clips' || !nodo) return
  const t = { mira: T('mirándolo…', 'watching…'), escucha: T('escuchándolo…', 'listening…'), analiza: T('buscando lo mejor…', 'finding the best bits…') }[x.paso], q = x.clip && $(`.clip-g[data-clip="${CSS.escape(x.clip)}"] small`, nodo)
  if (t && q) q.textContent = t
  if (x.paso === 'junta') { const c = $('.juntos', nodo); if (c && !c.childElementCount) c.append(h('div.tarea', icono('ia', 20), h('div', h('p', T('Viendo si algo se grabó a la vez y quién habla…', "Checking what was recorded at once and who's talking…"))))) }
  clearTimeout(mirando.r)
  if (!x.paso) mirando.r = setTimeout(() => { if (pest === 'clips' && !document.activeElement?.closest?.('.cuerpo input, .cuerpo textarea') && !$('.subida', nodo) && !$('dialog[open], .graba')) repite() }, 600)
}

// ---------------------------------------------------------------- guion: tres maneras de contarlo y qué grabar
function guion(c) {
  const g = d.guion, col = h('div.columna'); c.append(col)
  const pensando = trabaja(d.id, 'direcciones') || trabaja(d.id, 'guion')
  if (d.propuestas.length && !d.encargo.propuesta) { hoja.scrollTop = 0; return direcciones(col) }
  const brief = h('div.fichitas', { style: { cursor: 'pointer' }, onclick: encargo, title: T('Cambiar lo que pediste', 'Change your brief') }, [d.encargo.formato, d.encargo.duracion && `≈ ${d.encargo.duracion} s`, d.encargo.estilo && (d.encargo.estilo === 'auto' ? T('Estilo: elige la IA', 'Style: AI chooses') : L(estiloDe(d.encargo.estilo)?.nombre)), OBJETIVOS().find((x) => x[0] === d.encargo.objetivo)?.[1] || d.encargo.objetivo, RITMOS()[d.encargo.ritmo] || d.encargo.ritmo, d.encargo.cta].filter(Boolean).map((x) => h('span', x)), h('span', icono('lapiz', 11)))
  if (d.encargo.cuenta) col.append(h('div.seccion', { style: { gap: '8px' } }, h('p', { style: { fontSize: '18px' } }, d.encargo.cuenta), brief)); else col.append(h('div.tarea', icono('nota', 20), h('div', h('b', T('Cuéntame qué quieres', 'Tell me what you want')), h('p', T('De qué va, para quién, qué no puede faltar. Con eso acierto a la primera.', 'What it is about, who it is for, what must be in it. That is how I get it right first time.'))), boton(T('Contarlo', 'Tell me'), encargo, { clase: 'principal' })))
  if (d.encargo.propuesta) col.append(h('div.tarea', icono('bandera', 20), h('div', h('b', d.encargo.propuesta.titulo), h('p', '«' + (d.encargo.propuesta.gancho || '') + '»')), boton(T('Ver las otras', 'See the others'), () => intenta(async () => { await pide('ficha/' + d.id, { encargo: { propuesta: '' } }); repite() }), { clase: 'suave' })))
  if (pensando) return col.append(espera(T('Pensando cómo contarlo', 'Working out how to tell it'), T('Miro lo que has dado, busco qué funciona y te lo enseño aquí en unos minutos.', "I'm going through your material and what works. You'll see it here in a few minutes.")))
  if (!g.planos?.length) {
    const op = (t, s, ic, f, si = true) => si && h('button', { type: 'button', onclick: f }, icono(ic, 26), h('b', t), h('small', s))
    return col.append(h('div.puertas', { style: { gridTemplateColumns: 'repeat(auto-fit,minmax(200px,1fr))' } }, op(T('Tres maneras de contarlo', 'Three ways to tell it'), T('Eliges una y la monto', 'Pick one and I edit it'), 'lista', () => ia('direcciones')), op(T('Un guion con planos', 'A script with shots'), T('Lo que decir y lo que grabar', 'What to say and what to film'), 'lapiz', () => ia('guion')), op(T('Escribirlo yo', "I'll write it"), T('Plano a plano', 'Shot by shot'), 'texto', () => guarda({ planos: [{ ve: '', dice: '', tipo: 'hablando' }] })), op(T('Montar lo que hay', 'Edit what I have'), T('Sin guion', 'No script'), 'tijeras', () => ia(d.tipo === 'ia' ? 'ia' : 'editar'), d.clips.length > 0 || d.tipo === 'ia')))
  }
  if (d.espera) col.append(h('div.tarea', icono('reloj', 20), h('div', h('b', T('En espera hasta: ', 'On hold until: ') + d.espera), h('p', T('Mientras tanto no te lo pido.', "I won't ask you for it until then."))), boton(T('Ya se puede', "It's ready"), () => espera_(''), { clase: 'principal' })))
  const txt = (o, k, marca, clase) => h('textarea' + clase, { rows: 1, value: o[k] || '', placeholder: marca, onchange: (e) => { o[k] = e.target.value; guarda(g, false) } })
  const hechos = (n) => d.clips.filter((x) => x.plano === n)
  const faltan = g.planos.filter((p, i) => p.tipo !== 'dibujo' && !hechos(i + 1).length).length
  col.append(h('div.plano-g', { style: { gridTemplateColumns: '1fr' } }, h('div', h('small', T('Las primeras palabras', 'The first words')), txt(g, 'gancho', T('Lo que hace que no pasen de largo', 'What stops them scrolling'), '.dice'))),
    (g.donde || g.necesita) && h('div.botones', g.donde && h('div.fichitas', h('span', T('Dónde: ', 'Where: ') + g.donde)), g.necesita && h('div.fichitas', h('span', T('Necesitas: ', 'You need: ') + [].concat(g.necesita).join(', ')))),
    g.ojo && h('div.tarea', icono('aviso', 20), h('div', h('p', g.ojo))),
    h('div.seccion', g.planos.map((p, i) => { const ya = hechos(i + 1); return h('div.plano-g' + (ya.length ? '.hecho' : ''), h('div.num', ya.length ? icono('bien', 22) : String(i + 1)), h('div', txt(p, 'dice', T('Lo que dices', 'What you say'), '.dice'), txt(p, 've', T('Lo que se ve', 'What we see'), ''), p.consejo && h('small', { style: { padding: '0 9px', display: 'block' } }, p.consejo), ya.length > 0 && h('div.fichitas', { style: { padding: '6px 9px' } }, ya.map((x) => h('span', x.nombre)))),
      h('div.acciones', p.tipo === 'dibujo' ? h('small.suave-t', T('Lo dibujo yo', "I'll draw it")) : [boton(T('Grabar', 'Record'), () => graba({ video: d.id, plano: i + 1, texto: p.dice, modo: /pantalla|screen/i.test(p.tipo + p.ve) ? 'pantalla' : 'camara' }, repite), { ic: 'camara', clase: ya.length ? '' : 'principal' }), boton(T('Subir', 'Upload'), () => archivos((fs) => mete(fs, i + 1)), { ic: 'sube', clase: 'suave' })], boton('', () => { g.planos.splice(i, 1); guarda(g) }, { ic: 'basura', titulo: T('Quitar', 'Remove'), clase: 'suave' }))) })),
    h('div.botones', boton(T('Otro plano', 'Another shot'), () => { g.planos.push({ ve: '', dice: '' }); guarda(g) }, { ic: 'mas' }), boton(T('Grabar con el móvil', 'Film with my phone'), movil, { ic: 'movil' }), boton(T('Cambiar el guion', 'Change the script'), () => escribeIA('guion', T('¿Qué le cambio?', 'What should I change?'), T('Más corto, otro principio, más gracioso…', 'Shorter, another opening, funnier…')), { ic: 'ia' }), h('span', { style: { flex: 1 } }), d.clips.length > 0 && boton(faltan ? T('Montar con lo que hay', 'Edit with what I have') : T('Montarlo', 'Edit it'), () => ia('editar'), { clase: 'principal', ic: 'montar', disabled: trabaja(d.id, 'editar') })))
}
async function guarda(g, ve = true) { d.guion = g; await intenta(() => pide('guion/' + d.id, { guion: g })); if (ve) repite() }
const espera = (t, s) => h('div.vacio', icono('ia', 40), h('h2', t), h('p', s))
function escribeIA(tipo, t, marca) { const x = h('textarea', { rows: 3, placeholder: marca }); const v = ventana(t, x, h('div.botones', boton(T('Hazlo', 'Do it'), () => { v.cierra(); ia(tipo, x.value) }, { clase: 'principal' }))); x.focus() }
function direcciones(col) {
  const g = GRUPOS()
  col.style.maxWidth = '1160px'
  col.append(h('header', h('h1', T('¿Cómo lo contamos?', 'How shall we tell it?')), h('p.suave-t', { style: { marginTop: '8px' } }, T('Tres maneras distintas con lo que tienes. Elige una y me pongo.', 'Three different ways with what you have. Pick one and I start.'))),
    h('div.direcciones', d.propuestas.map((p) => { const e = estiloDe(p.estilo); return h('article.direccion', h('div.muestra', e?.video ? h('video', { src: e.video, poster: e.foto, muted: true, loop: true, autoplay: true, playsInline: true }) : e?.foto ? h('img', { src: e.foto, alt: '' }) : null), h('div', h('div.fichitas', e && h('span', L(e.nombre)), e && h('span', g[e.grupo] || e.grupo), p.dura && h('span', `≈ ${p.dura} s`)), h('h2', p.titulo), h('div.gancho', '«' + p.gancho + '»'), h('p', p.idea), p.estructura?.length > 0 && h('ol', p.estructura.map((x) => h('li', x))), p.por_que && h('small', p.por_que),
      boton(T('Esta', 'This one'), () => intenta(async () => { await pide('ficha/' + d.id, { encargo: { propuesta: p, ...(p.estilo ? { estilo: p.estilo } : {}), ...(p.paleta ? { paleta: p.paleta } : {}) } }); await pide('pide', { tipo: d.tipo === 'ia' ? 'ia' : d.clips.length ? 'editar' : 'guion', video: d.id, extra: '', dicho: T(`Vamos con «${p.titulo}»`, `Let's go with “${p.titulo}”`) }); location.hash = `#/video/${d.id}/${d.clips.length || d.tipo === 'ia' ? 'editar' : 'guion'}`; repite() }), { clase: 'principal grande' }))) })),
    h('div.botones', boton(T('Otras tres', 'Three more'), () => escribeIA('direcciones', T('¿Por dónde tiran?', 'Which direction?'), T('Más atrevidas, más cortas, con humor… (o nada)', 'Bolder, shorter, funnier… (or nothing)')), { ic: 'otra' }), boton(T('Mejor decide tú', 'You decide'), () => intenta(async () => { await pide('ficha/' + d.id, { encargo: { propuesta: { ...d.propuestas[0], titulo: d.propuestas[0].titulo } } }); await ia(d.tipo === 'ia' ? 'ia' : 'editar', 'Quiere que elijas tú: coge la propuesta que mejor vaya a funcionar.'); location.hash = `#/video/${d.id}/editar` }), { clase: 'suave', ic: 'ia' })))
}
function encargo() {
  const e = { ...d.encargo }, t = (k, n, filas) => campo(n, h('textarea', { rows: filas || 1, value: e[k] || '', oninput: (x) => (e[k] = x.target.value) }))
  const v = ventana(T('Lo que has pedido', 'Your brief'), t('cuenta', T('De qué va', 'What it is about'), 3), h('div.dos', campo(T('Duración (s)', 'Length (s)'), h('input', { type: 'number', value: e.duracion || '', oninput: (x) => (e.duracion = +x.target.value) })), campo(T('Formato', 'Format'), elige(Object.keys(estado.formatos).map((f) => [f, f]), e.formato, (x) => (e.formato = x))), t('cta', T('Al final se pide', 'Ask at the end')), campo(T('Ritmo', 'Pace'), elige([['', T('Elige tú', 'You choose')], ...Object.entries(RITMOS())], e.ritmo || '', (x) => (e.ritmo = x))), t('incluye', T('Tiene que salir', 'Must include'), 2), t('evita', T('Que no salga', 'Must not include'), 2)), h('div.botones', boton(T('Guardar', 'Save'), () => intenta(async () => { v.cierra(); await pide('ficha/' + d.id, { encargo: { cuenta: e.cuenta || '', duracion: e.duracion, formato: e.formato, cta: e.cta || '', ritmo: e.ritmo || '', incluye: e.incluye || '', evita: e.evita || '' } }); repite() }), { clase: 'principal' })))
}

// ---------------------------------------------------------------- clips
const archivos = (f) => { const e = h('input', { type: 'file', multiple: true, accept: 'video/*,image/*,audio/*,.mov,.mkv,.heic,.glb,.stl', onchange: () => f([...e.files]) }); e.click() }
async function mete(fs, plano) {
  const caja = $('.subiendo', nodo) || $('.columna', nodo).insertBefore(h('div.subiendo'), $('.columna', nodo).firstChild)
  await Promise.all(soloDeImagen(fs).map(async (f) => { const i = h('i'), n = h('div.subida', h('span', f.name), h('small', ''), i); caja.append(n); await intenta(() => sube({ video: d.id, nombre: f.name, ...(plano ? { plano } : {}) }, f, (x) => { i.style.width = x * 100 + '%'; n.children[1].textContent = Math.round(x * 100) + ' %' })); n.remove() }))
  repite()
}
const movil = () => intenta(() => desdeElMovil(d.id, d.guion.planos?.length ? T('Ves el guion, grabas con tu cámara de siempre y cada clip llega solo a su sitio.', 'You see the script, film with your usual camera and each clip lands in its place.') : T('Eliges los clips y llegan solos a este vídeo.', 'Pick your clips and they land in this video.')))
const fuera = (x) => boton('', async () => { if (await pregunta(T('¿Quitar este archivo?', 'Remove this file?'), T('Va a la papelera, no se borra.', 'It goes to the bin, it is not deleted.'), T('Quitarlo', 'Remove it'))) intenta(async () => { await pide('clip/' + d.id, { ruta: x.ruta, quita: true }); repite() }) }, { ic: 'mal', titulo: T('Quitar', 'Remove'), clase: 'redondo' })
function clips(c) {
  const col = h('div.columna'); c.append(col)
  if (d.tipo === 'largo' && d.clips.length) return largo(col)
  const planos = d.guion.planos || []
  col.append(suelta(d.clips.length ? T('Suelta más clips aquí', 'Drop more clips here') : T('Suelta aquí todo lo que tengas', 'Drop everything you have here'), (fs) => mete(fs), { sub: T('Vídeos, fotos, audios y modelos 3D (.glb, .stl). Los miro, los escucho y los coloco yo.', "Videos, photos, audio and 3D models (.glb, .stl). I'll watch, listen and place them.") }),
    h('div.botones', boton(T('Desde el móvil', 'From my phone'), movil, { ic: 'movil' }), boton(T('Grabarme ahora', 'Record myself'), () => graba({ video: d.id, texto: planos.map((p) => p.dice).filter(Boolean).join(' ') }, repite), { ic: 'camara' }), boton(T('Grabar mi pantalla', 'Record my screen'), () => graba({ video: d.id, modo: 'pantalla' }, repite), { ic: 'pantalla' }), boton(T('Buscar imágenes libres', 'Search free footage'), () => { const v = ventana(T('Imágenes libres', 'Free footage'), buscaLibre(d.id, () => {})); v.addEventListener('close', repite) }, { ic: 'lupa' }), h('span', { style: { flex: 1 } }),
      (d.clips.length || d.figuras?.length) > 0 && boton(d.montaje ? T('Montarlo otra vez', 'Edit it again') : T('Montarlo', 'Edit it'), async () => { if (d.montaje && !(await pregunta(T('¿Lo monto de nuevo?', 'Edit it again?'), T('El montaje de ahora se queda guardado en las versiones.', 'The current edit stays saved in versions.'), T('Sí, otra vez', 'Yes, again')))) return; await ia(d.clips.length ? 'editar' : 'ia'); location.hash = `#/video/${d.id}/editar` }, { clase: 'principal', ic: 'montar' })),
    h('div.juntos', juntos()),
    d.figuras?.length > 0 && h('div.clips-g', d.figuras.map((x) => h('div.clip-g', { 'data-clip': x.nombre }, h('button.mini', { type: 'button', title: T('Verlo por todos los lados', 'See every side'), onclick: () => ventana(x.nombre, fotoFigura(d.id, x, true)) }, fotoFigura(d.id, x)), x.mio && fuera(x), h('div', h('b', x.nombre), h('small', T('Modelo 3D', '3D model') + (x.variantes.length ? ' · ' + T(`${x.variantes.length} colores`, `${x.variantes.length} colours`) : '')))))),
    h('div.clips-g', d.clips.map((x) => h('div.clip-g', { 'data-clip': x.nombre }, h('button.mini', { type: 'button', title: T('Verlo', 'Watch it'), disabled: x.roto, onclick: () => ve(x) }, x.sonido || x.roto ? icono(x.roto ? 'aviso' : 'sonido', 34) : h('img', { src: '/api/mini?ruta=' + encodeURIComponent(x.ruta), alt: '', loading: 'lazy' })), x.mio && fuera(x), h('div', h('b', x.nombre), h('small', x.roto ? T('No está entero. Súbelo otra vez', "It's incomplete. Upload it again") : x.dice ? '«' + x.dice + '»' : [x.dura ? dura(x.dura) : T('Foto', 'Photo'), !x.oido && !x.foto && T('escuchándolo…', 'listening…')].filter(Boolean).join(' · ')), planos.length > 0 && x.mio && h('select', { style: { padding: '4px 8px', marginTop: '6px', fontSize: '12px' }, onchange: (e) => intenta(async () => { await pide('clip/' + d.id, { ruta: x.ruta, plano: +e.target.value || null }); repite() }) }, h('option', { value: '' }, T('Sin plano', 'No shot')), planos.map((p, i) => h('option', { value: i + 1, selected: x.plano === i + 1 }, `${i + 1}. ${(p.dice || p.ve || '').slice(0, 30)}`))))))))
}
/** Lo que ha visto él solo: qué se grabó a la vez y de quién es cada voz. Con el nombre puesto, sale en el vídeo la primera vez que habla */
function juntos() {
  const j = d.juntos || {}, ruta = (n) => d.clips.find((x) => x.nombre === n)?.ruta
  if (!j.grupos?.length && !(j.voces?.length > 1)) return ''
  const voces = { ...d.voces }, pon = (n) => (e) => { voces[n] = e.target.value; intenta(async () => { await pide('ficha/' + d.id, { voces }); d.voces = voces }) }
  const cara = (v) => { if (!v.clip || !ruta(v.clip)) return h('div.cara-v', icono('sonido', 26)); const z = Math.min(6, 0.62 / Math.max(0.08, v.alto)), n = h('div.cara-v'), i = new Image(); i.alt = ''; i.onload = () => { const r = i.naturalWidth / i.naturalHeight, H = 74 * z, W = H * r; Object.assign(i.style, { width: W + 'px', height: H + 'px', left: Math.min(0, Math.max(74 - W, 37 - v.x * W)) + 'px', top: Math.min(0, Math.max(74 - H, 37 - v.y * H)) + 'px' }) }; i.src = `/api/mini?grande=1&t=${v.en}&ruta=${encodeURIComponent(ruta(v.clip))}`; n.append(i); return n }
  return h('div.seccion', { style: { gap: '10px' } },
    ...(j.grupos || []).map((g) => { const cams = g.clips.filter((x) => x.video).length; return h('div.tarea', icono('capas', 22), h('div', h('b', cams > 1 ? T(`${cams} cámaras a la vez`, `${cams} cameras at once`) : T('Cámara y micro aparte', 'Camera and separate mic')), h('p', [T('Ya están cuadrados: ', 'Already in sync: ') + g.clips.map((x) => x.nombre).join(', ') + '.', g.micro !== g.base && T(`El sonido sale de ${g.micro}, que es donde mejor se oye.`, `The sound comes from ${g.micro}, the clearest one.`)].filter(Boolean).join(' ')))) }),
    j.voces?.length > 1 && h('div.caja', h('h2', T('¿Quién es quién?', "Who's who?")), h('p.suave-t', T('Si pones los nombres, salen en el vídeo la primera vez que habla cada uno. Con una coma, también a qué se dedica.', 'Add their names and they show up the first time each one speaks. After a comma, what they do.')),
      h('div.gente', j.voces.map((v) => h('div', cara(v), h('div', h('input', { value: voces[v.n] || '', placeholder: T('Ana Pérez, chef', 'Anna Smith, chef'), 'aria-label': T('Nombre', 'Name') + ' ' + v.n, onchange: pon(v.n) }), h('small', '«' + v.dice + '»')))))))
}
function ve(x) { ventana(x.nombre, x.foto ? h('img.entera', { src: '/api/mini?ruta=' + encodeURIComponent(x.ruta), alt: '' }) : h(x.sonido ? 'audio' : 'video', { src: '/api/ligero?ruta=' + encodeURIComponent(x.ruta), controls: true, autoplay: true, playsInline: true }), x.dice && h('p.suave-t', '«' + x.dice + '»')) }
/** Los que ya han salido de este vídeo largo. Mientras la IA saca más, no se pide elegir a mano */
function cortos() {
  const c = d && nodo && $('.cortos', nodo); if (!c) return
  const l = estado.tablero.filter((v) => v.sale_de === d.id && v.estado !== 'descartado'), anda = trabaja(d.id, 'largo') || sacando === d.id
  c.replaceChildren(l.length > 0 && h('h1', T('Sus cortos', 'Its shorts')), anda && h('div.tarea', icono('ia', 22), h('div', h('b', sacando ? T('Sacando los que has elegido', 'Cutting the ones you picked') : T('Buscando los mejores trozos', 'Looking for the best parts')), h('p', T('Cada corto sale como un vídeo aparte. Los vas viendo aquí.', 'Each short comes out as its own video. You will see them here.')))), l.length > 0 && h('div.videos', l.map(tarjeta)))
  c.hidden = !c.childElementCount; c.nextSibling.hidden = anda
}
async function largo(todo) {
  const col = h('div.seccion'); todo.append(h('div.seccion.cortos'), col); cortos()
  col.append(h('header', h('h1', T('Los mejores trozos', 'The best moments')), h('p.suave-t', { style: { marginTop: '8px' } }, T('Marca los que quieras y saco un vídeo corto de cada uno.', "Pick the ones you like and I'll make a short out of each."))))
  const caja = h('div.seccion', espera(T('Escuchándolo entero', 'Listening to all of it'), T('Una hora de vídeo tarda unos minutos. Puedes ir a otra cosa.', 'An hour of video takes a few minutes. Go do something else.'))); col.append(caja)
  const mio = turno, r = await intenta(() => pide('candidatos/' + d.id)); if (mio !== turno || !r) return
  const va = new Set(r.trozos.filter((x) => !x.ya).slice(0, d.encargo.cuantos || 5)), video = h('video', { controls: true, playsInline: true, autoplay: true, hidden: true, style: { width: '100%', maxHeight: '44vh', background: '#000', borderRadius: '16px' } })
  const b = boton('', async () => { sacando = d.id; cortos(); $('.cortos', nodo).scrollIntoView({ block: 'nearest' }); await intenta(async () => { const x = await pide('sacar/' + d.id, { trozos: [...va], estilo: d.encargo.estilo === 'auto' ? undefined : d.encargo.estilo }); avisa(T(`${x.videos.length} vídeos nuevos`, `${x.videos.length} new videos`)); if (estado.ia?.dentro) for (const v of x.videos) await pide('pide', { tipo: 'editar', video: v, extra: 'Es un trozo de un vídeo largo: que se entienda solo y empiece por lo más fuerte.' }) }, b); sacando = null; repite() }, { clase: 'principal grande', ic: 'tijeras' }); b.append(h('span'))
  const pinta = () => { b.lastChild.textContent = T(`Sacar ${va.size}`, `Cut ${va.size}`); b.disabled = !va.size }; pinta()
  caja.replaceChildren(video, r.trozos.length ? h('div.seccion', r.trozos.map((x) => h('div.tarea', h('input', { type: 'checkbox', checked: va.has(x), onchange: (e) => { e.target.checked ? va.add(x) : va.delete(x); pinta() } }), boton('', () => { video.hidden = false; video.src = `/api/ligero?ruta=${encodeURIComponent(r.ruta)}&de=${x.de}&a=${x.a}`; video.scrollIntoView({ block: 'nearest', behavior: 'smooth' }) }, { ic: 'play', titulo: T('Verlo', 'Watch it'), clase: 'redondo' }), h('div', h('b', x.titulo || x.empieza || x.texto?.slice(0, 80)), h('p', `${seg(x.de)} → ${seg(x.a)} · ${dura(x.a - x.de)}${x.por?.length ? ' · ' + x.por.join(', ') : ''}`, x.ya && h('b', T(' · ya lo has sacado', ' · already cut')))))) ) : h('p', T('No encuentro trozos que se entiendan solos.', "I can't find parts that stand on their own.")), h('div.botones', b, boton(T('Que elija la IA', 'Let the AI choose'), () => ia('largo'), { ic: 'ia' })))
}

// ---------------------------------------------------------------- editar
function editar(c) {
  if (!d.montaje) {
    const t = trabaja(d.id)
    return c.append(h('div.columna', t ? espera(T('Estoy con ello', "I'm on it"), T('La línea de tiempo sale aquí en cuanto haga el primer corte. A la derecha ves lo que voy haciendo.', "The timeline shows up here with the first cut. On the right you can see what I'm doing.")) : h('div.vacio', icono('montar', 40), h('h2', d.tipo === 'largo' ? T('También puedo montarlo entero', 'I can also edit the whole thing') : T('Todavía no hay montaje', 'No edit yet')), d.tipo === 'largo' && h('p', T('Como un solo vídeo, sin silencios ni vueltas. Los cortos van aparte.', 'As a single video, without silences or detours. The shorts are separate.')), h('div.botones', d.clips.length || d.tipo === 'ia' ? [boton(T('Que lo monte la IA', 'Let the AI edit it'), () => ia(d.tipo === 'ia' ? 'ia' : 'editar'), { clase: 'principal', ic: 'ia' }), d.clips.length > 0 && boton(T('Un primer corte sin IA', 'A first cut without AI'), () => intenta(() => pide('borrador/' + d.id, { estilo: d.encargo.estilo })), { ic: 'tijeras' })] : boton(T('Añadir clips', 'Add clips'), () => (location.hash = `#/video/${d.id}/clips`), { clase: 'principal', ic: 'camara' })))))
  }
  ed = new Editor(d); c.append(ed.nodo); ed.encaja()
}

// ---------------------------------------------------------------- publicar
function proxima() {
  const [hh, mm] = (estado.perfil['auto.hora'] || '20:00').split(':'), f = new Date(); f.setHours(+hh, +mm, 0, 0)
  if (f - Date.now() < 30 * 60000) f.setDate(f.getDate() + 1)
  // El día que se le puso en el calendario; si no, el primero libre en el que se suele publicar
  const ocupa = new Set(estado.tablero.filter((v) => v.id !== d.id).map((v) => sale(v)?.dia)), hay = (estado.perfil.dias || []).length > 0
  if (d.dia && d.dia >= clave(f)) { const [a, m, x] = d.dia.split('-'); f.setFullYear(+a, +m - 1, +x) } else for (let i = 0; i < 60 && (ocupa.has(clave(f)) || (hay && !publica(f))); i++) f.setDate(f.getDate() + 1)
  return new Date(f - f.getTimezoneOffset() * 60000).toISOString().slice(0, 16)
}
const visto = new Set()
async function publicar(c) {
  const col = h('div.columna', { style: { maxWidth: '1100px' } }); c.append(col)
  const haciendo = haciendolo('entregar', 'montar')
  const hazlo = (t) => boton(haciendo ? T('Haciéndolo…', 'Rendering…') : t, () => intenta(async () => { await pide('final/' + d.id, { formatos: [] }); repite() }), { clase: 'principal', ic: 'montar', disabled: haciendo })
  if (!d.final) return col.append(h('div.vacio', icono('cohete', 40), h('h2', T('Falta hacer el vídeo final', 'The final video is not made yet')), d.montaje ? hazlo(T('Hacerlo', 'Make it')) : h('p', T('Primero hay que montarlo.', 'It needs editing first.'))))
  if (!d.al_dia) col.append(h('div.tarea', icono('aviso', 22), h('div', h('b', T('Has cambiado cosas desde este vídeo', "You've changed things since this one"))), hazlo(T('Hacerlo de nuevo', 'Make it again'))))
  else if (d.otra_marca && !Object.keys(d.redes || {}).length) col.append(h('div.tarea', icono('aviso', 22), h('div', h('b', T('Has cambiado tu marca desde este vídeo', "You've changed your brand since this one")), h('p', T('Si lo haces de nuevo, sale con la de ahora.', 'Make it again to use the new one.'))), hazlo(T('Hacerlo de nuevo', 'Make it again'))))
  const ok = h('input', { type: 'checkbox', checked: visto.has(d.id), onchange: () => { ok.checked ? visto.add(d.id) : visto.delete(d.id); mira() } })
  const video = h('video', { src: d.final, controls: true, playsInline: true, poster: d.portada || '', onended: () => { ok.checked = true; visto.add(d.id); mira() } })
  const r = d.revision, der = h('div.seccion', { style: { gap: '22px' } })
  const cambiar = (t) => { location.hash = `#/video/${d.id}/editar`; const va = () => (ed?.vista ? ed.ir(t) : setTimeout(va, 200)); setTimeout(va, 300) }
  col.append(h('div.ancho-2', h('div.final.seccion', video, h('label.si-no', ok, T('Lo he visto entero y me vale', "I've watched it through and it's good")), h('div.botones', h('a', { href: d.final, download: d.titulo.replace(/[.\s]+$/, '') + '.mp4' }, boton(T('Descargar', 'Download'), () => {}, { ic: 'guardar' })), boton(T('Carpeta', 'Folder'), () => intenta(() => pide('abrir', { ruta: 'publicar/' + d.carpeta })), { ic: 'carpeta', clase: 'suave' }), h('a', { href: '/api/subtitulos/' + d.id, download: '' }, boton('SRT', () => {}, { ic: 'subs', clase: 'suave', titulo: T('Subtítulos en un archivo', 'Subtitles as a file') })))), der))
  if (r) der.append(h('div.caja', h('div.nota-g', h('div.aro', { style: { '--n': r.nota } }, String(r.nota)), h('div', { style: { flex: 1 } }, h('h2', r.nota >= 90 ? T('Está muy bien', 'Looking great') : r.nota >= 75 ? T('Está bien', 'Looking good') : T('Se puede mejorar', 'Could be better')), h('small', `${dura(r.dura)} · ${n1(r.lufs)} LUFS${r.entiende ? ` · ${T('se entiende el', 'speech clarity')} ${Math.round(r.entiende * 100)} %` : ''}`)), boton(T('Dale otra vuelta', 'Take it further'), () => ia('pulir', '', T('Dale otra vuelta', 'Take it further')), { ic: 'ia' })), curva(r, video),
    h('div.cosas', [...r.mal.map((x) => ['mal', x]), ...r.ojo.filter((x) => !x.fuera).map((x) => ['ojo', x])].map(([k, x]) => h('div.' + k, icono(k === 'mal' ? 'mal' : 'aviso', 16), h('span', x.que), x.t !== undefined && x.t !== null && h('button.suave', { type: 'button', style: { padding: '0 8px' }, onclick: () => cambiar(x.t) }, seg(x.t))))),
    r.mal.length > 0 && h('div.botones', boton(r.mal.length === 1 ? T('Que lo arregle la IA', 'Have the AI fix it') : T('Que los arregle la IA', 'Have the AI fix them'), () => ia('pulir', T('Arregla solo esto y deja lo demás como está:\n', 'Fix only this and leave the rest as it is:\n') + r.mal.map((x) => `- ${x.t !== undefined && x.t !== null ? seg(x.t) + ': ' : ''}${x.que}`).join('\n'), T('Arregla lo que ha salido mal', 'Fix what came out wrong')), { clase: 'principal', ic: 'ia' }))))
  der.append(deFuera(r, cambiar), portada(), textos())
  const mio = turno, cuentas = estado.conectado ? await pide('cuentas').catch((e) => { avisa(e.message, { mal: true }); return {} }) : {}
  if (mio !== turno) return
  const redes = enRedes(cuentas)
  der.append(redes, carrusel(), variantes())
  mira()
  function mira() { redes?.visto?.(ok.checked && d.al_dia) }
}
/** Lo que ha entendido alguien que no sabía nada del vídeo */
function deFuera(r, cambiar) {
  const e = r?.fuera, va = haciendolo('revisar'), peros = [...(e?.confunde || []), ...(e?.sobra || []).map((x) => ({ ...x, sobra: true }))]
  const mira = boton(va ? T('Viéndolo…', 'Watching…') : e ? T('Que lo vuelva a ver', 'Watch it again') : T('Que lo vea', 'Have them watch it'), () => intenta(async () => { await pide('fuera/' + d.id); repite() }), { ic: 'ojo', clase: e ? 'suave' : '', disabled: va || !!(e && r.vale) })
  return h('div.caja', h('header', { style: { display: 'flex', alignItems: 'center' } }, h('h2', { style: { flex: 1 } }, T('¿Se entiende?', 'Is it clear?')), mira),
    ...(!e ? [h('p.suave-t', T('Quien hace el vídeo ya sabe la historia y no nota lo que falta. Aquí lo ve una vez alguien que no sabe nada y cuenta lo que ha entendido.', "Whoever makes the video already knows the story and can't tell what's missing. Here someone who knows nothing watches it once and says what they understood."))]
      : [h('div.nota-g', h('div.aro', { style: { '--n': e.nota * 10 } }, n1(e.nota)), h('div', { style: { flex: 1 } }, h('p', `«${e.cuenta}»`), h('small', [e.lo_supe !== null ? T(`Supo de qué iba en el segundo ${n1(e.lo_supe)}`, `Knew what it was about at ${n1(e.lo_supe)} s`) : T('No llegó a saber de qué iba', 'Never knew what it was about'), e.me_iria !== null ? T(`se habría ido en el ${n1(e.me_iria)}`, `would have left at ${n1(e.me_iria)} s`) : T('lo habría visto entero', 'would have watched it all')].join(' · ')))),
        h('div.cosas', peros.map((x) => h('div.ojo', icono(x.sobra ? 'tijeras' : 'pregunta', 16), h('span', (x.sobra ? T('Sobra: ', 'Not needed: ') : '') + x.que), x.t !== null && h('button.suave', { type: 'button', style: { padding: '0 8px' }, onclick: () => cambiar(x.t) }, seg(x.t))))),
        ...(peros.length ? [h('div.botones', boton(T('Que la IA lo aclare', 'Have the AI clear it up'), () => ia('pulir', T('Esto es lo que contó alguien que vio el vídeo una vez sin saber nada. Haz que se entienda, quitando antes que añadiendo, y deja lo demás como está:\n', "This is what someone said after watching the video once, knowing nothing. Make it clear, removing rather than adding, and leave the rest as it is:\n") + peros.map((x) => `- ${x.t !== null ? seg(x.t) + ': ' : ''}${x.sobra ? T('sobra: ', 'not needed: ') : ''}${x.que}`).join('\n'), T('Hace que se entienda mejor', 'Makes it clearer')), { ic: 'ia' }))] : [])]))
}
/** Cuánto hay que mirar en cada momento del vídeo */
function curva(r, video) {
  const n = r.curva || []; if (n.length < 3) return ''
  const W = 600, H = 86, x = (i) => (i / (n.length - 1)) * W, y = (v) => H - 6 - Math.min(1, v) * (H - 16), pts = n.map((v, i) => `${x(i).toFixed(1)},${y(v).toFixed(1)}`)
  const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); s.setAttribute('viewBox', `0 0 ${W} ${H}`); s.setAttribute('preserveAspectRatio', 'none'); s.setAttribute('class', 'curva'); s.style.cursor = 'pointer'
  s.innerHTML = `<polygon points="0,${H} ${pts.join(' ')} ${W},${H}" style="fill:var(--acento);fill-opacity:.14"/><polyline points="${pts.join(' ')}" fill="none" style="stroke:var(--acento)" stroke-width="2" vector-effect="non-scaling-stroke"/><line y1="0" y2="${H}" stroke="#fff" stroke-width="1" vector-effect="non-scaling-stroke"/>`
  const l = s.lastChild; video.addEventListener('timeupdate', () => { const k = (video.currentTime / r.dura) * W; l.setAttribute('x1', k); l.setAttribute('x2', k) })
  s.onclick = (e) => { const b = s.getBoundingClientRect(); video.currentTime = ((e.clientX - b.left) / b.width) * r.dura; video.play() }
  return h('div', h('small', T('Cuánto hay que mirar en cada momento. Lo bueno es que suba y baje. Pulsa para verlo.', 'How much there is to look at in each moment. Ups and downs are good. Click to watch.')), s)
}
function portada() {
  const p = d.montaje?.portada || {}, v = { en: p.en, texto: p.texto ?? d.titulo_portada ?? '', detras: p.detras ?? null, pos: p.pos || null }, img = h('img', { src: d.portada || '', alt: '', style: { width: '100%', borderRadius: '12px' } }), tiras = h('div.portadas', h('small', { style: { gridColumn: '1 / -1' } }, T('Buscando los mejores momentos…', 'Finding the best frames…')))
  const haz = (e) => intenta(async () => { const r = await pide('portada/' + d.id, v); img.src = r.img; d.portada = r.img; avisa(T('Portada nueva', 'New cover')) }, e?.currentTarget)
  pide('portadas/' + d.id).then((l) => { const pinta = () => tiras.replaceChildren(...l.map((x) => h('button' + (Math.abs((v.en ?? -9) - x.t) < 0.05 ? '.si' : ''), { type: 'button', title: seg(x.t), onclick: () => { v.en = x.t; pinta() } }, h('img', { src: x.img, alt: '' })))); pinta() }).catch(() => tiras.replaceChildren())
  return h('div.caja', h('h2', T('Portada', 'Cover')), h('div', { style: { display: 'grid', gridTemplateColumns: '170px 1fr', gap: '18px', alignItems: 'start' } }, img, h('div.seccion', tiras, campo(T('Texto (2 a 5 palabras)', 'Text (2 to 5 words)'), h('textarea', { rows: 2, value: v.texto, oninput: (e) => (v.texto = e.target.value) })), h('div.botones', elige([['', T('Donde mejor quede', 'Where it looks best')], ['detras', T('Detrás de la persona', 'Behind the person')], ['arriba', T('Arriba', 'Top')], ['centro', T('En medio', 'Middle')], ['abajo', T('Abajo', 'Bottom')]], v.detras ? 'detras' : v.pos || '', (x) => Object.assign(v, { detras: x === 'detras' || null, pos: x === 'detras' ? null : x || null }))), h('div.botones', boton(T('Hacer la portada', 'Make the cover'), haz, { clase: 'principal', ic: 'portada' })))))
}
function textos() {
  const t = d.textos, guarda = () => intenta(() => pide('textos/' + d.id, t)), area = (v, f, filas = 3) => h('textarea', { rows: filas, value: v || '', onchange: (e) => { f(e.target.value); guarda() } })
  const usadas = Object.keys(REDES).filter((k) => estado.perfil.redes?.[k] || t.redes?.[k]), ks = usadas.length ? usadas : ['tiktok', 'instagram', 'youtube']; let k = ks[0]; const caja = h('div.seccion')
  const copia = (que, f) => boton(que, () => navigator.clipboard.writeText(f()).then(() => avisa(T('Copiado', 'Copied'))), { ic: 'copiar' }), suyo = (v) => (t.redes = { ...(t.redes || {}), [k]: v })
  const con = (v) => { const et = (t.etiquetas || []).map((x) => '#' + x.replace(/[^\p{L}\p{N}_]/gu, '')).join(' '); return (v || '').includes('#') || !et ? v || '' : [v, et].filter(Boolean).join('\n\n') }
  const pinta = () => caja.replaceChildren(...(k === 'youtube' // la única que pide un título aparte
    ? [campo(T('Título en YouTube', 'YouTube title'), h('input', { maxLength: 100, value: t.redes?.youtube ?? t.titulo ?? '', onchange: (e) => { suyo(e.target.value); guarda() } })), campo(T('Descripción', 'Description'), area(t.descripcion ?? t.texto, (x) => (t.descripcion = x), 4)), h('div.botones', copia(T('Copiar el título', 'Copy the title'), () => t.redes?.youtube ?? t.titulo ?? ''), copia(T('Copiar la descripción', 'Copy the description'), () => con(t.descripcion ?? t.texto)))]
    : [area(t.redes?.[k] ?? t.texto, suyo, 5), h('div.botones', copia(T('Copiar', 'Copy'), () => con(t.redes?.[k] ?? t.texto)))]))
  pinta()
  return h('div.caja', h('header', { style: { display: 'flex' } }, h('h2', { style: { flex: 1 } }, T('Textos', 'Captions')), boton(trabaja(d.id, 'textos') ? T('Escribiéndolos…', 'Writing…') : T('Escribirlos', 'Write them'), () => ia('textos'), { ic: 'ia', disabled: trabaja(d.id, 'textos') })), campo(T('Título', 'Title'), h('input', { value: t.titulo || '', onchange: (e) => { t.titulo = e.target.value; guarda() } })), elige(ks.map((x) => [x, REDES[x]]), k, (x) => { k = x; pinta() }), caja, h('div.dos', campo(T('Etiquetas', 'Hashtags'), h('input', { value: (t.etiquetas || []).join(' '), onchange: (e) => { t.etiquetas = e.target.value.split(/[\s,#]+/).filter(Boolean); guarda() } })), campo(T('Primer comentario', 'First comment'), h('input', { value: t.comentario || '', onchange: (e) => { t.comentario = e.target.value; guarda() } }))), t.al_publicar?.length > 0 && h('div.seccion', h('b', T('Al publicar', 'When you post it')), h('ul', t.al_publicar.map((x) => h('li', x)))))
}
function enRedes(cuentas) {
  const caja = h('div.caja', h('h2', T('Publicar', 'Publish'))), usa = {}, ks = Object.keys(REDES).filter((k) => cuentas[k] || estado.perfil.redes?.[k] || d.redes[k]), lista = ks.length ? ks : ['tiktok', 'instagram', 'youtube']; let visto_ = false
  for (const k of lista) {
    const r = d.redes[k], esta = r && ['programado', 'publicado'].includes(r.estado), url = h('input', { type: 'url', placeholder: T('Pega aquí el enlace cuando esté', 'Paste the link once it is live') })
    usa[k] = h('input', { type: 'checkbox', checked: !!cuentas[k] && !esta, disabled: !cuentas[k] || esta, onchange: () => mira() })
    caja.append(h('div.red', h('header', cuentas[k] && usa[k], h('b', REDES[k]), h('small', esta ? (r.estado === 'publicado' ? T('Publicado', 'Published') : T('Sale el ', 'Goes out ') + cuando(r.cuando)) : r?.estado === 'fallo' ? T('No salió: ', 'Failed: ') + (r.error || '') : cuentas[k] ? '@' + cuentas[k].usuario : T('A mano', 'By hand')), r?.url && h('a', { href: r.url, target: '_blank', rel: 'noreferrer' }, T('Verlo', 'Open'))), !esta && !cuentas[k] && h('div.botones', h('div', { style: { flex: 1 } }, url), boton(T('Ya está publicado', 'It is live'), () => intenta(async () => { await pide('apunta/' + d.id, { red: k, url: url.value }); repite() }), { clase: 'suave' }))))
  }
  if (!Object.keys(cuentas).length) { caja.append(h('p.suave-t', T('Descárgalo, súbelo con su portada y su texto, y apúntalo aquí para seguir sus números. O conecta tus redes y sale solo.', 'Download it, post it with its cover and caption, and note it here to track its numbers. Or connect your accounts and it goes out on its own.')), h('div.botones', boton(T('Conectar mis redes', 'Connect my accounts'), () => (location.hash = '#/ajustes'), { ic: 'enlace' }))); return caja }
  const hora = h('input', { type: 'datetime-local', value: proxima() }), promo = h('input', { type: 'checkbox' }), falta = h('small')
  const manda = async (ya) => {
    const rs = lista.filter((k) => usa[k].checked)
    if (!(await pregunta(ya ? T('¿Lo publico ahora?', 'Publish it now?') : T('¿Lo programo?', 'Schedule it?'), `${rs.map((k) => REDES[k]).join(', ')} · ${ya ? T('sale en unos minutos', 'goes out in minutes') : cuando(new Date(hora.value).toISOString())}`, ya ? T('Publicar', 'Publish') : T('Programar', 'Schedule')))) return
    await intenta(async () => { botones.forEach((b) => (b.disabled = true)); avisa(T('Subiendo el vídeo…', 'Uploading the video…')); try { await pide('publicar/' + d.id, { redes: rs, cuando: ya ? null : new Date(hora.value).toISOString(), promocion: promo.checked, visto: true, zona: Intl.DateTimeFormat().resolvedOptions().timeZone }); avisa(ya ? T('Enviado', 'Sent') : T('Programado. Puedes cerrar el ordenador.', 'Scheduled. You can turn off the computer.')); repite() } finally { mira() } })
  }
  const botones = [boton(T('Programar', 'Schedule'), () => manda(false), { clase: 'principal', ic: 'reloj' }), boton(T('Publicar ya', 'Publish now'), () => manda(true), { ic: 'cohete' })]
  const mira = () => { const hay = lista.some((k) => usa[k].checked); botones.forEach((b) => (b.disabled = !hay || !visto_)); falta.textContent = !visto_ ? T('Antes, míralo entero o marca la casilla de debajo del vídeo.', 'First watch it through, or tick the box under the video.') : !hay ? T('Elige al menos una red.', 'Pick at least one network.') : '' }
  caja.visto = (si) => { visto_ = !!si; mira() }
  caja.append(h('div.botones', h('div', { style: { width: '230px' } }, hora), botones), h('label.si-no', promo, h('span', T('Promociono algo mío', "I'm promoting something of mine"), h('small', { style: { display: 'block' } }, T('Las redes obligan a avisarlo', 'Networks require disclosing it')))), falta); mira()
  return caja
}
/** Lo mismo en fotos para pasar con el dedo */
function carrusel() {
  const c = d.carrusel, hay = c.laminas.length, anda = haciendolo('carrusel')
  const haz = (x) => intenta(async () => { await pide('carrusel/' + d.id, x); avisa(T('Dibujando las láminas…', 'Drawing the slides…')) })
  return h('div.caja', h('h2', T('Carrusel de fotos', 'Photo carousel')),
    hay ? h('div.laminas', c.laminas.map((u, i) => h('a', { href: u, target: '_blank', title: T(`Lámina ${i + 1}`, `Slide ${i + 1}`) }, h('img', { src: u, alt: '', loading: 'lazy' })))) : h('p.suave-t', T('Lo que cuenta el vídeo, en láminas para Instagram, TikTok o LinkedIn, con su mismo estilo. Sale en un minuto y también en PDF.', 'What the video says, as slides for Instagram, TikTok or LinkedIn, in the same style. Takes a minute, PDF included.')),
    hay > 0 && h('div.botones', boton(T('Abrir la carpeta', 'Open the folder'), () => intenta(() => pide('abrir', { ruta: `publicar/${d.carpeta}/carrusel` })), { ic: 'carpeta' }), elige(['4:5', '1:1', '9:16'].map((f) => [f, f]), c.formato || '4:5', (f) => haz({ formato: f }))),
    h('div.botones', boton(hay ? T('Que lo mejore la IA', 'Let the AI improve it') : T('Que lo piense la IA', 'Let the AI design it'), () => escribeIA('carrusel', T('¿Algo en especial?', 'Anything special?'), T('Que se entienda sin ver el vídeo, más datos, menos láminas… (o nada)', 'Make it stand alone, more facts, fewer slides… (or nothing)')), { ic: 'ia', clase: hay ? '' : 'principal', disabled: anda }), boton(hay ? T('Sacarlo otra vez del vídeo', 'Make it again from the video') : T('Uno rápido, sin IA', 'A quick one, no AI'), () => haz({ nuevo: true }), { ic: 'capas', clase: 'suave', disabled: anda })))
}
function variantes() {
  const tiene = [d.montaje?.formato || d.encargo.formato || '9:16', ...d.otros.map((x) => x.nombre.replace(/^.*_(\d+x\d+)\.mp4$/, '$1').replace('x', ':'))]
  return h('div.caja', h('h2', T('Sácale más partido', 'Get more out of it')), h('div.botones', d.otros.map((x) => h('a', { href: x.url, download: x.nombre }, boton(x.nombre.replace(/^.*_(\d+)x(\d+)\.mp4$/, '$1:$2'), () => {}, { ic: 'guardar' }))), Object.keys(estado.formatos).filter((f) => !tiene.includes(f)).map((f) => boton(T('En ', 'In ') + f, () => intenta(async () => { await pide('final/' + d.id, { formatos: [f] }); avisa(T('Lo estoy haciendo, recolocado para ese formato', "On it, re-laid out for that format")) }), { ic: 'mas' }))),
    h('div.botones', boton(T('Otros tres principios', 'Three other openings'), () => ia('ganchos'), { ic: 'capas' }), boton(T('En otro idioma', 'In another language'), traducir, { ic: 'idiomas' }), boton(T('Para Premiere o DaVinci', 'For Premiere or DaVinci'), () => intenta(async () => { await pide('paquete/' + d.id, {}); avisa(T('Lo estoy preparando', 'Preparing it')) }), { ic: 'caja' }),
      boton(T('Solo el sonido (MP3)', 'Just the sound (MP3)'), (e) => intenta(async () => { const r = await pide('audio/' + d.id, {}); h('a', { href: r.url, download: d.titulo.replace(/[.\s]+$/, '') + '.mp3' }).click() }, e.currentTarget), { ic: 'sonido' }), boton(T('Hacer otro como este', 'Make another like this'), () => otroIgual(), { ic: 'otra' })))
}
export { ESTADOS }
