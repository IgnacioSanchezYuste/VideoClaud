// Las ventanas para elegir: un gráfico, un clip (tuyo o libre), un sonido o un icono
import { T, L, h, icono, boton, pide, sube, avisa, intenta, ventana, elige, suelta, soloDeImagen, seg, fotoFigura } from '/web/comun.js'
import { oye } from '/web/asistente.js'

const buscador = (marca, f) => h('input', { type: 'search', placeholder: marca, oninput: (e) => f(e.target.value.toLowerCase()) })
const llano = (t) => String(t).normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase()

/** Los gráficos del catálogo, con su foto. usa(tipo, campos, enPlanoPropio) */
export function eligePieza(cat, usa) {
  let grupo = 'titulos', q = '', sola = false
  const g = h('div.catalogo'), tipos = Object.entries(cat).filter(([k]) => k[0] !== '_')
  const pinta = () => g.replaceChildren(...tipos.filter(([k, v]) => (q ? llano(`${k} ${L(v.nombre)} ${L(v.que)}`).includes(llano(q)) : v.g === grupo)).map(([k, v]) => h('button', { type: 'button', onpointerenter: (e) => e.currentTarget.querySelector('video').play().catch(() => {}), onpointerleave: (e) => { const x = e.currentTarget.querySelector('video'); x.pause(); x.load() }, onclick: () => { d.cierra(); usa(k, structuredClone(v.ejemplo || {}), sola || !!v.entera) } }, h('video.foto', { src: `${v.foto || '/web/piezas/' + k}.mp4`, poster: `${v.foto || '/web/piezas/' + k}.jpg`, muted: true, loop: true, playsInline: true, preload: 'none' }), h('b', L(v.nombre)), h('small', L(v.que)))))
  const filtros = elige(Object.entries(cat._grupos).map(([k, t]) => [k, L(t)]), grupo, (v) => { grupo = v; q = ''; busca.value = ''; pinta() })
  const busca = buscador(T('Buscar: mapa, precio, chat, flecha…', 'Search: map, price, chat, arrow…'), (v) => { q = v; pinta() })
  const d = ventana(T('¿Qué ponemos?', 'What shall we add?'), busca, filtros, elige([[false, T('Encima del vídeo', 'On top of the video')], [true, T('En su propio plano', 'As its own shot')]], sola, (v) => (sola = v)), g)
  pinta(); return d
}

/** Un clip del vídeo, uno nuevo o uno libre. usa(clip, 'plano' | 'tapa', desde) */
export function eligeClip(ed, usa, tapa, soloFoto = false) {
  const cuerpo = h('div.seccion'), id = ed.id
  const fin = (c, como, de) => { d.cierra(); usa(c, como, de) }
  const elegido = (c) => {
    if (c.foto || soloFoto) return cuerpo.replaceChildren(h('img', { src: '/api/mini?ruta=' + encodeURIComponent(c.ruta), alt: '', style: { maxHeight: '46vh', justifySelf: 'center', borderRadius: '12px' } }), acciones(c, () => 0))
    const v = h('video', { src: '/api/ligero?ruta=' + encodeURIComponent(c.ruta), controls: true, playsInline: true })
    cuerpo.replaceChildren(h('p.suave-t', T('Párate donde quieras que empiece.', 'Pause where you want it to start.')), v, acciones(c, () => Math.round(v.currentTime * 100) / 100))
  }
  const acciones = (c, de) => h('div.botones', boton(T('Atrás', 'Back'), mios, { clase: 'suave', ic: 'atras' }), boton(soloFoto ? T('Usarla', 'Use it') : T('Como plano nuevo', 'As a new shot'), () => fin(c, 'plano', de()), { clase: 'principal' }), tapa && !soloFoto && boton(T('Encima, y que siga la voz', 'On top, keeping the voice'), () => fin(c, 'tapa', de()), { ic: 'capas' }))
  const mios = () => {
    const l = ed.d.clips.filter((c) => !c.sonido && !c.roto && (!soloFoto || c.foto))
    cuerpo.replaceChildren(l.length ? h('div.clips-g', l.map((c) => h('div.clip-g', h('button.mini', { type: 'button', onclick: () => elegido(c) }, h('img', { src: '/api/mini?ruta=' + encodeURIComponent(c.ruta), alt: '', loading: 'lazy' })), h('div', h('b', c.nombre), h('small', c.dice || (c.dura ? seg(c.dura) : T('Foto', 'Photo'))))))) : h('p.suave-t', T('Este vídeo no tiene todavía.', 'This video has none yet.')),
      suelta(T('Subir otro', 'Upload another'), async (fs) => { for (const f of soloDeImagen(fs)) await intenta(() => sube({ video: id, nombre: f.name }, f)); ed.d = await pide('video/' + id); mios() }, { ic: 'sube' }))
  }
  const libres = () => cuerpo.replaceChildren(buscaLibre(id, async (n) => { ed.d = await pide('video/' + id); const c = ed.d.clips.find((x) => x.nombre === n); c ? elegido(c) : mios() }, soloFoto ? 'foto' : 'video'))
  const d = ventana(soloFoto ? T('Elige una imagen', 'Pick an image') : T('Elige un clip', 'Pick a clip'), elige([['mios', T('Los de este vídeo', "This video's"), 'cine'], ['libres', T('Buscar imágenes libres', 'Search free footage'), 'lupa']], 'mios', (v) => (v === 'mios' ? mios() : libres())), cuerpo)
  mios(); return d
}

