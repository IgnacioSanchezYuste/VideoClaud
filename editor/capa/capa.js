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
const TONOS = { acento: ['--c-acento', '--c-sobre', '--c-sobre', '--c-tinta'], acento2: ['--c-acento2', '--c-sobre2', '--c-sobre2', '--c-tinta'], papel: ['--c-papel', '--c-negro', '--c-acento2', '--c-acento'], oscuro: ['--c-negro', '--c-papel', '--c-acento', '--c-acento2'] }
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
  const capaPlanos = crea('capa planos'), detras = crea('capa detras'), delante = crea('capa delante'), velo = crea('capa velo')
  raiz.append(capaPlanos, detras, delante, velo)

  const F = video ? new Pila(video, datos.capas, datos.insertos) : new Cuadros()
  const mov = { tipo: 'muelle', f: 2.6, z: 0.62, paso: 0.05, fps: 0, sale: 0.16, ...estilo.mov }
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
    /** De 1 a 0 al final del elemento. */
    fin: (t, e, d = mov.sale) => (e.queda ? 1 : 1 - curva.entra(N.rampa(t, e.dura - d, e.dura))),
    /** El hueco de pantalla de una pieza: el panel que deje libre su plano, la escena entera o la zona segura. */
    hueco(e) {
      const p = planoEn(e.en + Math.min(e.dura, 1) / 2), R = { x: zona.izq, y: zona.arriba, w: zona.der - zona.izq, h: zona.abajo - zona.arriba }
      if (enPanel(e, p)) return { ...p.m.panel, panel: true }
      if (e.enPlano || p?.clase === 'escena') { // sin vídeo detrás se puede ser más grande; se respeta el sitio de los subtítulos
        R.escena = true
        if (W < H) { R.x = Math.max(56, (W - 940) / 2); R.w = W - 2 * R.x }
        const y = datos.subtitulos?.grupos?.length && !e.sin_subtitulos ? datos.subtitulos.y - 50 : zona.abajo
        if (y > zona.arriba + H * 0.3) R.h = y - zona.arriba
      }
      return R
    },
    /** Lo que mide una pieza en un hueco de ese ancho: todo va en `em`, así que esto es su escala. */
    unidad: (w, e = {}) => 40 * lim(w / 900, 0.5, 1.3) * (e.escala ?? 1),
    /** Los textos sueltos van más grandes cuando no hay vídeo detrás. */
    grande: (e) => (W < H && ctx.hueco(e).escena ? 1.24 : 1),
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
      let p = e.pos ?? (R.panel || R.escena ? 'centro' : pos), al = e.alinea ?? alinea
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
  const planos = datos.planos.map((p) => ({ ...p, m: marco(p.marco, ctx), dom_: (i) => p.dom.some(([a, b]) => i >= a && i < b) }))
  const claro = /\bclaro\b/.test(estilo.clase)
  const tonoFondo = (e) => e.tono ?? (e.tipo !== 'fondo' ? null : /^(papel|cuaderno)$/.test(e.fondo) && !claro ? 'papel' : e.fondo === 'foto' && claro ? 'oscuro' : null)
  const planoEn = (t) => planos.find((p) => t < p.en + p.nf / fps - 1e-6) || planos.at(-1)
  const planoDe = (e) => planoEn(e.en + Math.min(e.dura, 1) / 2)
  const enPanel = (e, p) => e.panel !== false && e.pos === undefined && !e.detras && !e.enPlano && p?.m?.panel
  // Lo que hay detrás del vídeo cuando no llena la pantalla: el fondo del estilo, o el que diga el marco
  const telonDe = (p) => ({ tipo: 'fondo', ...(p.m.fondo ? (typeof p.m.fondo === 'object' ? p.m.fondo : /^#/.test(p.m.fondo) ? { fondo: 'liso', color: p.m.fondo } : { fondo: p.m.fondo }) : {}), ...(p.m.tono ? { tono: p.m.tono } : {}), en: p.en, dura: p.nf / fps, enPlano: true })
  const sobreTelon = (e, p) => p?.clase === 'toma' && (enPanel(e, p) || (p.persona?.fondo === 'fuera' && p.m.tipo === 'lleno'))
  const tonoDe = (e) => { if (e.tono || e.enPlano) return tonoFondo(e); const p = planoDe(e); return p?.clase === 'escena' ? tonoFondo(p.e) : sobreTelon(e, p) ? tonoFondo(telonDe(p)) : null }
  const monta = async (e, i, dentro) => {
    if (!tipos[e.tipo]) throw Error(`No existe la pieza «${e.tipo}». Hay: ${Object.keys(tipos).sort().join(', ')}`)
    e.ya = e.en <= 0.05 && e.ya !== false
    let v
    try { v = await tipos[e.tipo](e, { ...ctx, r: N.azar(`${e.tipo}${i}${e.semilla ?? ''}`), semilla: (e.semilla ?? 0) + (typeof i === 'number' ? i : 500 + +i.slice(1)) * 17 + 3 }) } catch (x) { throw Error(`La pieza «${e.tipo}» del segundo ${pon(e.en)} falla: ${x.message}`) }
    v.n.classList.add('el'); v.n.dataset.i = i // la vista previa de la app sabe así qué se ha tocado
    if (e.enPlano || planoDe(e)?.clase === 'escena' || sobreTelon(e, planoDe(e))) v.n.classList.add('en-escena')
    const T = tonoDe(e); if (T) v.n.classList.add('tono', 'tono-' + T)
    if (e.enPlano) v.luz ??= luz(ctx.vars(e)['--fondo'])
    if (e.clase) v.n.classList.add(...e.clase.split(' '))
    dentro.append(v.n)
    return { ...v, e }
  }
  const toma = (p) => {
    const n = crea('plano toma'), telon = crea('telon'), cuadro = crea('cuadro'), c = N.lienzo(ancho, alto)
    cuadro.append(c); n.append(telon, cuadro)
    return Object.assign(p, { nodo: n, telon, cuadro, c })
  }
  for (const [i, p] of planos.entries()) {
    if (p.clase === 'escena') {
      p.nodo = crea('plano escena'); capaPlanos.append(p.nodo)
      const e = { ...p.e, en: p.en, dura: p.nf / fps, enPlano: true, h: p.h }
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
  const persona = hayMascara ? new Persona(ancho, alto) : null, marcoPersona = crea('persona')
  if (persona) { marcoPersona.append(persona.n); detras.after(marcoPersona) }
  const enMascara = (i) => datos.mascara?.some(([a, b]) => i >= a && i < b)

  // Las piezas sueltas
  const orden = datos.elementos.map((e, i) => [e, i]).sort((a, b) => (a[0].capa ?? 0) - (b[0].capa ?? 0))
  const vivos = []
  for (const [e, i] of orden) vivos.push(await monta({ ...e }, i, e.detras ? detras : delante))
  const sub = datos.subtitulos?.grupos?.length ? subtitulos(datos.subtitulos, ctx) : null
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
  const busca = (v) => {
    const m = v.e.ocupa, filas = m.length / COLS, cara = planoDe(v.e)?.cara, fijo = Array.isArray(v.e.pos) || typeof v.e.pos === 'number'
    const ls = renglones(v.n).map(palabrasDe), todas = ls.flat(2); if (!todas.length) return null
    const y0 = Math.min(...todas.map((c) => c[1])), alto_ = Math.max(...todas.map((c) => c[3])) - y0, cx = (Math.min(...todas.map((c) => c[0])) + Math.max(...todas.map((c) => c[2]))) / 2
    const tapa = ([a, b, c, d]) => {
      let s = 0, n = 0
      for (let j = Math.floor(b / H * filas); j <= Math.floor((d - 1) / H * filas); j++) for (let i = Math.floor(a / W * COLS); i <= Math.floor((c - 1) / W * COLS); i++, n++) s += +(m[j * COLS + i] && i >= 0 && i < COLS ? m[j * COLS + i] : 0)
      return n ? s / n / 9 : 0
    }
    const cr = cara && [cara[0] * W - cara[2] * H * 0.42, (cara[1] - cara[2] * 0.55) * H, cara[0] * W + cara[2] * H * 0.42, (cara[1] + cara[2] * 0.55) * H]
    const enCara = (r) => (cr ? Math.max(0, Math.min(r[2], cr[2]) - Math.max(r[0], cr[0])) * Math.max(0, Math.min(r[3], cr[3]) - Math.max(r[1], cr[1])) / ((cr[2] - cr[0]) * (cr[3] - cr[1])) : 0)
    const ys = datos.subtitulos?.grupos?.some((g) => g.en < v.e.en + v.e.dura - 0.1 && g.fin > v.e.en + 0.1) ? datos.subtitulos.y : null // que no pise los subtítulos
    let mejor = null
    for (const s of fijo ? [1] : [1, 0.88, 0.76, 0.64]) for (let y = fijo ? y0 : zona.arriba; y <= (fijo ? y0 : Math.min(H * 0.72, zona.abajo) - alto_ * s); y += 24) {
      const pon_ = (c) => [cx + (c[0] - cx) * s, y + (c[1] - y0) * s, cx + (c[2] - cx) * s, y + (c[3] - y0) * s]
      let coste = (1 - s) * 1.1 + Math.abs(y - y0) / H * 0.8, juega = false, perdido = 0
      const sale = ls.map((ps) => {
        if (!ps.length) return false
        let van = 0, mal = false
        if (ys !== null) { const a = y + (Math.min(...ps.flat().map((c) => c[1])) - y0) * s, b = y + (Math.max(...ps.flat().map((c) => c[3])) - y0) * s; if (b > ys - 85 && a < ys + 85) coste += 0.9 }
        for (const l of ps) { // se lee si a ninguna palabra le faltan demasiadas letras; en las muy cortas, ninguna
          const ks = l.map((c) => tapa(pon_(c))), t = ks.filter((k) => k > (l.length <= 3 ? 0.28 : 0.5)).length / l.length + (l.length > 3 && ks[0] > 0.5 ? 0.12 : 0)
          juega ||= ks.some((k) => k > 0.12)
          mal ||= t > (l.length <= 3 ? 0 : l.length <= 5 ? 0.21 : 0.34); van = Math.max(van, t)
        }
        if (!mal) { coste += van * 0.5; return false }
        const l = ps.flat(), r = pon_([Math.min(...l.map((c) => c[0])), Math.min(...l.map((c) => c[1])), Math.max(...l.map((c) => c[2])), Math.max(...l.map((c) => c[3]))])
        if (fijo || enCara(r) > 0.12) { coste += 2 + van; perdido = Math.max(perdido, van); return false }
        coste += 0.4; return true
      })
      if (juega) coste -= 0.15
      if (!mejor || coste < mejor.coste - 1e-6) mejor = { coste, s, y, y0, sale, perdido }
    }
    return mejor
  }
  const sinLeer = {}
  for (const v of [...vivos]) {
    const q = v.e.detras && v.e.ocupa && v.e.texto ? busca(v) : null
    if (!q) continue
    const mueve = (x) => {
      if (q.s < 1) x.d.style.zoom = (parseFloat(x.d.style.zoom) || 1) * q.s
      const ys = renglones(x.n).flatMap(letrasDe).map((c) => c[1])
      if (ys.length) x.n.style.top = (parseFloat(x.n.style.top) || 0) + q.y - Math.min(...ys) + 'px'
    }
    if (q.y !== q.y0 || q.s < 1) mueve(v)
    if (q.perdido) sinLeer[`${v.e.tipo} «${N.llano(v.e.texto).slice(0, 30)}»`] = v.e.en
    if (!q.sale.some(Boolean)) continue
    const o = await monta({ ...v.e }, +v.n.dataset.i, delante)
    if (mio !== turno) return false
    o.listo?.(); o.d.style.zoom = v.d.style.zoom; o.n.style.top = v.n.style.top
    const a = renglones(v.n), b = renglones(o.n)
    q.sale.forEach((s, i) => { (s ? a : b)[i].style.visibility = 'hidden' })
    vivos.push(o)
  }

  // ---- Lo que se pinta en cada fotograma
  const marcoEn = (p, t) => {
    const antes = planos[planos.indexOf(p) - 1]
    if (!antes || p.entra || antes.clase === 'escena' || JSON.stringify(antes.marco) === JSON.stringify(p.marco)) return [p.m, 'q']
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
  window.fuera = {}; window.avisos = {}
  for (const [k, t] of Object.entries(sinLeer)) window.avisos[`la persona tapa ${k} y no se lee`] = t
  const esc = ancho / W
  const caja = (n) => { const r = n.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom].map((v) => v / esc) }
  const TEXTO = '.pa, .le, .linea, .sub .w, .tx, .cta, .url, .dice, .cifra, .que'
  const rango = document.createRange(), regla = N.lienzo(8, 8).getContext('2d'), huecos = new Map()
  /** Lo que sobra por arriba y por abajo entre la caja de la letra y su tinta: hay fuentes con un tercio de aire. */
  const hueco = (x) => {
    const s = getComputedStyle(x), txt = s.textTransform === 'uppercase' ? x.textContent.toUpperCase() : x.textContent, k = `${s.fontStyle} ${s.fontWeight} 100px ${s.fontFamily}`
    if (!huecos.has(k + txt)) { regla.font = k; const m = regla.measureText(txt), h = m.fontBoundingBoxAscent + m.fontBoundingBoxDescent || 1; huecos.set(k + txt, [Math.max(0, m.fontBoundingBoxAscent - m.actualBoundingBoxAscent) / h, Math.max(0, m.fontBoundingBoxDescent - m.actualBoundingBoxDescent) / h]) }
    return huecos.get(k + txt)
  }
  const mide = (nombre, n, detras) => {
    for (const x of n.querySelectorAll?.(TEXTO) || []) {
      if (getComputedStyle(x).opacity <= 0.2) continue
      rango.selectNodeContents(x) // en un número con ruedas cuentan la caja, no las cifras que asoman
      const [ha, hb] = x.querySelector('.rd') ? [0, 0] : hueco(x)
      for (const r of x.querySelector('.rd') ? x.getClientRects() : rango.getClientRects()) {
        const c = { left: r.left, right: r.right, width: r.width, top: r.top + r.height * ha, bottom: r.bottom - r.height * hb }
        if (c.width > 1 && ((!detras && (c.left < zona.izq * esc - 14 || c.right > (W > H || c.bottom > H * 0.46 * esc ? Math.max(zona.der, W > H ? 0 : 972) : W - 48) * esc + 3)) || c.top < zona.arriba * esc - 3 || c.bottom > zona.abajo * esc + 3)) window.fuera[nombre] = [c.left, c.top, c.right, c.bottom].map((v) => Math.round(v / esc))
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
      const ve = enMascara(i) && !tr && p.clase !== 'escena'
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
      const y = p.m?.sub ?? datos.subtitulos.y, enVideo = p.clase !== 'escena' && (p.m.tipo === 'lleno' ? true : y + 40 > p.m.y && y + 40 < p.m.y + p.m.h), l = p.clase === 'escena' ? p.vivo.luz : p.fondo?.luz
      sub.n.classList.remove('sobre-video', 'sobre-claro', 'sobre-oscuro'); sub.n.classList.add(enVideo ? 'sobre-video' : l > 0.42 ? 'sobre-claro' : 'sobre-oscuro'); sub.n.classList.toggle('sobre-todo', enVideo && p.persona?.fondo === 'fuera')
      const f = sub.pinta(t, y)
      if (f) { firmas.push('s' + (datos.subtitulos.grupos[parseInt(f)]?.palabras.map((w) => w.t + (w.clave ? '*' : '')).join(' ') || '') + f.slice(f.indexOf('.'))); mide('subtítulo', sub.n); cajaSub.push(caja(sub.n.firstChild)) }
    }
    const puestas = []
    for (const v of vivos) {
      const l = t - v.e.en, ve = l >= -1e-6 && l < v.e.dura - 1e-6 && (!v.e.donde || (v.e.donde === 'video') === (p.clase !== 'escena' && p.m.tipo === 'lleno'))
      v.n.style.display = ve ? '' : 'none'
      if (!ve) continue
      firmas.push(`${v.e.h}:${v.pinta(Math.max(0, l))}`)
      if (v.texto && l > 0.3) {
        const nombre = `${v.e.tipo} «${N.llano(v.e.texto || v.e.dice || v.e.hasta || v.e.titulo || '').slice(0, 30)}»`
        mide(nombre, v.n, v.e.detras) // lo que va detrás de la persona ocupa todo el ancho a propósito
        const d = caja(v.d || v.n.firstElementChild || v.n), area = Math.max(1, (d[2] - d[0]) * (d[3] - d[1]))
        if (cajaSub[0] && !v.e.detras && pisa(d, cajaSub[0]) > 0.12 * Math.min(area, (cajaSub[0][2] - cajaSub[0][0]) * (cajaSub[0][3] - cajaSub[0][1]))) window.avisos[`${nombre} se monta con los subtítulos`] = pon(t)
        if (p.cara && !v.e.detras && !v.fondo && p.m.tipo === 'lleno') { const [cx, cy, ch] = p.cara, r = (ch * H) / 2; if (pisa(d, [cx * W - r * 0.8, cy * H - r, cx * W + r * 0.8, cy * H + r]) > 0.35 * (1.6 * r) * (2 * r)) window.avisos[`${nombre} tapa la cara`] = pon(t) }
        if (!v.e.detras && area < W * H * 0.6 && l > 0.5 && v.e.dura - l > 0.3) {
          for (const [otra, x, s] of puestas) if (pisa(d, x) > 0.3 * Math.min(area, s)) window.avisos[`${otra} y ${nombre} se pisan`] = pon(t)
          puestas.push([nombre, d, area])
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
