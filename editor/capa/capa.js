// Todo lo que no es el vídeo en bruto: textos, gráficos, marcos, transiciones y la persona recortada.
// `preparar(datos)` lo monta una vez; `pintar(t)` deja la página como tiene que estar en el segundo t y devuelve una firma.
// Si la firma no cambia, el dibujo es el mismo y no hace falta volver a fotografiarlo.
import * as N from './nucleo.js'
import { Cuadros, Persona, Pila } from './base.js'
import { encaje, entre, marco } from './marcos.js'
import { subtitulos } from './subtitulos.js'
import { reposo, transiciones } from './transiciones.js'
const { crea, curva, lim, muelle, pon } = N
const PIEZAS = ['titulos', 'datos', 'papel', 'mapas', 'pantallas', 'social', 'trazos', 'producto', 'finales']
const raiz = document.getElementById('lienzo')
const version = new URL(import.meta.url).search // el Estudio lo cambia para que no se quede nada viejo

let turno = 0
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
  await Promise.all([...document.fonts].map((f) => f.load().catch(() => {})))
  const modulos = await Promise.all([...PIEZAS.map((p) => `/editor/capa/piezas/${p}.js`), ...(estilo.modulos || []), ...(datos.modulos || [])].map((u) => import(u + version)))
  const tipos = Object.assign({}, ...modulos.map((m) => m.default))
  if (mio !== turno) return false // ha llegado otro cambio mientras se cargaba este

  raiz.replaceChildren()
  raiz.className = `estilo-${estilo.id} f${W > H ? 'h' : W === H ? 'c' : 'v'} ${estilo.clase || ''}`
  raiz.style.cssText = `width:${W}px;height:${H}px;transform:scale(${ancho / W})`
  for (const k in estilo.vars) raiz.style.setProperty(k, estilo.vars[k])
  const capaPlanos = crea('capa planos'), detras = crea('capa detras'), delante = crea('capa delante'), velo = crea('capa velo')
  raiz.append(capaPlanos, detras, delante, velo)

  const F = video ? new Pila(video, datos.capas) : new Cuadros()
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
    /** El hueco de pantalla de una pieza: su plano si deja panel, o la zona segura. */
    hueco(e) {
      if (e.panel !== false && e.pos === undefined && !e.detras) { const p = planoEn(e.en + Math.min(e.dura, 1) / 2); if (p?.m?.panel && !e.enPlano) return { ...p.m.panel, panel: true } }
      return { x: zona.izq, y: zona.arriba, w: zona.der - zona.izq, h: zona.abajo - zona.arriba }
    },
    /** Una caja colocada: `n` se queda quieta y `d` es lo que se anima. */
    caja(e, clase, { pos = 'arriba', alinea = 'centro', ancho: an, html = '' } = {}) {
      const R = ctx.hueco(e), n = crea('el caja ' + clase), d = crea('dentro', html)
      let p = e.pos ?? (R.panel ? 'centro' : pos), al = e.alinea ?? alinea
      let { x, y, w, h } = R
      if (Array.isArray(p)) { [x, y] = p; w = e.ancho ?? zona.der - x; h = H - y; p = 'arriba'; al = e.alinea ?? 'izq' }
      else if (typeof p === 'number') { y = p; h = H - y; p = 'arriba' }
      else if (e.ancho ?? an) { const q = Math.min(w, e.ancho ?? an); x += al === 'centro' ? (w - q) / 2 : al === 'der' ? w - q : 0; w = q }
      n.style.cssText = `left:${x}px;top:${y}px;width:${w}px;height:${h}px;justify-content:${{ arriba: 'flex-start', centro: 'center', medio: 'center', abajo: 'flex-end' }[p] ?? 'flex-start'};align-items:${{ izq: 'flex-start', centro: 'center', der: 'flex-end' }[al]};text-align:${{ izq: 'left', centro: 'center', der: 'right' }[al]}`
      n.append(d)
      return { n, d, w, h, al }
    },
    /** Entrada y salida normales de una pieza entera. */
    aparece(n, e, t, { desde = 0.8, sube = 0, ya = e.ya } = {}) {
      const k = ya ? 1 : ctx.entra(t), f = ctx.fin(t, e)
      n.style.opacity = pon(Math.min(lim(k * 3), f)); n.style.transform = `translateY(${pon((1 - k) * sube + (1 - f) * -20, 1)}px) scale(${pon(N.mezcla(desde, 1, k) * (0.96 + 0.04 * f), 4)})`
      return pon(k, 3) + '/' + pon(f)
    },
    color: (c) => (c?.startsWith?.('--') ? estilo.vars[c] : c),
  }

  // ---- Los planos que hay que componer aquí: con marco, con transición, con la persona tocada o dibujados enteros
  const planos = datos.planos.map((p) => ({ ...p, m: marco(p.marco, ctx), dom_: (i) => p.dom.some(([a, b]) => i >= a && i < b) }))
  const planoEn = (t) => planos.find((p) => t < p.en + p.nf / fps - 1e-6) || planos.at(-1)
  const monta = async (e, i, dentro) => {
    if (!tipos[e.tipo]) throw Error(`No existe la pieza «${e.tipo}». Hay: ${Object.keys(tipos).sort().join(', ')}`)
    e.ya = e.en <= 0.05 && e.ya !== false
    let v
    try { v = await tipos[e.tipo](e, { ...ctx, r: N.azar(`${e.tipo}${i}${e.semilla ?? ''}`), semilla: (e.semilla ?? 0) + i * 17 + 3 }) } catch (x) { throw Error(`La pieza «${e.tipo}» del segundo ${pon(e.en)} falla: ${x.message}`) }
    v.n.classList.add('el')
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
      p.vivo = await monta({ ...p.e, en: p.en, dura: p.nf / fps, enPlano: true, h: p.h }, 'p' + i, p.nodo)
    } else if (p.dom.length || planos[i + 1]?.entra) capaPlanos.append(toma(p).nodo)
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
  await Promise.all([...vivos, ...planos.map((p) => p.vivo).filter(Boolean)].map((v) => v.espera))
  for (const v of [...vivos, ...planos.map((p) => p.vivo).filter(Boolean)]) v.listo?.()
  if (mio !== turno) return false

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
    p.cuadro.className = 'cuadro ' + (m.clase || '') + (m.sombra ? ' sombra' : '') + (m.borde ? ' borde' : '')
    p.cuadro.style.borderRadius = m.r + 'px'
    Object.assign(p.c.style, { left: q.x + 'px', top: q.y + 'px', width: q.w + 'px', height: q.h + 'px' })
    p.telon.style.display = lleno ? 'none' : ''
    if (p.m.fondo) p.telon.dataset.fondo = p.m.fondo
    F.dibuja(g, que, 0, 0, ancho, alto)
    const pe = p.persona
    p.c.style.filter = pe?.fondo ? { gris: 'grayscale(1) brightness(.72) contrast(1.05)', desenfoque: 'blur(18px) brightness(.86)', oscuro: 'brightness(.28) saturate(.6)', color: 'grayscale(1) contrast(1.2) brightness(.8)', fuera: 'opacity(0)' }[pe.fondo] || '' : ''
    if (pe?.fondo === 'fuera' || pe?.fondo === 'color') { p.telon.style.display = ''; if (pe.fondo === 'color') { p.c.style.mixBlendMode = 'multiply'; p.telon.style.background = 'var(--acento)' } }
    return { m, q, firma: `${p.h}#${Math.round(t * fps) - p.f0}${que[0]}${k}` }
  }
  window.necesita = (i) => {
    const p = planos.find((x) => i < x.f0 + x.nf) || planos.at(-1), tr = p.entra && i - p.f0 < p.entra.nf, a = planos[planos.indexOf(p) - 1], s = []
    if (p.clase !== 'escena' && (p.dom_(i) || enMascara(i))) s.push('base')
    if (tr && a && a.clase !== 'escena') s.push('rastro')
    if (enMascara(i)) s.push('mascara')
    return s
  }
  window.trae = (i) => (F.trae ? F.trae(i, window.necesita(i)) : null)
  window.fuera = {}; window.avisos = {}
  const esc = ancho / W
  const caja = (n) => { const r = n.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom].map((v) => v / esc) }
  const TEXTO = '.pa, .le, .linea, .sub .w, .tx, .cta, .url, .dice, .cifra, .que'
  const mide = (nombre, n) => {
    for (const x of n.querySelectorAll?.(TEXTO) || []) for (const c of x.getClientRects())
      if (c.width && getComputedStyle(x).opacity > 0.2 && (c.left < zona.izq * esc - 3 || c.right > zona.der * esc + 3 || c.top < zona.arriba * esc - 3 || c.bottom > zona.abajo * esc + 3)) window.fuera[nombre] = [c.left, c.top, c.right, c.bottom].map((v) => Math.round(v / esc))
  }
  const pisa = (a, b) => Math.max(0, Math.min(a[2], b[2]) - Math.max(a[0], b[0])) * Math.max(0, Math.min(a[3], b[3]) - Math.max(a[1], b[1]))

  window.pintar = (t) => {
    const i = Math.round(t * fps), firmas = []
    const p = planos.find((x) => i < x.f0 + x.nf) || planos.at(-1), a = planos[planos.indexOf(p) - 1], tr = p.entra && a && i - p.f0 < p.entra.nf
    velo.removeAttribute('style'); velo.innerHTML = ''; velo.style.opacity = 0
    let geo = null
    for (const x of planos) {
      if (!x.nodo) continue
      const ve = (x === p && (x.clase === 'escena' || x.dom_(i))) || (x === a && tr)
      x.nodo.style.display = ve ? '' : 'none'
      if (!ve) continue
      reposo(x.nodo)
      if (x.clase === 'escena') firmas.push(`${x.h}:${x.vivo.pinta(t - x.en)}`)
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
      const f = sub.pinta(t)
      if (f) { firmas.push('s' + (datos.subtitulos.grupos[parseInt(f)]?.palabras.map((w) => w.t + (w.clave ? '*' : '')).join(' ') || '') + f.slice(f.indexOf('.'))); mide('subtítulo', sub.n); cajaSub.push(caja(sub.n.firstChild)) }
    }
    for (const v of vivos) {
      const l = t - v.e.en, ve = l >= -1e-6 && l < v.e.dura - 1e-6
      v.n.style.display = ve ? '' : 'none'
      if (!ve) continue
      firmas.push(`${v.e.h}:${v.pinta(Math.max(0, l))}`)
      if (v.texto && l > 0.3) {
        const nombre = `${v.e.tipo} «${N.llano(v.e.texto || v.e.dice || v.e.hasta || v.e.titulo || '').slice(0, 30)}»`
        mide(nombre, v.n)
        const d = caja(v.d || v.n.firstElementChild || v.n), area = Math.max(1, (d[2] - d[0]) * (d[3] - d[1]))
        if (cajaSub[0] && !v.e.detras && pisa(d, cajaSub[0]) > 0.12 * Math.min(area, (cajaSub[0][2] - cajaSub[0][0]) * (cajaSub[0][3] - cajaSub[0][1]))) window.avisos[`${nombre} se monta con los subtítulos`] = pon(t)
        if (p.cara && !v.e.detras && !v.fondo && p.m.tipo === 'lleno') { const [cx, cy, ch] = p.cara, r = (ch * H) / 2; if (pisa(d, [cx * W - r * 0.8, cy * H - r, cx * W + r * 0.8, cy * H + r]) > 0.35 * (1.6 * r) * (2 * r)) window.avisos[`${nombre} tapa la cara`] = pon(t) }
      }
    }
    return firmas.join('|')
  }
  return true
}
const rgb = (c) => { const n = parseInt(c.slice(1), 16); return [n >> 16, (n >> 8) & 255, n & 255].map((v) => v / 255) }
window.listo = true