/** Un modelo en 3D de los que tiene el vídeo, o uno nuevo */
export function eligeFigura(ed, usa) {
  const cuerpo = h('div.seccion'), d = ventana(T('Elige un modelo 3D', 'Pick a 3D model'), cuerpo)
  const mios = () => cuerpo.replaceChildren(ed.d.figuras?.length ? h('div.clips-g', ed.d.figuras.map((x) => h('div.clip-g', h('button.mini', { type: 'button', onclick: () => { d.cierra(); usa(x) } }, fotoFigura(ed.id, x)), h('div', h('b', x.nombre))))) : h('p.suave-t', T('Este vídeo no tiene todavía.', 'This video has none yet.')),
    suelta(T('Subir uno', 'Upload one'), async (fs) => { for (const f of fs) await intenta(() => sube({ video: ed.id, nombre: f.name }, f)); ed.d = await pide('video/' + ed.id); mios() }, { ic: 'sube', acepta: '.glb,.stl', sub: T('Un .glb (con sus colores) o un .stl de los de imprimir', 'A .glb (with its colours) or a printable .stl') }))
  mios(); return d
}

/** Fotos y vídeos de uso libre. alBajar(nombre) */
export function buscaLibre(id, alBajar, tipo = 'video', que = '') {
  const res = h('div.clips-g'), dice = h('p.suave-t', T('Fotos y vídeos que puedes usar también para vender. El autor queda apuntado, y si hay que citarlo sale en el texto al publicar.', 'Photos and videos you can also use commercially. The author is noted down and, if credit is due, it goes in your caption.'))
  const entra = h('input', { value: que, placeholder: T('barco de vela al atardecer', 'sailing ship at sunset'), onkeydown: (e) => { if (e.key === 'Enter') busca() } })
  let reloj, quedan = 0 // si una web pide un respiro, salen las demás y se le vuelve a preguntar sola
  const busca = (sola = false) => intenta(async () => {
    clearTimeout(reloj)
    if (!entra.value.trim()) return entra.focus()
    if (!sola) { quedan = 4; res.replaceChildren(); dice.textContent = T('Buscando…', 'Searching…') }
    const pedido = entra.value + tipo
    try {
      const r = await pide('archivo?' + new URLSearchParams({ que: entra.value, tipo }))
      dice.textContent = r.resultados.length ? T(`${r.resultados.length} encontradas. Toca una para usarla.`, `${r.resultados.length} found. Tap one to use it.`) : T('Nada con esas palabras. Prueba en inglés o con menos.', 'Nothing for that. Try fewer words.')
      if (Object.keys(r.fallos).length) dice.textContent += ' ' + Object.entries(r.fallos).map(([a, b]) => `${a}: ${b}.`).join(' ')
      if (r.espera && quedan-- > 0) { dice.textContent += T(' Le vuelvo a preguntar yo.', " I'll ask again myself."); reloj = setTimeout(() => res.isConnected && entra.value + tipo === pedido && busca(true), r.espera * 1000) }
      res.replaceChildren(...r.resultados.map((x) => { const b = h('button.mini', { type: 'button', onclick: () => intenta(async () => { const n = await pide('baja/' + id, { clave: x.clave }); avisa(T('Ya la tienes', 'Got it')); await alBajar(n.nombre) }, b) }, h('img', { src: x.mini, alt: x.titulo, loading: 'lazy', referrerPolicy: 'no-referrer' })); return h('div.clip-g', b, h('div', h('b', x.titulo || '—'), h('small', `${x.dura ? seg(x.dura) + ' · ' : ''}${x.autor || '—'} · ${x.licencia}`))) }))
    } catch (e) { dice.textContent = ''; throw e }
  }, bot)
  const bot = boton(T('Buscar', 'Search'), () => busca(), { clase: 'principal', ic: 'lupa' })
  if (que) setTimeout(() => busca(), 30)
  return h('div.seccion', h('div.botones', h('div', { style: { flex: 1 } }, entra), elige([['video', T('Vídeos', 'Videos')], ['foto', T('Fotos', 'Photos')]], tipo, (v) => { tipo = v; if (entra.value) busca() }), bot), dice, res)
}

