// Todo lo que no es el vídeo en bruto: textos, gráficos, marcos, transiciones y la persona recortada.
// `preparar(datos)` lo monta una vez; `pintar(t)` deja la página como tiene que estar en el segundo t y devuelve una firma.
// Si la firma no cambia, el dibujo es el mismo y no hace falta volver a fotografiarlo.
import * as N from './nucleo.js'
import { Cuadros, Persona, Pila } from './base.js'
import { encaje, entre, marco } from './marcos.js'
import { luz } from './piezas/fondos.js'
import { subtitulos } from './subtitulos.js'
import { reposo, transiciones } from './transiciones.js'
const { crea, curva, lim, muelle, pon } = N
const PIEZAS = ['titulos', 'datos', 'papel', 'mapas', 'pantallas', 'social', 'trazos', 'producto', 'finales', 'fondos']
const raiz = document.getElementById('lienzo')
const version = new URL(import.meta.url).search // el Estudio lo cambia para que no se quede nada viejo

// Una escena puede ir en otro tono de la misma paleta: [fondo, letra, acento, segundo acento]
const COLOR_CIFRA = new Set(['precio', 'dato', 'numeral', 'anillo']) // y en estas, el de la cifra: el texto que la acompaña sigue con el suyo
const COLOR_SUYO = new Set(['capitulo', 'fondo', 'nota', 'sello', 'marca', 'icono', 'cierre']) // en estas, `color` es el del papel, el fondo o la tinta
const TONOS = { acento: ['--c-acento', '--c-sobre', '--c-sobre', '--c-tinta'], acento2: ['--c-acento2', '--c-sobre2', '--c-sobre2', '--c-tinta'], papel: ['--c-papel', '--c-negro', '--c-acento-papel', '--c-acento'], oscuro: ['--c-negro', '--c-papel', '--c-acento-oscuro', '--c-acento2'] }
let turno = 0, iconos
window.preparar = async (datos, video) => {
  const mio = ++turno
  const { ancho, alto, W, H, zona, fps, estilo } = datos
  // Hojas y letras del estilo
  const hojas = [...(estilo.hojas || [])]
  document.querySelectorAll('link[data-estilo]').forEach((l) => hojas.includes(l.dataset.estilo) || l.remove())
  await Promise.all(hojas.filter((u) => !document.querySelector(`link[data-estilo="${u}"]`)).map((u) => new Promise((ok, mal) => {
    const l = Object.assign(document.createElement('link'), { rel: 'stylesheet', href: u + version, onload: ok, onerror: () => mal(Error('No se puede leer ' + u)) })
    l.dataset.estilo = u; document.head.append(l)
  })))
  // Letras: las del estilo y las de la marca. El resto del catálogo no se baja
  for (const f of datos.marca?.fuentes || []) if (![...document.fonts].some((x) => x.family.replace(/["']/g, '') === f.nombre)) document.fonts.add(new FontFace(f.nombre, `url(${f.archivo})`))
  const familias = new Set(['titulo', 'texto', 'mano', 'mono', 'serif'].map((k) => estilo.vars[`--${k}`]?.replace(/["']/g, '')).filter(Boolean))
  await Promise.all([...document.fonts].filter((f) => familias.has(f.family.replace(/["']/g, ''))).map((f) => f.load().catch(() => {})))
  const modulos = await Promise.all([...PIEZAS.map((p) => `/editor/capa/piezas/${p}.js`), ...(estilo.modulos || []), ...(datos.modulos || [])].map((u) => import(u + version)))
  const tipos = Object.assign({}, ...modulos.map((m) => m.default))
  if (mio !== turno) return false // ha llegado otro cambio mientras se cargaba este

  raiz.replaceChildren()
  raiz.className = `estilo-${estilo.id} f${W > H ? 'h' : W === H ? 'c' : 'v'} ${estilo.clase || ''}`
  raiz.style.cssText = `width:${W}px;height:${H}px;transform:scale(${ancho / W})`
  for (const k in estilo.vars) raiz.style.setProperty(k, estilo.vars[k])
  const capaPlanos = crea('capa planos'), detras = crea('capa detras'), delante = crea('capa delante'), velo = crea('capa velo'), encima = crea('capa encima')
  raiz.append(capaPlanos, detras, delante, velo, encima)

  const F = video ? new Pila(video, datos.capas, datos.insertos) : new Cuadros()
  const mov = { tipo: 'muelle', f: 2.6, z: 0.62, paso: 0.05, fps: 0, sale: 0.16, ...estilo.mov }
  const tapan = []
  const ctx = {
    ...N, W, H, zona, fps, estilo, mov, F, datos, marca: datos.marca || {}, idioma: datos.idioma || 'es', movil: H > W,
    /** Tiempo a saltos en los estilos hechos «a mano». */
    tq: (t) => (mov.fps ? Math.floor(t * mov.fps + 1e-3) / mov.fps : t),
    /** Entrada con el carácter del estilo: 0 antes de empezar, 1 al acabar (y a veces un poco más de 1). `i`: turno en una serie. */
    entra(t, i = 0, vel = 1) {
      t = (t - i * mov.paso) * vel
      if (mov.fps) t = Math.floor(t * mov.fps + 1e-3) / mov.fps + (t >= 0 ? 0.5 / mov.fps : 0)
      if (t <= 0) return 0
      return mov.tipo === 'seco' ? Math.min(1, Math.ceil(t * fps) / 2) : mov.tipo === 'suave' ? curva.sale5(t / (mov.dura || 0.7)) : muelle(t, mov.f, mov.z)
    },
    /** Lo que ocupan las demás piezas con letra: [{ e, c: [x0, y0, x1, y1] }, …]. Se sabe cuando ya está todo colocado: al pintar. */
    tapan: (e) => tapan.filter((x) => x.e !== e),
    /** De 1 a 0 al final del elemento. */
    fin: (t, e, d = mov.sale) => (e.queda ? 1 : 1 - curva.entra(N.rampa(t, e.dura - d, e.dura))),
    /** El hueco de pantalla de una pieza: el panel que deje libre su plano, la escena entera o la zona segura. */
    hueco(e) {
      const p = planoDe(e), R = { x: zona.izq, y: zona.arriba, w: zona.der - zona.izq, h: zona.abajo - zona.arriba }
      if (enPanel(e, p)) return { ...p.m.panel, panel: true }
      if (e.enPlano || p?.clase === 'escena') { // sin vídeo detrás se puede ser más grande; se respeta el sitio de los subtítulos
        R.escena = true; R.sola = !!e.enPlano || !p.e || p.e.tipo === 'fondo' // sola: detrás no hay nada que tapar
        if (W < H) { R.x = Math.max(56, (W - 940) / 2); R.w = W - 2 * R.x }
        const y = !e.sin_subtitulos && conSub(e) ? ySub(p) - 50 : zona.abajo
        if (y > zona.arriba + H * 0.3) R.h = y - zona.arriba
      }
      return R
    },
    /** Lo que mide una pieza en un hueco de ese ancho: todo va en `em`, así que esto es su escala. */
    unidad: (w, e = {}) => 40 * lim(w / 900, 0.5, 1.3) * (e.escala ?? 1),
    /** Un color como se escriba: `#ff5a36`, `#f53` o uno del estilo (acento, acento2, tinta, papel, fondo). */
    color: (c) => (/^#\w{3}$/.test(c) ? '#' + [...c.slice(1)].map((x) => x + x).join('') : estilo.vars['--' + c] || c),
    /** Los textos sueltos van más grandes cuando detrás solo hay un fondo. */
    grande: (e) => (W < H && ctx.hueco(e).sola ? 1.24 : 1),
    /** Una foto o un clip dentro de una pieza. Ocupa el hueco que le des y recorta lo que sobre. */
    medio(x, { entero = false, clase = '' } = {}) {
      const d = typeof x === 'string' ? { imagen: x } : x || {}, n = crea('medio ' + clase + (entero ? ' entero' : ''))
      if (d.mira) n.style.setProperty('--mira', `${d.mira[0] * 100}% ${d.mira[1] * 100}%`)
      if (d.clip) {
        const c = N.lienzo(d.clip.w, d.clip.h), g = c.getContext('2d'); n.append(c)
        return { n, w: d.clip.w, h: d.clip.h, clip: true, pinta: (t, en) => { F.dibuja(g, 'x' + d.clip.k, 0, 0, c.width, c.height); return `v${d.clip.k}#${Math.round((en + t) * fps)}` } }
      }
      if (!d.imagen) { n.classList.add('sin'); return { n, w: 3, h: 4, pinta: () => '' } }
      const im = new Image(); im.src = d.imagen; n.append(im)
      const m = { n, im, w: 3, h: 4, pinta: () => '' }
      m.espera = im.decode().then(() => { m.w = im.naturalWidth; m.h = im.naturalHeight }, () => { throw Error(`No se puede leer la imagen ${decodeURIComponent(d.imagen)}`) })
      return m
    },
    /** Un icono de la colección (editor/banco/iconos), por su nombre en inglés. */
    async icono(nombre, clase = '') {
      const todos = await (iconos ??= fetch('/editor/banco/iconos/iconos.json').then((r) => r.json())), k = String(nombre).toLowerCase().replace(/[ _]/g, '-')
      const h = todos[k] || Object.entries(todos).find(([a, v]) => a.includes(k) || v[1].split(' ').includes(k))?.[1]
      if (!h) throw Error(`No existe el icono «${nombre}». Búscalo con: vc iconos ${nombre}`)
      return N.svg(h[0].replace(/\/>/g, ' pathLength="1"/>'), { viewBox: '0 0 24 24', class: 'icono ' + clase, fill: 'none', stroke: 'currentColor', 'stroke-width': 2, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' })
    },
    /** Una caja colocada: `n` se queda quieta y `d` es lo que se anima. */
    caja(e, clase, { pos = 'arriba', alinea = 'centro', ancho: an, html = '' } = {}) {
      const R = ctx.hueco(e), n = crea('el caja ' + clase), d = crea('dentro', html)
      let p = e.pos ?? (R.panel || R.sola ? 'centro' : pos), al = e.alinea ?? alinea
      let { x, y, w, h } = R
      if (Array.isArray(p)) { [x, y] = p; w = e.ancho ?? zona.der - x; h = H - y; p = 'arriba'; al = e.alinea ?? 'izq' }
      else if (typeof p === 'number') { y = p; h = H - y; p = 'arriba' }
      else if (e.ancho ?? an) { const q = Math.min(w, e.ancho ?? an); x += al === 'centro' ? (w - q) / 2 : al === 'der' ? w - q : 0; w = q }
      n.style.cssText = `left:${x}px;top:${y}px;width:${w}px;height:${h}px;justify-content:${{ arriba: 'flex-start', centro: 'center', medio: 'center', abajo: 'flex-end' }[p] ?? 'flex-start'};align-items:${{ izq: 'flex-start', centro: 'center', der: 'flex-end' }[al]};text-align:${{ izq: 'left', centro: 'center', der: 'right' }[al]};font-size:${ctx.unidad(w, e) * (R.escena && W < H && !e.escala ? 1.26 : 1)}px`
      n.append(d)
      return { n, d, w, h, al }
    },
    /** Entrada y salida normales de una pieza entera. */
    aparece(n, e, t, { desde = 0.8, sube = 0, ya = e.ya } = {}) {
      const k = ya ? 1 : ctx.entra(t), f = ctx.fin(t, e)
      n.style.opacity = pon(Math.min(lim(k * 3), f)); n.style.transform = `translateY(${pon((1 - k) * sube + (1 - f) * -20, 1)}px) scale(${pon(N.mezcla(desde, 1, k) * (0.96 + 0.04 * f), 4)})`
      return pon(k, 3) + '/' + pon(f)
    },
    /** Los colores que tocan: los del estilo o los del tono de la escena. */
    vars(e) {
      const V = estilo.vars, T = tonoDe(e)
      if (!T) return V
      const [f, t, a, a2] = TONOS[T] || (() => { throw Error(`No existe el tono «${T}». Hay: ${Object.keys(TONOS).join(', ')}`) })()
      return { ...V, '--fondo': V[f], '--tinta': V[t], '--acento': V[a], '--acento2': V[a2], '--papel': V[f] }
    },
  }

  // ---- Los planos que hay que componer aquí: con marco, con transición, con la persona tocada o dibujados enteros
  const final = datos.fotogramas / fps
  const planos = datos.planos.map((p) => ({ ...p, m: marco(p.marco, ctx), dom_: (i) => p.dom.some(([a, b]) => i >= a && i < b) }))
  const claro = /\bclaro\b/.test(estilo.clase), dePapel = claro && !/\bvivo\b/.test(estilo.clase) // los que ya son de papel no cambian de letra encima de otro papel
  const tonoFondo = (e) => e.tono ?? (e.tipo !== 'fondo' ? null : /^(papel|cuaderno)$/.test(e.fondo) && !dePapel ? 'papel' : e.fondo === 'foto' && claro ? 'oscuro' : null)
  const planoEn = (t) => planos.find((p) => t < p.en + p.nf / fps - 1e-6) || planos.at(-1)
  const planoDe = (e) => planoEn(e.en + Math.min(e.dura, 1) / 2)
  const conSub = (e) => datos.subtitulos?.grupos?.some((g) => g.en < e.en + e.dura - 0.1 && g.fin > e.en + 0.1)
  const ySub = (p) => p?.m?.sub ?? p?.sub ?? datos.subtitulos.y
  const enPanel = (e, p) => e.panel !== false && e.pos === undefined && !e.detras && !e.enPlano && p?.m?.panel
  // Lo que hay detrás del vídeo cuando no llena la pantalla: el fondo del estilo, o el que diga el marco
  const telonDe = (p) => ({ tipo: 'fondo', ...(p.m.fondo ? (typeof p.m.fondo === 'object' ? p.m.fondo : /^#/.test(p.m.fondo) ? { fondo: 'liso', color: p.m.fondo } : { fondo: p.m.fondo }) : {}), ...(p.m.tono ? { tono: p.m.tono } : {}), en: p.en, dura: p.nf / fps, enPlano: true })
  // El vídeo va en una tarjeta y la pieza cae fuera: arriba o abajo, encima del papel
  const alLado = (e, m) => {
    if (m.tipo === 'lleno' || e.detras || e.ancho === undefined && Array.isArray(e.pos)) return false
    const y = typeof e.pos === 'number' ? e.pos : Array.isArray(e.pos) ? e.pos[1] : e.pos === 'abajo' ? zona.abajo - 120 : zona.arriba
    return y < m.y - 120 || y >= m.y + m.h
  }
  const sobreTelon = (e, p) => p?.clase === 'toma' && (enPanel(e, p) || (p.persona?.fondo === 'fuera' && p.m.tipo === 'lleno') || alLado(e, p.m))
  // Un dibujo puede ser claro en un estilo oscuro, y al revés: lo que va encima cambia de letra para que se lea
  const porLuz = (l) => (l > 0.62 && !dePapel ? 'papel' : l < 0.3 && claro ? 'oscuro' : null)
  const tonoDe = (e) => { if (e.tono || e.enPlano) return tonoFondo(e); const p = planoDe(e); return p?.clase === 'escena' ? tonoFondo(p.e) ?? porLuz(p.vivo?.luz) : sobreTelon(e, p) ? tonoFondo(telonDe(p)) : null }
  const monta = async (e, i, dentro) => {
    if (!tipos[e.tipo]) throw Error(`No existe la pieza «${e.tipo}». Hay: ${Object.keys(tipos).sort().join(', ')}`)
    if (e.en + e.dura > final - 0.2 && !e.enPlano) { e.dura = final - e.en; e.queda ??= true } // lo que llega al final se queda puesto: si se borra en el último fotograma, al repetirse el vídeo parece un parpadeo
    e.ya ??= e.en <= 0.05 // lo que se ve al empezar el vídeo ya está puesto: el primer fotograma es la portada de casi todas las redes
    for (const k of ['color', 'color2', 'color3']) if (typeof e[k] === 'string') e[k] = ctx.color(e[k])
    let v, pegado
    if (e.pista) pegado = pega(e)
    try { v = await tipos[e.tipo](e, { ...ctx, r: N.azar(`${e.tipo}${i}${e.semilla ?? ''}`), semilla: (e.semilla ?? 0) + (typeof i === 'number' ? i : 500 + +i.slice(1)) * 17 + 3 }) } catch (x) { throw Error(`La pieza «${e.tipo}» del segundo ${pon(e.en)} falla: ${x.message}`) }
    v.n.classList.add('el'); v.n.dataset.i = i // la vista previa de la app sabe así qué se ha tocado
    if (e.enPlano || planoDe(e)?.clase === 'escena' || sobreTelon(e, planoDe(e))) v.n.classList.add('en-escena')
    const T = tonoDe(e); if (T) v.n.classList.add('tono', 'tono-' + T)
    if (e.enPlano) v.luz ??= luz(ctx.vars(e)['--fondo'])
    if (e.clase) v.n.classList.add(...e.clase.split(' '))
    if (e.color && COLOR_CIFRA.has(e.tipo)) v.n.style.setProperty('--acento', e.color)
    else if (e.color && !COLOR_SUYO.has(e.tipo)) { v.n.style.color = e.color; v.n.style.setProperty('--tinta', e.color) }
    if (pegado) { const pinta = v.pinta; pegado.n.append(v.n); dentro.append(pegado.n); v.pinta = (t) => pinta(t) + pegado.mueve(t) } else dentro.append(v.n)
    return { ...v, e }
  }
  /** Lo que va pegado a la cara: dónde se pone al salir y cómo se mueve con ella. */
  const pega = (e) => {
    const p = planoDe(e), q = p.m.tipo === 'lleno' ? null : encaje(p.m, W, H, p.cara), n = crea('capa pegado')
    const ps = e.pista.map(([t, x, y, h]) => (q ? [t, p.m.x + q.x + x * W * q.s, p.m.y + q.y + y * H * q.s, h * H * q.s] : [t, x * W, y * H, h * H]))
    const en = (t) => { let i = ps.findIndex((x) => x[0] >= t); if (i < 0) i = ps.length - 1; if (i < 1) return ps[0].slice(1); const [a, b] = [ps[i - 1], ps[i]], k = lim((t - a[0]) / (b[0] - a[0] || 1)); return [1, 2, 3].map((j) => N.mezcla(a[j], b[j], k)) }
    const [x0, y0, h0] = en(0), solo = { marca: { x: x0, y: y0, w: h0 * 1.02, h: h0 * 1.24 }, pegatina: { x: x0, y: y0 - h0 * 1.15 }, estallido: { x: x0, y: y0 } }[e.tipo]
    if (solo) for (const [k, v] of Object.entries(solo)) e[k] ??= Math.round(v)
    else if (e.pos === undefined && !e.detras) { // al lado que tenga más sitio; si no cabe, encima
      const iz = x0 - h0 * 0.72 - zona.izq, de = Math.min(W - 60, zona.der + 60) - x0 - h0 * 0.72, a = Math.max(iz, de)
      if (a > 250) Object.assign(e, { pos: [Math.round(iz > de ? zona.izq : x0 + h0 * 0.72), Math.round(y0 - h0 * 0.3)], ancho: Math.round(a), alinea: iz > de ? 'der' : 'izq' })
      else Object.assign(e, { pos: [Math.round(lim(x0 - 330, 60, W - 720)), Math.round(y0 - h0 * 1.35 > zona.arriba ? y0 - h0 * 1.35 : y0 + h0 * 0.74)], ancho: 660, alinea: 'centro' })
    }
    return { n, mueve(t) { const [x, y, h] = en(t), s = solo ? h / h0 : 1; n.style.transformOrigin = `${x0}px ${y0}px`; n.style.transform = `translate(${pon(x - x0, 1)}px,${pon(y - y0 + (q ? 0 : p.m.y), 1)}px) scale(${pon(s, 4)})`; return `~${pon(x, 1)},${pon(y, 1)},${pon(s, 3)}` } }
  }
  const toma = (p) => {
    const n = crea('plano toma'), telon = crea('telon'), cuadro = crea('cuadro'), c = N.lienzo(ancho, alto)
    cuadro.append(c); n.append(telon, cuadro)
    return Object.assign(p, { nodo: n, telon, cuadro, c })
  }
  for (const [i, p] of planos.entries()) {
    if (p.clase === 'escena') {
      p.nodo = crea('plano escena'); capaPlanos.append(p.nodo)
      const e = { queda: i === planos.length - 1 || !!planos[i + 1]?.entra, ...p.e, en: p.en, dura: p.nf / fps, enPlano: true } // si lo siguiente entra con una transición, esta escena aguanta puesta hasta que la tapa
      p.vivo = await monta(e, 'p' + i, p.nodo)
      if (!p.vivo.cubre) { // la pieza no llena la pantalla: detrás va el fondo del estilo
        p.fondo = await monta({ tipo: 'fondo', en: e.en, dura: e.dura, enPlano: true, ...(typeof e.fondo === 'string' ? { fondo: e.fondo } : e.fondo || {}), ...(e.tono ? { tono: e.tono } : {}), semilla: i * 5 }, 'p' + i, p.nodo)
        p.nodo.prepend(p.fondo.n); p.vivo.luz = p.fondo.luz
      }
    } else if (p.dom.length || planos[i + 1]?.entra) {
      capaPlanos.append(toma(p).nodo)
      if (p.m.tipo !== 'lleno' || p.persona?.fondo === 'fuera' || planos[i - 1]?.m?.tipo !== 'lleno') p.fondo = await monta(p.m.tipo === 'lleno' && p.persona?.fondo !== 'fuera' && planos[i - 1]?.clase === 'toma' ? { ...telonDe(planos[i - 1]), semilla: planos[i - 1].semilla_ } : { ...telonDe(p), semilla: (p.semilla_ = i * 5) }, 'p' + i, p.telon)
    }
    if (p.nodo) p.nodo.style.zIndex = i
  }
  const hayMascara = datos.mascara?.length
  const persona = hayMascara ? new Persona(ancho, alto) : null, marcoPersona = crea('persona'), capaPersona = crea('capa')
  if (persona) { marcoPersona.append(persona.n); capaPersona.append(marcoPersona); detras.after(capaPersona) }
  const enMascara = (i) => datos.mascara?.some(([a, b]) => i >= a && i < b)

  // Las piezas sueltas
  const orden = datos.elementos.map((e, i) => [e, i]).sort((a, b) => (a[0].capa ?? 0) - (b[0].capa ?? 0))
  const vivos = []
  for (const [e, i] of orden) vivos.push(await monta({ ...e }, i, e.detras ? detras : e.encima ? encima : delante))
  const sub = datos.subtitulos?.grupos?.length ? subtitulos(datos.subtitulos, ctx, Object.assign({}, ...modulos.map((m) => m.voces))) : null
  if (sub) delante.append(sub.n)
  raiz.offsetWidth // que el navegador vea qué letras hacen falta
  await Promise.all([document.fonts.ready, ...[...vivos, ...planos.flatMap((p) => [p.vivo, p.fondo]).filter(Boolean)].map((v) => v.espera)])
  for (const v of [...vivos, ...planos.map((p) => p.vivo).filter(Boolean)]) {
    v.listo?.()
    const h = v.n.classList.contains('caja') && v.d ? v.n.clientHeight : 0
    if (h && !Array.isArray(v.e.pos) && typeof v.e.pos !== 'number' && v.d.offsetHeight > h + 6) v.d.style.zoom = Math.max(0.5, h / v.d.offsetHeight)
  }
  if (mio !== turno) return false

  // ---- Lo que va detrás de la persona tiene que leerse. Se busca la altura y el tamaño con los que menos letras se pierden y, si aun
  // así un renglón queda tapado, ese pasa delante, siempre que no le caiga en la cara
  const COLS = 36, renglones = (n) => [...n.querySelectorAll('.antetitulo, .cuerpo:not(.eco) .linea, .subtitulo')]
  const palabrasDe = (n) => { // el sitio de cada letra, por palabras
    const r = document.createRange(), w = document.createTreeWalker(n, NodeFilter.SHOW_TEXT), s = [[]]
    let de = null
    while (w.nextNode()) {
      const suya = w.currentNode.parentElement.closest('.pa')
      if (suya !== de) { s.push([]); de = suya }
      for (let i = 0; i < w.currentNode.length; i++) {
        if (!w.currentNode.data[i].trim()) { s.push([]); continue }
        r.setStart(w.currentNode, i); r.setEnd(w.currentNode, i + 1)
        const c = r.getBoundingClientRect(); if (c.width) s.at(-1).push([c.left, c.top + c.height * 0.12, c.right, c.bottom - c.height * 0.12].map((v) => v * W / ancho))
      }
    }
    return s.filter((x) => x.length)
  }
  const letrasDe = (n) => palabrasDe(n).flat()
  /** La cabeza, sacada de la silueta, cuando no se ha visto la cara (de perfil, de espaldas). En px. */
  const cabeza = (m) => {
    const filas = m.length / COLS, hay = (j, i) => +m[j * COLS + i] >= 5
    for (let j = 0; j < filas; j++) {
      let r = null
      for (let i = 0, a = -1; i <= COLS; i++) if (i < COLS && hay(j, i)) { if (a < 0) a = i } else if (a >= 0) { if (!r || i - a > r[1] - r[0]) r = [a, i]; a = -1 }
      if (!r || r[1] - r[0] < 2) continue
      let [a, b] = r
      for (let k = j; k < Math.min(filas, j + 6); k++) { while (a > 0 && hay(k, a - 1)) a--; while (b < COLS && hay(k, b)) b++ }
      const w = Math.min(b - a, 13) * W / COLS, x = (a + b) / 2 * W / COLS
      return [x - w / 2, j * H / filas, x + w / 2, j * H / filas + w * 1.35]
    }
    return null
  }
  // Una persona recortada sobre un fondo dibujado se puede poner donde se quiera: baja lo justo para que el título le asome por detrás
  for (const p of planos) {
    if (p.clase !== 'toma' || p.persona?.fondo !== 'fuera' || p.m.tipo !== 'lleno') continue
    const suyos = vivos.filter((v) => v.e.detras && v.e.ocupa && planoDe(v.e) === p), v = suyos.find((v) => v.e.texto && typeof v.e.pos !== 'number' && !Array.isArray(v.e.pos)), c = v && cabeza(v.e.ocupa), ys = v ? letrasDe(v.n) : []
    const baja = p.persona.baja ?? (c && ys.length ? N.lim((zona.arriba + (Math.max(...ys.map((l) => l[3])) - Math.min(...ys.map((l) => l[1]))) * 0.78 - c[1]) / H, 0, 0.36) : 0)
    if (!baja) continue
    p.m = { ...p.m, y: baja * H }
    if (p.cara) p.cara = [p.cara[0], p.cara[1] + baja, p.cara[2]]
    if (p.caras) p.caras = [p.cara]
    for (const v of suyos) { const f = Math.round(baja * v.e.ocupa.length / COLS); v.e.ocupa = '0'.repeat(f * COLS) + v.e.ocupa.slice(0, -f * COLS || undefined) }
  }
  const lineal = (v) => (v <= 0.04 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4), vuelta = (v) => (v <= 0.0031 ? v * 12.92 : 1.055 * v ** (1 / 2.4) - 0.055)
  const enRgb = (s) => { const q = s.match(/-?[\d.]+(?:e-?\d+)?/g).map(Number); return s.startsWith('color(') ? q.slice(0, 3).map((x) => x * 255) : q.slice(0, 3) }
  const lumaDe = (c) => 0.2126 * lineal(c[0] / 255) + 0.7152 * lineal(c[1] / 255) + 0.0722 * lineal(c[2] / 255)
  const aclara = ([r, g, b], k) => { // hacia el blanco sin perder el color: más luz y algo más vivo
    if (!k) return [r, g, b]
    const x = [r, g, b].map((v) => v / 255), hi = Math.max(...x), lo = Math.min(...x), l = (hi + lo) / 2, d = hi - lo, s = d ? d / (1 - Math.abs(2 * l - 1)) : 0
    const h = !d ? 0 : hi === x[0] ? ((x[1] - x[2]) / d + 6) % 6 : hi === x[1] ? (x[2] - x[0]) / d + 2 : (x[0] - x[1]) / d + 4
    const l2 = l + (0.96 - l) * k, s2 = s > 0.12 ? Math.min(1, s * (1 + 0.6 * k)) : s, c = (1 - Math.abs(2 * l2 - 1)) * s2, m = l2 - c / 2, q = c * (1 - Math.abs((h % 2) - 1))
    return [[c, q, 0], [q, c, 0], [0, c, q], [0, q, c], [q, 0, c], [c, 0, q]][Math.floor(h) % 6].map((v) => Math.round((v + m) * 255))
  }
  const con = (n) => { for (let q = n; q; q = q.matches('.antetitulo, .linea, .subtitulo') ? null : q.parentElement) { const f = getComputedStyle(q); if (f.backgroundImage !== 'none' || f.backgroundColor !== 'rgba(0, 0, 0, 0)') return true } return false } // con su propio fondo ya se lee
  const suyas = (l) => (con(l) || !l.querySelector('.pa') ? [l] : [...l.querySelectorAll('.pa')]) // los trozos de un renglón que tienen su color
  const luces = (e, [a, b, c, d]) => { // lo oscuro y lo claro que hay en un trozo de la imagen
    const filas = (e.claro || '').length / COLS, ve = []
    for (let j = Math.max(0, Math.floor(b / H * filas)); j <= Math.min(filas - 1, Math.floor((d - 1) / H * filas)); j++) for (let k = Math.max(0, Math.floor(a / W * COLS)); k <= Math.min(COLS - 1, Math.floor((c - 1) / W * COLS)); k++) ve.push(e.claro[j * COLS + k] / 9)
    ve.sort((x, y) => x - y)
    return ve.length ? [0.15, 0.85].map((q) => lineal(ve[Math.floor(ve.length * q)])) : null
  }
  const junta = (cs) => [Math.min(...cs.map((c) => c[0])), Math.min(...cs.map((c) => c[1])), Math.max(...cs.map((c) => c[2])), Math.max(...cs.map((c) => c[3]))]
  const destaca = (t, luzs) => Math.min(...luzs.map(([o, k]) => Math.max((t + 0.05) / (k + 0.05), (o + 0.05) / (t + 0.05)))) // el contraste de una letra con lo que hay detrás de cada palabra: el peor
  const conSombra = (c, luzs) => destaca(lumaDe(c), luzs) * (lumaDe(c) > 0.3 ? 1.6 : 1) // una letra clara, además, lleva una sombra suave
  const gris = (c) => Math.max(...c) - Math.min(...c) <= 48, pide = (n) => (fina(n) ? 3.6 : 1.9) // una letra fina pide más
  const tinta_ = {}, fina = (n) => { // cuánta tinta lleva la letra: el grosor que dice la tipografía engaña (hay negritas de palo fino y gordas de peso 400)
    const f = getComputedStyle(n), letra = `${f.fontStyle} ${f.fontWeight} 100px ${f.fontFamily}`, T = f.textTransform === 'uppercase' ? 'HOMBRE' : 'nombre', k = T + letra
    if (tinta_[k] === undefined) {
      const c = new OffscreenCanvas(460, 170).getContext('2d'); c.font = letra
      const m = c.measureText(T); c.fillText(T, 10, 120); let s = 0; const d = c.getImageData(0, 0, 460, 170).data; for (let i = 3; i < d.length; i += 4) s += d[i] / 255
      tinta_[k] = s / (m.width * (m.actualBoundingBoxAscent + m.actualBoundingBoxDescent))
    }
    return tinta_[k] < 0.36
  }
  const contorno = (n) => { const f = getComputedStyle(n); return parseFloat(f.webkitTextStrokeWidth) > parseFloat(f.fontSize) * 0.04 } // con su propio contorno se lee en cualquier sitio
  const rotula = (ws, letra) => { // unas palabras, cada una sobre su color: entre dos seguidas el fondo no se corta
    const juntas = (a, b) => a && b && a.n.parentElement === b.n.parentElement
    ws.forEach(({ n, r, g, b }, i) => { const c = `rgb(${r},${g},${b})`; Object.assign(n.style, { color: letra, background: c, boxShadow: `${juntas(ws[i], ws[i + 1]) ? '.55em' : '.12em'} 0 0 ${c}${juntas(ws[i - 1], ws[i]) ? '' : `, -.12em 0 0 ${c}`}`, textShadow: 'none' }) })
  }
  const PIERDE = (l) => (l.length <= 7 ? 0 : 0.13) // en una palabra corta no puede faltar ni una letra; en una larga, una
  const ENLACE = /^(a|al|ante|con|contra|de|del|desde|e|el|en|entre|es|hacia|hasta|la|las|le|les|lo|los|me|mi|más|muy|ni|no|o|para|por|que|se|si|sin|sobre|su|sus|te|tu|tus|un|una|unas|unos|y|an|and|at|by|for|from|in|is|its|my|not|of|on|or|than|that|the|to|with|your)$/i
  const FALTA = (l) => (l.length <= 3 ? 0.18 : l.length <= 7 ? 0.28 : 0.4) // cuánto de una letra se puede tapar sin que haya que adivinarla
  const [ENCOGE, MUEVE, TOPE] = datos.cuadricula ? [2.4, 0.2, 0.9] : [1.1, 0.8, 0.55] // en una portada, que se ve en pequeño, manda el tamaño
  const busca = (v) => {
    const m = v.e.ocupa, filas = m.length / COLS, cara = planoDe(v.e)?.cara, fijo = Array.isArray(v.e.pos) || typeof v.e.pos === 'number'
    const ls = renglones(v.n).map(palabrasDe), todas = ls.flat(2); if (!todas.length) return null
    const y0 = Math.min(...todas.map((c) => c[1])), alto_ = Math.max(...todas.map((c) => c[3])) - y0, cx = (Math.min(...todas.map((c) => c[0])) + Math.max(...todas.map((c) => c[2]))) / 2
    const tapa = ([a, b, c, d]) => {
      let s = 0, n = 0
      for (let j = Math.floor(b / H * filas); j <= Math.floor((d - 1) / H * filas); j++) for (let i = Math.floor(a / W * COLS); i <= Math.floor((c - 1) / W * COLS); i++, n++) s += +(m[j * COLS + i] && i >= 0 && i < COLS ? m[j * COLS + i] : 0)
      return n ? s / n / 9 : 0
    }
    const cr = cara ? [cara[0] * W - cara[2] * H * 0.42, (cara[1] - cara[2] * 0.55) * H, cara[0] * W + cara[2] * H * 0.42, (cara[1] + cara[2] * 0.55) * H] : cabeza(m)
    const enCara = (r) => (cr ? Math.max(0, Math.min(r[2], cr[2]) - Math.max(r[0], cr[0])) * Math.max(0, Math.min(r[3], cr[3]) - Math.max(r[1], cr[1])) / ((cr[2] - cr[0]) * (cr[3] - cr[1])) : 0)
    // Un renglón que pasa delante cae sobre la persona, y ahí no hay cielo que oscurecer: cuánto le falta para leerse con la letra que tiene.
    // Y uno con su propio fondo encima del pelo le corta la cabeza
    const cartel = renglones(v.n).map((l) => suyas(l).some((n) => { const c = enRgb(getComputedStyle(n).color); return con(n) || !contorno(n) && !gris(c) && lumaDe(c) <= 0.3 })) // un azul o un rojo acabará en su cartela
    const letras = renglones(v.n).map((l) => suyas(l).filter((n) => !con(n) && !contorno(n)).map((n) => { const c = enRgb(getComputedStyle(n).color); return [pide(n), gris(c) ? [c, [255, 255, 255], [11, 12, 14]] : [c, aclara(c, 0.3)]] }))
    const delante_ = (i, pon) => {
      const cs = ls[i].map((l) => junta(l.map(pon))), [a, b, c, d] = junta(cs)
      const pelo = cara ? [cara[0] * W - cara[2] * H * 0.45, (cara[1] - cara[2] * 0.95) * H, cara[0] * W + cara[2] * H * 0.45, (cara[1] - cara[2] * 0.5) * H] : null, luzs = cs.map((c) => luces(v.e, c)).filter(Boolean)
      const corta = pelo && cartel[i] && Math.min(c, pelo[2]) > Math.max(a, pelo[0]) && Math.min(d, pelo[3]) - Math.max(b, pelo[1]) > 0.25 * (pelo[3] - pelo[1]) ? 0.4 : 0
      const falta = ([meta, cs]) => { const f = 1 - Math.max(...cs.map((c) => conSombra(c, luzs))) / meta; return f > 0.2 && !gris(cs[0]) ? (meta > 2 ? 0.2 : 0.12) : f } // si es de color y no se lee, llevará su propio fondo
      return corta + (luzs.length ? Math.max(0, ...letras[i].map(falta)) : 0)
    }
    const ys = conSub(v.e) ? ySub(planoDe(v.e)) : null // que no pise los subtítulos
    const altos = ls.map((ps) => ps.length ? [Math.min(...ps.flat().map((c) => c[1])), Math.max(...ps.flat().map((c) => c[3]))] : null)
    // Si se monta con los subtítulos, se bajan ellos cuando caben debajo; si no, cuesta
    const conLosSub = (as) => { const cae = as.filter((a) => a && a[1] > ys - 85 && a[0] < ys + 85).length, abajo = Math.max(...as.filter(Boolean).map((a) => a[1])); return ys === null || !cae ? [0] : abajo + 158 <= zona.abajo ? [0.12, abajo + 38] : [cae * 0.9] }
    const renglon = altos.filter(Boolean).reduce((a, [y, z]) => a + z - y, 0) / Math.max(1, altos.filter(Boolean).length)
    // Las letras altísimas (las estrechas de cartel) siguen siendo enormes al encogerlas: solo cuesta lo que baje de un buen tamaño
    const sobra = datos.cuadricula ? 1 : Math.max(1, renglon / 170), encoge = (s) => Math.max(0, 1 - s * sobra) * ENCOGE + (sobra > 1 ? (1 - s) * 0.4 : 0)
    const TALLAS = [1, 0.88, 0.76, 0.64, 0.54].filter((s) => s > 0.7 || renglon * s > 110)
    let mejor = null
    for (const s of fijo ? [1] : [...new Set([...TALLAS, 0.64])]) for (let y = fijo ? y0 : zona.arriba; y <= (fijo ? y0 : Math.min(H * 0.72, zona.abajo) - alto_ * s); y += 24) {
      const pon_ = (c) => [cx + (c[0] - cx) * s, y + (c[1] - y0) * s, cx + (c[2] - cx) * s, y + (c[3] - y0) * s], [pisa_, sub] = conLosSub(altos.map((a) => a && a.map((v) => y + (v - y0) * s)))
      let coste = encoge(s) + Math.abs(y - y0) / H * MUEVE + pisa_, juega = false, perdido = 0
      const sale = ls.map((ps, i) => {
        if (!ps.length) return false
        let van = 0, mal = false
        for (const l of ps) { // se lee si a ninguna palabra le faltan letras
          const ks = l.map((c) => tapa(pon_(c))), t = ks.filter((k) => k > FALTA(l)).length / l.length + (l.length > 3 && ks[0] > FALTA(l) ? 0.12 : 0)
          juega ||= ks.some((k) => k > 0.12)
          mal ||= t > PIERDE(l); van = Math.max(van, t)
        }
        if (!mal) { coste += van * 5; return false }
        const l = ps.flat(), r = pon_([Math.min(...l.map((c) => c[0])), Math.min(...l.map((c) => c[1])), Math.max(...l.map((c) => c[2])), Math.max(...l.map((c) => c[3]))])
        if (fijo || enCara(r) > 0.12) { coste += 2 + van; perdido = Math.max(perdido, van); return false }
        coste += 0.4 + delante_(i, pon_); return true
      })
      if (juega) coste -= 0.15
      if (!mejor || coste < mejor.coste - 1e-6) mejor = { coste, s, y, y0, sale, perdido, sub }
    }
    // Partido por la cara: los primeros renglones detrás de la cabeza y los demás delante, en el pecho. Solo si son grandes para el hueco que
    // queda en medio y el corte tiene sentido: «una discusión en un [cara] puente» no hay quien lo lea de una vez
    const cuelga = (k) => ENLACE.test(renglones(v.n)[k - 1].textContent.trim().split(/\s+/).at(-1))
    if (!fijo && cr) for (const s of TALLAS) for (let k = 1; k < ls.length; k++) {
      if (!altos[k] || !altos.slice(0, k).some(Boolean)) continue
      const y2 = cr[3] + 18, corte = altos[k][0], finB = y2 + (Math.max(...altos.slice(k).filter(Boolean).map((a) => a[1])) - corte) * s
      const arriba = altos.slice(0, k).filter(Boolean), altoA = (Math.max(...arriba.map((a) => a[1])) - y0) * s
      if (finB > zona.abajo - (ys === null ? 0 : 158)) continue
      for (let y = zona.arriba; y <= y2 - altoA; y += 16) {
        const pon_ = (c) => [cx + (c[0] - cx) * s, y + (c[1] - y0) * s, cx + (c[2] - cx) * s, y + (c[3] - y0) * s]
        const aire = (y2 - y - altoA) / (renglon * s)
        let coste = 0.3 + encoge(s) + (y2 - y - altoA) / H * 0.25 + Math.max(0, aire - 1.4) * 0.3 + (cuelga(k) ? 0.4 : 0), juega = false, mal = false
        for (const ps of ls.slice(0, k)) for (const l of ps) {
          const ks = l.map((c) => tapa(pon_(c))), t = ks.filter((k) => k > FALTA(l)).length / l.length + (l.length > 3 && ks[0] > FALTA(l) ? 0.12 : 0)
          juega ||= ks.some((k) => k > 0.12); mal ||= t > PIERDE(l); coste += t * 5
        }
        if (mal) break
        if (juega) coste -= 0.15
        const [pisa_, sub] = conLosSub([[y2, finB]]); coste += pisa_
        for (let i = k; i < ls.length; i++) if (altos[i]) coste += delante_(i, (c) => [cx + (c[0] - cx) * s, y2 + (c[1] - corte) * s, cx + (c[2] - cx) * s, y2 + (c[3] - corte) * s])
        if (!mejor || coste < mejor.coste - 1e-6) mejor = { coste, s, y, y0, sale: ls.map((ps, i) => i >= k && ps.length > 0), perdido: 0, sub, salto: y2 - (y + (corte - y0) * s) }
      }
    }
    return mejor
  }
  const sinLeer = {}
  for (const v of [...vivos]) {
    const q = v.e.detras && v.e.ocupa && v.e.texto ? busca(v) : null
    if (!q) continue
    if (q.coste > (q.salto ? Math.max(TOPE, 0.68) : TOPE) && !Array.isArray(v.e.pos) && typeof v.e.pos !== 'number') { // detrás no luce: poca pared libre o demasiada cabeza. Va delante, y el bucle de abajo le busca sitio
      const o = await monta({ ...v.e, detras: false }, +v.n.dataset.i, delante)
      if (mio !== turno) return false
      o.listo?.(); v.n.remove(); vivos[vivos.indexOf(v)] = o; continue
    }
    const mueve = (x) => {
      if (q.s < 1) x.d.style.zoom = (parseFloat(x.d.style.zoom) || 1) * q.s
      const ys = renglones(x.n).flatMap(letrasDe).map((c) => c[1])
      if (ys.length) x.n.style.top = (parseFloat(x.n.style.top) || 0) + q.y - Math.min(...ys) + 'px'
    }
    if (q.y !== q.y0 || q.s < 1) mueve(v)
    if (q.sub) for (const p of planos) if (p.en < v.e.en + v.e.dura - 0.1 && p.en + p.nf / fps > v.e.en + 0.1) p.sub = q.sub
    if (q.perdido) sinLeer[`${v.e.tipo} «${N.llano(v.e.texto).slice(0, 30)}»`] = v.e.en
    if (!q.sale.some(Boolean)) continue
    const o = await monta({ ...v.e }, +v.n.dataset.i, delante)
    if (mio !== turno) return false
    o.listo?.(); o.d.style.zoom = v.d.style.zoom; o.n.style.top = (parseFloat(v.n.style.top) || 0) + (q.salto || 0) + 'px'
    const a = renglones(v.n), b = renglones(o.n)
    q.sale.forEach((s, i) => { (s ? a : b)[i].style.visibility = 'hidden' })
    o.aparte = !!q.salto; vivos.push(o)
    // Lo que queda por debajo de la cara cae sobre el cuerpo, no sobre el fondo: cada trozo coge la letra que se lee ahí
    if (o.aparte && o.e.claro) for (const l of b) {
      const luzs = l.style.visibility === 'hidden' ? [] : palabrasDe(l).map((p) => luces(o.e, junta(p))).filter(Boolean)
      const fondos = [] // un azul o un rojo sobre una chaqueta: con su propio fondo
      if (luzs.length) for (const n of suyas(l).filter((n) => !con(n) && !contorno(n))) {
        const c = enRgb(getComputedStyle(n).color), meta = pide(n), lee = (x) => conSombra(x, luzs)
        const otros = destaca(lumaDe(c), luzs) >= meta || lee(c) >= meta ? [gris(c) || meta < 2 ? c : aclara(c, 0.3)] : gris(c) ? [[255, 255, 255], [11, 12, 14]] : [0.15, 0.3].map((k) => aclara(c, k)), x = otros.find((x) => lee(x) >= meta) || [c, ...otros].reduce((a, b) => (lee(b) > lee(a) ? b : a))
        if (!gris(c) && lee(x) < meta * 0.8) fondos.push({ n, r: c[0], g: c[1], b: c[2] })
        else Object.assign(n.style, { color: `rgb(${x})`, textShadow: lumaDe(x) <= 0.3 ? 'none' : meta > 2 ? '0 0 .07em rgba(0,0,0,.7), 0 0 .22em rgba(0,0,0,.55), 0 0 .7em rgba(0,0,0,.5)' : '0 .02em .08em rgba(0,0,0,.4), 0 0 .5em rgba(0,0,0,.5)' })
      }
      if (fondos.length) rotula(fondos, lumaDe([fondos[0].r, fondos[0].g, fondos[0].b]) > 0.3 ? '#0b0c0e' : '#fff')
    }
  }

  // ---- Letras claras sobre un cielo claro no se leen: mientras dura el título, se oscurece lo que hay detrás de la persona (y al revés)
  for (const v of [...vivos]) {
    const e = v.e, filas = (e.claro || '').length / COLS
    if (!e.detras || v.n.parentElement !== detras || !e.ocupa || !filas || !e.texto || planoDe(e)?.persona?.fondo) continue
    let negro = 0, blanco = 0
    const alturas = [], ws = []
    for (const o of [v, ...vivos.filter((x) => x !== v && !x.aparte && x.e.texto === e.texto && x.e.en === e.en && x.e.detras)]) for (const l of renglones(o.n)) {
      const f = getComputedStyle(l), tapada = o.n.parentElement === detras // el renglón que ha pasado delante es del mismo título: se arregla a la vez y con la misma cuenta
      if (l.style.visibility === 'hidden' || con(l)) continue
      const ves = palabrasDe(l).map((p) => p.flatMap(([a, b, c, d]) => { const i = Math.floor((a + c) / 2 / W * COLS), s = []; if (i >= 0 && i < COLS) for (let j = Math.max(0, Math.floor(b / H * filas)); j <= Math.min(filas - 1, Math.floor((d - 1) / H * filas)); j++) if (!tapada || +e.ocupa[j * COLS + i] < 5) s.push(e.claro[j * COLS + i] / 9); return s }).sort((a, b) => a - b)).filter((s) => s.length)
      if (!ves.length) continue
      // Lo peor de cada palabra: media palabra sobre un tejado no se arregla con el cielo de la otra media
      const oscuro = Math.min(...ves.map((s) => s[Math.floor(s.length * 0.15)])), claro = Math.max(0.01, ...ves.map((s) => s[Math.floor(s.length * 0.85)])), meta = fina(l) ? 3.6 : 2.8
      for (const n of suyas(l).filter((n) => !con(n) && !contorno(n))) {
        const [r, g, b] = getComputedStyle(n).color.match(/[\d.]+/g).map(Number), t = 0.2126 * lineal(r / 255) + 0.7152 * lineal(g / 255) + 0.0722 * lineal(b / 255)
        // Cuánto hay que oscurecer lo de detrás para que se lea como letra clara, o cuánto aclararlo para que se lea como letra oscura
        ws.push({ n, r, g, b, t, claro, meta, gris: Math.max(r, g, b) - Math.min(r, g, b) <= 48, pide: [Math.max(0, 1 - vuelta(Math.max(0, (t + 0.05) / meta - 0.05)) / claro), t > 0.3 ? 9 : Math.max(0, (vuelta(Math.min(0.9, (t + 0.05) * meta - 0.05)) - oscuro) / Math.max(1 - oscuro, 0.05))], deNegra: Math.max(0, (0.36 - oscuro) / Math.max(1 - oscuro, 0.05)) })
      }
      for (const c of letrasDe(l)) alturas.push(c[1] / H * 100, c[3] / H * 100)
    }
    if (!ws.length) continue
    const mas = (l, f) => Math.max(0, ...l.map(f)), claras = ws.filter((w) => w.t > 0.3), otras = ws.filter((w) => w.t <= 0.3)
    const todo = mas(ws, (w) => w.pide[0]), deNegro = claras.length && claras.every((w) => w.gris) ? Math.max(mas(claras, (w) => w.deNegra), mas(otras, (w) => w.pide[1])) : 9
    // Las cuatro maneras, de menos a más tocar la imagen: la letra blanca, en negro si detrás hay cielo; oscurecer; aclarar; o, si el título
    // mezcla letra clara y de un color oscuro (blanco y rojo), oscurecer y darle a la de color su propio fondo
    const como = [[deNegro < (otras.length ? 0.55 : 0.2) ? deNegro * 1.5 + 0.12 : 9, 'negra'], [todo <= 0.52 ? todo : 5 + todo, 'oscurece'], [claras.length ? 9 : mas(ws, (w) => w.pide[1]) * 1.3, 'aclara'],
      [otras.length ? mas(claras, (w) => w.pide[0]) + 0.3 : 9, 'cartela']].sort((a, b) => a[0] - b[0])[0][1]
    if (como === 'negra') { for (const w of claras) Object.assign(w.n.style, { color: '#0b0c0e', textShadow: 'none' }); blanco = deNegro }
    else if (como === 'aclara') blanco = mas(ws, (w) => w.pide[1])
    else if (como === 'oscurece') negro = todo
    else {
      negro = mas(claras, (w) => w.pide[0])
      const letra = claras[0] ? `rgb(${claras[0].r},${claras[0].g},${claras[0].b})` : '#fff'
      rotula(otras, letra)
    }
    // Si ni oscureciendo del todo llega (un dorado sobre un cielo gris), la letra se aclara lo justo sin dejar de ser de su color
    if (negro > 0.52) for (const { n, r, g, b, claro, meta, pide } of claras.length ? claras : ws) if (pide[0] > 0.52) n.style.color = `rgb(${aclara([r, g, b], [0.1, 0.2, 0.3].find((k) => (lumaDe(aclara([r, g, b], k)) + 0.05) / (lineal(claro * 0.48) + 0.05) >= meta) ?? 0.4)})`
    const a = Math.min(0.52, Math.max(negro, blanco)); if (a < 0.07) continue
    const n = crea('capa'), corte = (x) => planos.some((p) => Math.abs(p.en - x) < 0.07) || x > final - 0.07, de = e.en < 0.05 || corte(e.en), a_ = corte(e.en + e.dura)
    // Solo a la altura del título, y se va borrando: toda la imagen apagada parece un error. Si el título está arriba, llega hasta el borde. Con
    // el negro o el papel del estilo, que un gris neutro sobre un cielo parece suciedad
    n.style.color = negro >= blanco ? 'var(--negro, #000)' : 'var(--papel, #fff)'; detras.prepend(n)
    const tinte = enRgb(getComputedStyle(n).color), tono = (k) => `rgba(${tinte},${k})`, y0 = Math.min(...alturas) - 2, y1 = Math.max(...alturas) + 2, SUAVE = [[0, 1], [5, 0.86], [11, 0.5], [17, 0.17], [23, 0]]
    n.style.background = `linear-gradient(${[...(y0 < 34 ? [] : SUAVE.map(([d, k]) => `${tono(k)} ${pon(y0 - d, 2)}%`).reverse()), ...SUAVE.map(([d, k]) => `${tono(k)} ${pon(y1 + d, 2)}%`)].join(',')})`
    vivos.unshift({ n, e: { tipo: 'velo', en: e.en, dura: e.dura, detras: true, firma_: 'velo' }, pinta(t) { const k = pon(a * Math.min(de ? 1 : N.lim(t / 0.3), a_ ? 1 : N.lim((e.dura - t) / 0.25)), 3); n.style.opacity = k; return k } })
  }

  // ---- Un texto sin su sitio en px no tapa ni una cara, ni los subtítulos, ni otro texto: busca el sitio libre más cercano al que le
  // toca (o al de `arriba`, `centro` o `abajo`) y, si no lo hay, se encoge un poco. Con los subtítulos deja aire; si es un título, bajan ellos
  const cajaDe = (n) => { const r = n.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom].map((v) => v * W / ancho) }
  const comun_ = (a, b) => Math.max(0, Math.min(a[2], b[2]) - Math.max(a[0], b[0])) * Math.max(0, Math.min(a[3], b[3]) - Math.max(a[1], b[1]))
  const callan = [] // [de, a, quién]: cuándo no salen los subtítulos
  for (const v of vivos) {
    const e = v.e, p = planoDe(e)
    if (!v.texto || !v.d || e.detras || typeof e.pos === 'number' || Array.isArray(e.pos) || e.pista || p?.clase !== 'toma' || p.m.tipo !== 'lleno' || p.persona?.fondo === 'fuera' || !v.n.classList.contains('caja')) continue
    const q = cajaDe(v.d), alto_ = q[3] - q[1]; if (alto_ < 4 || (q[2] - q[0]) * alto_ > W * H * 0.5) continue
    const rato = (x) => (Math.min(x.en + x.nf / fps, e.en + e.dura) - Math.max(x.en, e.en)) / e.dura, pesa = [] // una cara que solo coincide un momento con el texto pesa menos
    const caras = planos.filter((x) => x.en < e.en + e.dura - 0.25 && x.en + x.nf / fps > e.en + 0.25).flatMap((x) => (x.caras || []).map(([x_, y, h]) => { pesa.push(3 * Math.min(1, 0.35 + 1.3 * rato(x))); return [x_ * W - h * H * 0.42, (y - h * 0.62) * H, x_ * W + h * H * 0.42, (y + h * 0.58) * H] }))
    const cosas = planos.filter((x) => x.cosa && rato(x) > 0.2).map((x) => [x.cosa.map((z, i) => z * (i % 2 ? H : W) + [-20, -44, 20, 30][i]), 1.3 * Math.min(1, 0.35 + rato(x))]) // ni encima ni pegado al producto de una foto
    const quita = [...caras.map((c, i) => [c, pesa[i]]), ...cosas], ys = conSub(e) ? ySub(p) : null, suyos = planos.filter((x) => x.en < e.en + e.dura - 0.1 && x.en + x.nf / fps > e.en + 0.1)
    /** [lo que cuesta, adónde bajan los subtítulos] con el texto de `a` a `b` */
    const conSubs = (a, b) => {
      if (ys === null || b < ys - 70 || a > ys + 210) return [0]
      const baja = b + 58, cabe = ['titular', 'gancho'].includes(e.tipo) && a < ys + 60 && baja + 150 <= zona.abajo && !caras.some((c) => baja < c[3] && baja + 150 > c[1])
      return cabe ? [0.1, baja] : [0.35 + 2 * Math.min(1, 3 * Math.max(0, Math.min(b, ys + 150) - Math.max(a, ys - 20)) / Math.min(b - a, 170))]
    }
    for (const o of vivos) if (o !== v && o.texto && o.d && !o.e.detras && o.e.en < e.en + e.dura - 0.2 && o.e.en + o.e.dura > e.en + 0.2) quita.push([cajaDe(o.d), 1.5])
    const coste = (y, s) => { const w = (q[2] - q[0]) * s, cx = (q[0] + q[2]) / 2, r = [cx - w / 2, y, cx + w / 2, y + alto_ * s]; return quita.reduce((n, [c, k]) => n + k * Math.min(1, 3 * comun_(r, c) / Math.max(1, Math.min(w * alto_ * s, (c[2] - c[0]) * (c[3] - c[1])))), 0) }
    const total = (y, s) => coste(y, s) + conSubs(y, y + alto_ * s)[0]
    // Los subtítulos bajan si caben debajo. Si no cabe ninguno de los dos en otra parte, mientras se lee el texto no salen: dos letras una encima de otra no se leen
    const baja = (y, s) => { const [n, b] = conSubs(y, y + alto_ * s); if (b) for (const x of suyos) x.sub = Math.round(b); else if (n > 0.8) callan.push([e.en, e.en + e.dura, `${e.tipo} «${N.llano(e.texto || e.dice || e.titulo || '').slice(0, 30)}»`]) }
    if (total(q[1], 1) < 0.12) { baja(q[1], 1); continue }
    let mejor = null
    for (const s of [1, 0.86, 0.74]) for (let y = zona.arriba; y <= zona.abajo - alto_ * s; y += 20) { const n = total(y, s) + Math.abs(y - q[1]) / H * 0.7 + (1 - s) * 1.2; if (!mejor || n < mejor.n - 1e-6) mejor = { n, y, s } }
    if (!mejor || mejor.n > total(q[1], 1)) { baja(q[1], 1); continue }
    baja(mejor.y, mejor.s)
    if (mejor.s < 1) v.d.style.zoom = (parseFloat(v.d.style.zoom) || 1) * mejor.s
    v.n.style.top = (parseFloat(v.n.style.top) || 0) + mejor.y - cajaDe(v.d)[1] + 'px'; v.sitio = `@${pon(mejor.y, 0)}×${mejor.s}`
  }

  // ---- Un texto encima de un dibujo: que no se pisen. El texto arriba (o abajo, si se ha pedido), el dibujo pegado a él, y los dos
  // centrados como un solo bloque. Lo que lleva su sitio en px se queda ahí y se aparta el otro
  const ENCIMA = new Set(['sello', 'pegatina', 'marca', 'marca_agua', 'estallido', 'nota']), SUELTAS = new Set(['titular', 'gancho', 'palabra', 'texto', 'cita'])
  const letraDe = (n) => { // las cajas de lo que se lee ahora mismo
    const s = [], r = document.createRange(), w = document.createTreeWalker(n, NodeFilter.SHOW_TEXT)
    while (w.nextNode()) {
      if (!w.currentNode.data.trim() || !w.currentNode.parentElement.checkVisibility({ opacityProperty: true, visibilityProperty: true })) continue
      r.selectNodeContents(w.currentNode)
      for (const c of r.getClientRects()) if (c.width > 2) s.push([c.left, c.top + c.height * 0.16, c.right, c.bottom - c.height * 0.16].map((v) => v * W / ancho))
    }
    return s
  }
  /** Qué parte de la letra de uno cae encima de la del otro. */
  const letraPisada = (a, b) => {
    const area = (l) => l.reduce((n, c) => n + (c[2] - c[0]) * (c[3] - c[1]), 0), x = letraDe(a), y = letraDe(b)
    return x.length && y.length ? x.reduce((n, c) => n + y.reduce((m, d) => m + comun_(c, d), 0), 0) / Math.min(area(x), area(y)) : 0
  }
  for (const p of planos) {
    const b = p.vivo
    if (p.clase !== 'escena' || b.cubre || !b.d || !b.n.classList.contains('caja')) continue
    const B = cajaDe(b.d), hb = B[3] - B[1], en = (v) => cajaDe(v.d), alto_ = (v) => en(v)[3] - en(v)[1]
    if (hb < 4 || (B[2] - B[0]) * hb > W * H * 0.7) continue
    const mal = vivos.filter((v) => v.texto && v.d && !v.e.detras && !v.e.pista && !Array.isArray(v.e.pos) && !ENCIMA.has(v.e.tipo) && v.n.classList.contains('caja') && planoDe(v.e) === p
      && (SUELTAS.has(v.e.tipo) ? v.e.dura > p.nf / fps * 0.6 || comun_(en(v), B) > 0.02 * Math.min((en(v)[2] - en(v)[0]) * alto_(v), (B[2] - B[0]) * hb) : letraPisada(v.n, b.n) > 0.04))
    if (!mal.length || mal.some((v) => mal.some((o) => o !== v && o.e.en < v.e.en + v.e.dura - 0.1 && o.e.en + o.e.dura > v.e.en + 0.1 && (o.e.pos === 'abajo') === (v.e.pos === 'abajo')))) continue
    const px = (v) => typeof v.e.pos === 'number', bajo = mal.filter((v) => v.e.pos === 'abajo' || (px(v) && v.e.pos > (B[1] + B[3]) / 2)), alto = mal.filter((v) => !bajo.includes(v))
    const g = H * 0.028, mide_ = (l) => (l.length ? Math.max(...l.map(alto_)) + g : 0), hA = mide_(alto), hD = mide_(bajo), quieto = p.e.pos !== undefined
    let z0 = zona.arriba, z1 = mal.some((v) => conSub(v.e)) ? ySub(p) - 50 : zona.abajo
    if (alto.some(px)) z0 = Math.max(...alto.filter(px).map((v) => en(v)[3])) + g - hA
    if (bajo.some(px)) z1 = Math.min(...bajo.filter(px).map((v) => en(v)[1])) - g + hD
    if (quieto) { z0 = Math.max(z0, B[1] - hA); z1 = Math.min(z1, B[3] + hD) }
    const s = Math.min(1, (z1 - z0) / (hA + hb + hD)); if (s < 0.6) continue
    const y0 = z0 + (z1 - z0 - (hA + hb + hD) * s) * (alto.some(px) ? 0 : 0.42)
    const pon_ = (v, y) => { if (s < 1) v.d.style.zoom = (parseFloat(v.d.style.zoom) || 1) * s; v.n.style.top = (parseFloat(v.n.style.top) || 0) + y(alto_(v)) - en(v)[1] + 'px'; v.sitio = `${v.sitio || ''}@${pon(en(v)[1], 0)}×${pon(s)}` }
    for (const v of alto) if (!px(v)) pon_(v, (h) => y0 + (hA - g) * s - h)
    if (!quieto) pon_(b, () => y0 + hA * s)
    for (const v of bajo) if (!px(v)) pon_(v, () => y0 + (hA + hb + g) * s)
  }

  // ---- Un producto en 3D se coloca en lo que la letra de su plano deja libre de verdad, sea del tamaño que sea
  const tintaDe = (v) => { // lo que se ve de una pieza: su letra y lo que lleva fondo, sin el aire de los renglones
    const fondos = [...v.d.querySelectorAll('*')].filter((x) => { const c = getComputedStyle(x); return c.backgroundImage !== 'none' || !/^(transparent|rgba\(.*, 0\))$/.test(c.backgroundColor) }).map(cajaDe).filter((c) => c[2] > c[0])
    const l = [...letraDe(v.d), ...fondos]
    return l.length ? [0, 1, 2, 3].map((i) => Math[i < 2 ? 'min' : 'max'](...l.map((c) => c[i]))) : cajaDe(v.d)
  }
  for (const [q, p] of [...planos.map((p) => [p.vivo, p]), ...vivos.map((v) => [v, planoDe(v.e)])]) {
    if (!q?.aparta) continue
    const a_ = q.e.en, b_ = a_ + q.e.dura, suya = [...vivos, ...(q !== p.vivo && p.vivo?.texto && !p.vivo.fondo ? [p.vivo] : [])].filter((v) => v !== q && v.texto && v.d && !v.e.detras && !v.e.encima && !ENCIMA.has(v.e.tipo) && (q === p.vivo ? planoDe(v.e) === p : v.e.en < b_ - 0.2 && v.e.en + v.e.dura > a_ + 0.2))
    const cajas = () => suya.map(tintaDe).filter((c) => c[3] - c[1] > 4).map(([a, b, c, d]) => [a / W, b / H, c / W, d / H]), sub = conSub(q.e) ? ySub(p) / H : 0
    const l = cajas(), falta = q.aparta(l, sub); if (!falta) continue
    const s = Math.max(0.5, 1 - falta / (Math.max(...l.map((c) => c[3])) - Math.min(...l.map((c) => c[1]))))
    for (const v of suya) v.d.style.zoom = (parseFloat(v.d.style.zoom) || 1) * s
    q.aparta(cajas(), sub, true)
  }
  for (const v of vivos) if (v.texto && v.d && !v.e.detras && !v.e.pista) { const c = tintaDe(v); if ((c[2] - c[0]) * (c[3] - c[1]) < W * H * 0.6) tapan.push({ e: v.e, c }) }

  // ---- La tinta roja de un sello, directamente sobre un fondo oscuro, casi no se ve: ahí va más clara. Encima de un papel se queda como está
  for (const v of vivos) {
    const p = planoDe(v.e); if (v.e.tipo !== 'sello' || v.e.color || p?.e.tipo !== 'fondo' || !(p.vivo?.luz < 0.3)) continue
    const c = cajaDe(v.d), [x, y] = [(c[0] + c[2]) / 2, (c[1] + c[3]) / 2]
    if (!vivos.some((o) => o !== v && o.d && o.e.en < v.e.en + v.e.dura - 0.1 && o.e.en + o.e.dura > v.e.en + 0.1 && (([a, b, c, d]) => x > a && x < c && y > b && y < d)(cajaDe(o.d)))) v.d.querySelector('.tinta_').style.color = '#ff5c50'
  }

  // ---- Letra suelta encima del vídeo: donde no contrasta con lo que hay detrás, se aclara lo justo y se pone una penumbra suave debajo
  const tramosDe = (v) => { // trozos de letra sin fondo ni contorno propios: [el nodo que les da el color, su color, sus cajas, el cuerpo]
    const salen = new Map(), w = document.createTreeWalker(v.d, NodeFilter.SHOW_TEXT)
    for (let x = w.nextNode(); x; x = w.nextNode()) {
      let n = x.parentElement; const f = getComputedStyle(n), cuerpo = parseFloat(f.fontSize)
      if (!x.data.trim() || n instanceof SVGElement || f.visibility === 'hidden' || f.display === 'none' || parseFloat(f.webkitTextStrokeWidth) > cuerpo * 0.04 || f.backgroundClip === 'text' || f.webkitTextFillColor !== f.color) continue
      let q = n, propio = false, [v0, v1] = [0, H] // lo que asoma: de una rueda de cifras se ve una, y las demás están ahí escondidas
      for (; q && q !== v.n.parentElement; q = q.parentElement) {
        const g = getComputedStyle(q), a = g.backgroundColor.match(/[\d.]+(?=\)$)/); if (g.backgroundImage !== 'none' || (g.backgroundColor.startsWith('rgb(') || +a > 0.3)) { propio = true; break }
        if (g.overflowY !== 'visible') { const c = q.getBoundingClientRect(); v0 = Math.max(v0, c.top * W / ancho); v1 = Math.min(v1, c.bottom * W / ancho) }
      }
      if (propio) continue
      while (n !== v.n && getComputedStyle(n.parentElement).color === f.color) n = n.parentElement
      const r = document.createRange(); r.selectNodeContents(x)
      const cs = [...r.getClientRects()].map((c) => [c.left, c.top, c.right, c.bottom].map((z) => z * W / ancho)).map(([a, b, c, d]) => [a, Math.max(b, v0), c, Math.min(d, v1)]).filter((c) => c[2] - c[0] > 2 && c[3] - c[1] > 2)
      if (!cs.length) continue
      const y = salen.get(n) || { n, c: enRgb(f.color), cs: [], cuerpo: 0, ps: new Set() }; y.cs.push(...cs); y.ps.add(x.parentElement); y.cuerpo = Math.max(y.cuerpo, cs[0][3] - cs[0][1]); salen.set(n, y)
    }
    return [...salen.values()]
  }
  for (const v of [...vivos]) {
    const e = v.e, filas = (e.claro || '').length / COLS, p = planoDe(e)
    // Cómo está de claro lo que hay detrás de unas letras, casilla a casilla: de media, o en su momento más oscuro
    const detrasDe = (cs, luz_) => cs.flatMap(([a, b, c, d]) => { const s = []; for (let j = Math.max(0, Math.floor(b / H * filas)); j <= Math.min(filas - 1, Math.floor((d - 1) / H * filas)); j++) for (let i = Math.max(0, Math.floor(a / W * COLS)); i <= Math.min(COLS - 1, Math.floor((c - 1) / W * COLS)); i++) s.push(+luz_[j * COLS + i] / 9); return s }).sort((a, b) => a - b)
    if (e.detras || !filas || !v.d || e.pista || v.n.classList.contains('en-escena') || p?.clase !== 'toma' || p.m.tipo !== 'lleno' || p.persona?.fondo) continue
    const ts = tramosDe(v).map((t) => {
      const ve = detrasDe(t.cs, e.claro)
      return ve.length ? { ...t, alta: ve[Math.floor(ve.length * 0.88)], baja: ve[Math.floor(ve.length * 0.12)], pide: t.cuerpo > 130 ? 2.3 : t.cuerpo > 70 ? 2.8 : 3.5 } : null
    }).filter(Boolean)
    if (!ts.length) continue
    const vale = (t, c, a) => { const l = lumaDe(c), hi = lineal(t.alta * (1 - a)); return (l + 0.05) / (hi + 0.05) >= t.pide }
    const oscura = (t) => { const l = lumaDe(t.c); return (lineal(t.baja) + 0.05) / (l + 0.05) >= t.pide } // letra oscura sobre algo claro: ya se lee
    const malas = ts.filter((t) => !vale(t, t.c, 0) && !oscura(t))
    const sobreClaro = e.oscuro && ts.every((t) => { const b = detrasDe(t.cs, e.oscuro); return b[Math.floor(b.length * 0.1)] > 0.55 })
    const sinSombra = () => { for (const n of [v.d, ...v.d.querySelectorAll('*')]) { if (getComputedStyle(n).textShadow !== 'none') n.style.textShadow = 'none'; if (n.classList.contains('cifra') && n.style.filter) n.style.filter = n.style.filter.replace(/drop-shadow\((?:[^()]|\([^()]*\))*\)/g, '').trim() } } // las cifras la llevan en un filtro
    if (!malas.length) { if (sobreClaro && ts.every((t) => lumaDe(t.c) < 0.3)) sinSombra(); continue } // la sombra es para la letra clara: bajo una oscura, sobre algo claro, parece suciedad
    const PASOS = [0, 0.12, 0.24, 0.36, 0.48, 0.6, 0.72, 0.84, 1]
    let a = 0
    for (const t of malas) { // lo que menos se note: un poco de luz en la letra, un poco menos detrás
      let mejor = [9, 0.5]
      for (const s of [0, 0.1, 0.2, 0.3, 0.4, 0.5]) for (const k of PASOS) if (vale(t, aclara(t.c, k), s)) { const n = s * 1.1 + k * 0.8; if (n < mejor[0]) mejor = [n, s]; break }
      a = Math.max(a, mejor[1])
    }
    // Sobre algo claro de verdad (una pared blanca, un producto sobre blanco, el cielo) no se ensucia la imagen: la letra blanca va en negro,
    // y la de color, sobre su color
    if (a >= 0.17 && sobreClaro) {
      sinSombra()
      for (const t of malas) if (gris(t.c)) for (const n of [t.n, ...t.ps]) n.style.color = '#0b0c0e'
      for (const letra of ['#0b0c0e', '#fff']) rotula(malas.filter((t) => !gris(t.c) && lumaDe(t.c) > 0.3 === (letra !== '#fff')).map((t) => ({ n: t.n, r: t.c[0], g: t.c[1], b: t.c[2] })), letra)
      v.sitio = (v.sitio || '') + '~negra'
      continue
    }
    let f = ''
    for (const t of malas) { const k = PASOS.find((k) => vale(t, aclara(t.c, k), a)) ?? 1; if (k) { const c = aclara(t.c, k); for (const n of [t.n, ...t.ps]) n.style.color = `rgb(${c})`; f += `${c};` } }
    v.sitio = (v.sitio || '') + (f && `~${f}`)
    if (a < 0.07) continue
    const xs = malas.flatMap((t) => t.cs), [x0, y0, x1, y1] = [Math.min(...xs.map((c) => c[0])), Math.min(...xs.map((c) => c[1])), Math.max(...xs.map((c) => c[2])), Math.max(...xs.map((c) => c[3]))]
    const w = (x1 - x0) * 1.32 + 150, cy = (y0 + y1) / 2, techo = Math.max(0, ...(p.caras || []).map(([, y, z]) => (y + z * 0.5) * H).filter((y) => y < y0 + 10)) // que no apague una cara
    const h = Math.max((y1 - y0) * 1.12 + 70, Math.min((y1 - y0) * 1.42 + 160, 2 * (cy - techo))), corte = (x) => planos.some((q) => Math.abs(q.en - x) < 0.07) || x > final - 0.07, de = e.en < 0.05 || corte(e.en), al = corte(e.en + e.dura)
    const n = crea('penumbra'), caja_ = [(x0 + x1 - w) / 2, (y0 + y1 - h) / 2, w, h].map((z) => Math.round(z)); v.n.before(n)
    n.style.cssText = `position:absolute;left:${caja_[0]}px;top:${caja_[1]}px;width:${caja_[2]}px;height:${caja_[3]}px;background:radial-gradient(closest-side,#000 0%,rgba(0,0,0,.93) 30%,rgba(0,0,0,.72) 52%,rgba(0,0,0,.4) 72%,rgba(0,0,0,.13) 88%,transparent 100%)`
    vivos.splice(vivos.indexOf(v), 0, { n, e: { tipo: 'velo', en: e.en, dura: e.dura, firma_: 'penumbra' + caja_ }, pinta(t) { const k = pon(a * Math.min(de ? 1 : N.lim(t / 0.3), al ? 1 : N.lim((e.dura - t) / 0.25)), 3); n.style.opacity = k; return k } })
  }

  // ---- Lo que se pinta en cada fotograma
  const marcoEn = (p, t) => {
    const antes = planos[planos.indexOf(p) - 1]
    if (!antes || p.entra || antes.clase === 'escena' || (antes.m.tipo === 'lleno' && p.m.tipo === 'lleno' && antes.m.z === p.m.z) || JSON.stringify(antes.marco) === JSON.stringify(p.marco)) return [p.m, 'q']
    const k = mov.tipo === 'seco' ? 1 : muelle(ctx.tq(t - p.en) + 1 / fps, 1.9, 0.78)
    return [entre(antes.m, p.m, k), pon(k, 4)]
  }
  const sitio = (n, m) => { n.style.left = m.x + 'px'; n.style.top = m.y + 'px'; n.style.width = m.w + 'px'; n.style.height = m.h + 'px'; n.style.transform = m.giro ? `rotate(${m.giro}deg)` : '' }
  const pintaToma = (p, t, que) => {
    const [m, k] = marcoEn(p, t), q = encaje(m, W, H, p.cara), g = p.c.getContext('2d'), lleno = p.m.tipo === 'lleno' && k === 'q'
    sitio(p.cuadro, m)
    p.cuadro.className = 'cuadro ' + (m.clase || '') + (m.sombra > 0.5 ? ' sombra' : '') + (m.borde > 0.5 ? ' borde' : '')
    p.cuadro.style.borderRadius = m.r + 'px'
    Object.assign(p.c.style, { left: q.x + 'px', top: q.y + 'px', width: q.w + 'px', height: q.h + 'px' })
    p.telon.style.display = lleno ? 'none' : ''
    F.dibuja(g, que, 0, 0, ancho, alto)
    const pe = p.persona
    p.c.style.filter = pe?.fondo ? { gris: 'grayscale(1) brightness(.72) contrast(1.05)', desenfoque: 'blur(18px) brightness(.86)', oscuro: 'brightness(.28) saturate(.6)', color: 'grayscale(1) contrast(1.2) brightness(.8)', fuera: 'opacity(0)' }[pe.fondo] || '' : ''
    if (pe?.fondo === 'fuera' || pe?.fondo === 'color') { p.telon.style.display = ''; if (pe.fondo === 'color') { p.c.style.mixBlendMode = 'multiply'; p.telon.style.background = 'var(--acento)' } }
    if (p.fondo && p.telon.style.display !== 'none') p.fondo.pinta(t - p.en)
    return { m, q, firma: `${p.h}#${Math.round(t * fps) - p.f0}${que[0]}${k}` }
  }
  window.necesita = (i) => {
    const p = planos.find((x) => i < x.f0 + x.nf) || planos.at(-1), tr = p.entra && i - p.f0 < p.entra.nf, a = planos[planos.indexOf(p) - 1], s = []
    if (p.clase !== 'escena' && (p.dom_(i) || enMascara(i))) s.push('base')
    if (tr && a && a.clase !== 'escena') s.push('rastro')
    if (enMascara(i)) s.push('mascara')
    if (!s.includes('base') && datos.usa_base?.some(([a, b]) => i >= a && i < b)) s.push('base')
    for (const x of datos.insertos || []) if (i >= x.f0 && i < x.f0 + x.nf) s.push('x' + x.k)
    return s
  }
  window.trae = (i) => (F.trae ? F.trae(i, window.necesita(i)) : null)
  window.fuera = {}; window.avisos = {}; window.letra = {}
  for (const [k, t] of Object.entries(sinLeer)) window.avisos[`la persona tapa ${k} y no se lee`] = t
  for (const [t, , k] of callan) window.avisos[`${k} no deja sitio a los subtítulos y mientras sale no se ven`] = t
  for (const [v, en] of [...planos.map((p) => [p.vivo, p.en]), ...vivos.map((v) => [v, v.e.en])]) if (v?.cortado?.()) window.avisos[`el producto sale cortado en el plano ${(planos.find((p) => en < p.en + p.nf / fps - 0.01) || planos.at(-1)).n}: baja su «zoom», o señala lo que quieras enseñar de cerca con «puntos»`] = pon(en)
  const esc = ancho / W
  const caja = (n) => { const r = n.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom].map((v) => v / esc) }
  const TEXTO = '.pa, .le, .linea, .sub .w, .tx, .cta, .url, .dice, .cifra, .que'
  const rango = document.createRange(), regla = N.lienzo(8, 8).getContext('2d'), huecos = new Map()
  /** Lo que sobra por arriba y por abajo entre la caja de la letra y su tinta: hay fuentes con un tercio de aire. */
  const hueco = (x, dice) => {
    const s = getComputedStyle(x), txt = s.textTransform === 'uppercase' ? dice.toUpperCase() : dice, k = `${s.fontStyle} ${s.fontWeight} 100px ${s.fontFamily}`
    if (!huecos.has(k + txt)) { regla.font = k; const m = regla.measureText(txt), h = m.fontBoundingBoxAscent + m.fontBoundingBoxDescent || 1; huecos.set(k + txt, [Math.max(0, m.fontBoundingBoxAscent - m.actualBoundingBoxAscent) / h, Math.max(0, m.fontBoundingBoxDescent - m.actualBoundingBoxDescent) / h]) }
    return huecos.get(k + txt)
  }
  /** La letra más pequeña de una pieza ya puesta: [px del vídeo, lo que dice]. En un móvil, por debajo de 30 no se lee. */
  const menuda = (n) => {
    const w = document.createTreeWalker(n, NodeFilter.SHOW_TEXT); let r = null
    while (w.nextNode()) {
      const x = w.currentNode.parentElement, txt = w.currentNode.data.trim()
      if (!/[\p{L}\p{N}]{2}/u.test(txt) || !x.offsetWidth || x.closest('.fuente, [data-adorno]') || !x.checkVisibility({ opacityProperty: true, visibilityProperty: true })) continue
      const px = parseFloat(getComputedStyle(x).fontSize) * x.getBoundingClientRect().width / x.offsetWidth / esc
      if (!r || px < r[0]) r = [Math.round(px * 10) / 10, txt.slice(0, 40)]
    }
    return r
  }
  const medidas = new Set()
  const pequena = (nombre, n) => { if (medidas.has(n)) return; medidas.add(n); const r = menuda(n); if (r) window.letra[nombre] = r }
  const mide = (nombre, n, detras) => {
    for (const x of n.querySelectorAll?.(TEXTO) || []) {
      if (getComputedStyle(x).opacity <= 0.2) continue
      const trozos = []
      if (x.querySelector('.rd')) for (const r of x.getClientRects()) trozos.push([r, 0, 0]) // en un número con ruedas cuentan la caja, no las cifras que asoman
      else for (const w = document.createTreeWalker(x, NodeFilter.SHOW_TEXT); w.nextNode();) { // cada trozo con su propia letra: la tilde de la segunda línea no cuenta en la primera
        const y = w.currentNode.parentElement; if (y.closest(TEXTO) !== x || !w.currentNode.data.trim()) continue
        rango.selectNodeContents(w.currentNode); const [ha, hb] = hueco(y, w.currentNode.data)
        for (const r of rango.getClientRects()) trozos.push([r, ha, hb])
      }
      for (const [r, ha, hb] of trozos) {
        const c = { left: r.left, right: r.right, width: r.width, top: r.top + r.height * ha, bottom: r.bottom - r.height * hb }
        const cu = datos.cuadricula // en una portada manda lo que enseña la cuadrícula del perfil, no los botones
        if (cu ? c.left < cu[0] * esc || c.top < cu[1] * esc || c.right > cu[2] * esc || c.bottom > cu[3] * esc : c.width > 1 && ((!detras && (c.left < (zona.izq - (W > H ? 48 : 22)) * esc || c.right > (W > H ? zona.der + 48 : H < W * 1.5 ? W - 34 : c.bottom > H * 0.46 * esc ? Math.max(zona.der, 972) : W - 48) * esc + 3)) || c.top < zona.arriba * esc - 14 || c.bottom > zona.abajo * esc + 14)) window.fuera[nombre] = [c.left, c.top, c.right, c.bottom].map((v) => Math.round(v / esc))
      }
    }
  }
  const pisa = (a, b) => Math.max(0, Math.min(a[2], b[2]) - Math.max(a[0], b[0])) * Math.max(0, Math.min(a[3], b[3]) - Math.max(a[1], b[1]))

  window.pintar = (t) => {
    const i = Math.round(t * fps), firmas = []
    const p = planos.find((x) => i < x.f0 + x.nf) || planos.at(-1), a = planos[planos.indexOf(p) - 1], tr = p.entra && a && i - p.f0 < p.entra.nf
    const opaco = p.clase === 'escena' || p.dom_(i)
    capaPlanos.style.background = opaco ? estilo.vars['--fondo'] : ''
    F.sincroniza?.(t, i)
    velo.removeAttribute('style'); velo.innerHTML = ''; velo.style.opacity = 0
    let geo = null
    for (const x of planos) {
      if (!x.nodo) continue
      const ve = (x === p && (x.clase === 'escena' || x.dom_(i))) || (x === a && tr)
      x.nodo.style.display = ve ? '' : 'none'
      if (!ve) continue
      reposo(x.nodo)
      if (x.clase === 'escena') firmas.push(`${x.h}:${x.fondo ? x.fondo.pinta(t - x.en) : ''}:${x.vivo.pinta(t - x.en)}`)
      else { const r = pintaToma(x, t, x === p ? 'base' : 'rastro'); firmas.push(r.firma); if (x === p) geo = r }
    }
    if (tr) {
      const k = (i - p.f0 + 1) / (p.entra.nf + 1), f = transiciones[p.entra.tipo]
      if (!f) throw Error(`No existe la transición «${p.entra.tipo}». Hay: ${Object.keys(transiciones).join(', ')}`)
      const nadie = { style: {} }
      f(a.nodo || nadie, p.nodo || nadie, k, { W, H, velo, estilo, o: p.entra, semilla: p.f0 + 7 })
      firmas.push(`>${JSON.stringify(p.entra)}${pon(k, 4)}`)
    }
    // La persona, por encima de lo que lleve `detras`
    if (persona) {
      const ve = enMascara(i) && p.clase !== 'escena'
      reposo(capaPersona); capaPersona.style.zIndex = ''
      if (ve && tr) for (const k of ['transform', 'filter', 'clipPath', 'opacity', 'transformOrigin']) capaPersona.style[k] = p.nodo.style[k] // entra con su plano
      marcoPersona.style.display = ve ? '' : 'none'
      if (ve) {
        const pe = p.persona || {}
        ve && persona.pinta(F, 'base', pe.borde ? (pe.borde === true ? 13 : pe.borde) : 0, N.pon ? rgb(pe.color || '#ffffff') : 0)
        const m = geo?.m, q = geo?.q
        if (m) { sitio(marcoPersona, m); marcoPersona.style.overflow = m.salta ? 'visible' : 'hidden'; marcoPersona.style.clipPath = m.salta ? 'inset(-60% 0 0 0)' : ''; marcoPersona.style.borderRadius = m.salta ? '' : m.r + 'px'; Object.assign(persona.n.style, { left: q.x + 'px', top: q.y + 'px', width: q.w + 'px', height: q.h + 'px' }) }
        else { sitio(marcoPersona, { x: 0, y: 0, w: W, h: H }); marcoPersona.style.clipPath = marcoPersona.style.borderRadius = ''; Object.assign(persona.n.style, { left: 0, top: 0, width: W + 'px', height: H + 'px' }) }
        firmas.push(`@${p.h}#${i - p.f0}${JSON.stringify(pe)}`)
      }
    }
    const cajaSub = []
    if (sub) {
      const y = ySub(p), enVideo = p.clase !== 'escena' && (p.m.tipo === 'lleno' ? true : y + 40 > p.m.y && y + 40 < p.m.y + p.m.h), l = p.clase === 'escena' ? p.vivo.luz : p.fondo?.luz
      sub.n.classList.remove('sobre-video', 'sobre-claro', 'sobre-oscuro'); sub.n.classList.add(enVideo ? 'sobre-video' : l > 0.42 ? 'sobre-claro' : 'sobre-oscuro'); sub.n.classList.toggle('sobre-todo', enVideo && p.persona?.fondo === 'fuera')
      const f = sub.pinta(t, y, p.costura && y === p.costura ? H / 2 : 0), g = f && datos.subtitulos.grupos[parseInt(f)], medio = g && (g.en + g.fin) / 2
      const calla = f && callan.some(([a, b]) => (t >= a && t < b) || (medio >= a && medio <= b)); sub.n.style.visibility = calla ? 'hidden' : ''
      if (f && !calla) { firmas.push('s' + (datos.subtitulos.grupos[parseInt(f)]?.palabras.map((w) => w.t + (w.clave ? '*' : '')).join(' ') || '') + (datos.subtitulos.grupos[parseInt(f)]?.quien ?? '') + f.slice(f.indexOf('.'))); mide('subtítulo', sub.n); cajaSub.push(caja(sub.n.firstChild)) }
    }
    if (p.vivo?.texto && !tr && t - p.en > Math.min(0.7, p.nf / fps / 2)) pequena(p.vivo.e.tipo, p.vivo.n)
    const puestas = []
    for (const v of vivos) {
      const l = t - v.e.en, ve = l > -2e-3 && l < v.e.dura - 2e-3 && (!v.e.donde || (v.e.donde === 'video') === (p.clase !== 'escena' && p.m.tipo === 'lleno'))
      v.n.style.display = ve ? '' : 'none'
      if (!ve) continue
      firmas.push(`${v.e.firma_}${v.sitio || ''}:${v.pinta(Math.max(0, l))}`)
      if (v.texto && l > 0.3) {
        const nombre = `${v.e.tipo} «${N.llano(v.e.texto || v.e.dice || v.e.hasta || v.e.titulo || '').slice(0, 30)}»`
        if (l > Math.min(0.7, v.e.dura / 2)) mide(nombre, v.n, v.e.detras), pequena(nombre, v.n) // ya quieto: el rebote de la entrada no cuenta. Lo que va detrás de la persona ocupa todo el ancho a propósito
        const d = caja(v.d || v.n.firstElementChild || v.n), area = Math.max(1, (d[2] - d[0]) * (d[3] - d[1]))
        if (cajaSub[0] && !v.e.detras && pisa(d, cajaSub[0]) > 0.12 * Math.min(area, (cajaSub[0][2] - cajaSub[0][0]) * (cajaSub[0][3] - cajaSub[0][1]))) window.avisos[`${nombre} se monta con los subtítulos`] = pon(t)
        if (!v.e.detras && !v.fondo && p.m.tipo === 'lleno') for (const [cx, cy, ch] of p.caras || []) { const r = (ch * H) / 2; if (pisa(d, [cx * W - r * 0.8, cy * H - r, cx * W + r * 0.8, cy * H + r]) > 0.35 * (1.6 * r) * (2 * r)) window.avisos[`${nombre} tapa la cara`] = pon(t) }
        if (!v.e.detras && area < W * H * 0.6 && l > 0.5 && v.e.dura - l > 0.3) {
          const mira = i % 12 === 0 // letra sobre letra: cuesta medirlo, así que no en todos los fotogramas
          for (const [otra, x, s, n] of puestas) if (pisa(d, x) > 0.3 * Math.min(area, s) || (mira && pisa(d, x) && letraPisada(n, v.n) > 0.05)) window.avisos[`${otra} y ${nombre} se pisan`] = pon(t)
          if (mira && p.clase === 'escena' && !tr && !p.vivo.cubre && !ENCIMA.has(v.e.tipo) && letraPisada(v.n, p.vivo.n) > 0.05) window.avisos[`${nombre} y ${p.vivo.e.tipo} se pisan`] = pon(t)
          puestas.push([nombre, d, area, v.n])
        }
      }
    }
    return (opaco ? '#' : '-') + firmas.join('|')
  }
  return true
}
const rgb = (c) => { const n = parseInt(c.slice(1), 16); return [n >> 16, (n >> 8) & 255, n & 255].map((v) => v / 255) }
window.listo = true
if (location.hash === '#previa') import('./previa.js' + version)