const GRUPOS_SON = { 'appear-and-vanish': ['Aparecer', 'Appear'], 'booms-and-bass': ['Graves', 'Booms'], 'bounce-spin-zoom': ['Rebotes y giros', 'Bounce & spin'], celebration: ['Fiesta', 'Celebration'], 'cinematic-hits': ['Golpes de cine', 'Cinematic hits'], data: ['Datos', 'Data'], digital: ['Digital', 'Digital'], 'everyday-props': ['Cosas de casa', 'Everyday'], foley: ['Objetos', 'Foley'], impacts: ['Golpes', 'Impacts'], interface: ['Botones', 'Interface'], keyboard: ['Teclado', 'Keyboard'], 'logo-stings': ['Para el logo', 'Logo stings'], mechanical: ['Mecánicos', 'Mechanical'], money: ['Dinero', 'Money'], notifications: ['Avisos', 'Notifications'], phone: ['Móvil', 'Phone'], pops: ['Pops', 'Pops'], 'reverse-whooshes': ['Barridos al revés', 'Reverse whooshes'], 'risers-and-fallers': ['Subidas', 'Risers'], 'shape-changes': ['Transformar', 'Shape changes'], shimmers: ['Brillos', 'Shimmers'], swipes: ['Deslizar', 'Swipes'], 'swishes-and-zips': ['Zas', 'Swishes & zips'], time: ['Tiempo', 'Time'], tones: ['Tonos', 'Tones'], whooshes: ['Barridos', 'Whooshes'], 'writing-and-drawing': ['Escribir', 'Writing'] }
export function eligeSonido(sonidos, usa) {
  const l = Object.entries(sonidos), grupos = [...new Set(l.map(([, v]) => v.g))]; let g = grupos[0], q = ''
  const caja = h('div.rejilla', { style: { gridTemplateColumns: 'repeat(auto-fill,minmax(250px,1fr))', gap: '8px' } })
  const pinta = () => caja.replaceChildren(...l.filter(([k, v]) => (q ? llano(`${k} ${v.que} ${v.para}`).includes(llano(q)) : v.g === g)).slice(0, 80).map(([k, v]) => h('div.tarea', { style: { padding: '8px 10px' } }, boton('', (e) => oye(`/editor/banco/efectos/${k}.opus`, e.currentTarget), { ic: 'play', titulo: T('Oír', 'Listen'), clase: 'redondo' }), h('div', h('b', k.replaceAll('-', ' ')), h('p', v.d.toFixed(1) + ' s')), boton(T('Usar', 'Use'), () => { d.cierra(); usa(k) }, { clase: 'suave' }))))
  const d = ventana(T('Efectos de sonido', 'Sound effects'), buscador(T('Buscar (en inglés): door, whoosh, click…', 'Search: door, whoosh, click…'), (v) => { q = v; pinta() }), elige(grupos.map((k) => [k, GRUPOS_SON[k] ? T(...GRUPOS_SON[k]) : k]), g, (v) => { g = v; q = ''; pinta() }), caja)
  pinta(); return d
}

export function eligeIcono(usa) {
  const caja = h('div.elige.fichas'); let todos = {}
  const pinta = (q = '') => caja.replaceChildren(...Object.entries(todos).filter(([k, v]) => !q || llano(`${k} ${v[1]}`).includes(llano(q))).slice(0, 140).map(([k]) => h('button', { type: 'button', title: k, onclick: () => { d.cierra(); usa(k) }, style: { padding: '11px' } }, icono(k, 24))))
  const d = ventana(T('Elige un icono', 'Pick an icon'), buscador(T('Buscar (en inglés): car, heart, money…', 'Search: car, heart, money…'), pinta), caja)
  fetch('/editor/banco/iconos/iconos.json').then((r) => r.json()).then((x) => { todos = x; pinta() })
  return d
}
/** Pide un archivo del ordenador */
export function sube1(acepta, f) { const e = h('input', { type: 'file', accept: acepta, onchange: () => e.files[0] && intenta(() => f(e.files[0])) }); e.click() }
