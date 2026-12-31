// Lo que se lee: titulares, palabras gigantes, rótulos, citas, fechas y capítulos.
import fondos from './fondos.js'
import { ajusta, crea, curva, lim, limpio, llano, mezcla, muelle, parte, pon, rampa, rico } from '../nucleo.js'

/** Cómo entra cada trozo de texto. `k` es la entrada con el carácter del estilo. */
export const entradas = {
  sube: (n, k) => { n.style.transform = `translateY(${pon((1 - k) * 105, 1)}%)`; n.style.opacity = k > 0 ? 1 : 0 },
  salta: (n, k) => { n.style.transform = `translateY(${pon((1 - k) * 0.35, 3)}em) scale(${pon(0.55 + 0.45 * k, 3)})`; n.style.opacity = lim(k * 3) },
  cae: (n, k) => { n.style.transform = `translateY(${pon((k - 1) * 0.9, 3)}em) rotate(${pon((1 - k) * -9, 2)}deg)`; n.style.opacity = lim(k * 3) },
  estampa: (n, k, i, ctx) => { n.cae_ ??= lim((ctx.W * 0.96) / Math.max(1, n.offsetWidth) - 1, 0.08, 0.45); n.style.transform = `scale(${pon(1 + (1 - k) * n.cae_, 3)})`; n.style.opacity = lim(k * 2.4) },
  borroso: (n, k) => { const b = (1 - lim(k)) * 18; n.style.filter = b > 0.4 ? `blur(${pon(b, 1)}px)` : ''; n.style.opacity = lim(k); n.style.transform = `translateY(${pon((1 - k) * 0.22, 3)}em)` },
  lado: (n, k) => { n.style.transform = `translateX(${pon((1 - k) * -0.7, 3)}em)`; n.style.opacity = lim(k * 2) },
  maquina: (n, k) => { n.style.opacity = k > 0 ? 1 : 0 },
  gira: (n, k) => { n.style.transform = `perspective(900px) rotateX(${pon((1 - k) * -92, 1)}deg)`; n.style.transformOrigin = '50% 100%'; n.style.opacity = k > 0.02 ? 1 : 0 },
  glitch: (n, k, i = 0) => {
    const a = 1 - lim(k), s = Math.sin((Math.floor(k * 8) + i * 3) * 12.9898) * 43758.5453, r = s - Math.floor(s) - 0.5
    n.style.opacity = k <= 0 ? 0 : r < -0.34 && a > 0.2 ? 0.25 : 1; n.style.transform = a > 0.02 ? `translateX(${pon(r * a * 1.5, 3)}em) skewX(${pon(r * a * 60, 1)}deg)` : ''
    n.style.textShadow = a > 0.02 ? `${pon(0.03 + a * 0.14, 3)}em 0 rgba(255,38,90,.85), ${pon(-0.03 - a * 0.14, 3)}em 0 rgba(20,220,255,.85)` : ''
  },
  papel: (n, k) => { n.style.transform = `rotate(${pon((1 - k) * 14, 2)}deg) scale(${pon(1.35 - 0.35 * k, 3)})`; n.style.opacity = k > 0 ? 1 : 0 },
}
/** Hace entrar una lista de trozos uno detrás de otro. Con `ya`, se leen desde el primer fotograma y solo acaban de asentarse. Devuelve la firma. */
export function revela(ws, t, ctx, { modo = ctx.mov.texto || 'salta', paso, ya, retraso = 0 } = {}) {
  const f = entradas[modo]
  if (!f) throw Error(`No existe la entrada «${modo}». Hay: ${Object.keys(entradas).join(', ')}`)
  let firma = ''
  ws.forEach((w, i) => { const k = ya ? 0.85 + 0.15 * ctx.entra(t + 0.14) : ctx.entra(t - retraso - i * (paso ?? ctx.mov.paso)); f(w, k, i, ctx); firma += pon(k, 2) + ',' })
  return firma
}
/** Parte un texto en `k` renglones lo más parejos posible, sin romper lo que va marcado (*así*). */
export function enRenglones(texto, k) {
  const ps = String(texto).trim().split(/\s+/), l = ps.map((p) => llano(p).length), n = ps.length
  if (k <= 1 || n < k) return [ps.join(' ')]
  const suma = (a, b) => l.slice(a, b).reduce((x, y) => x + y, b - a - 1), ideal = suma(0, n) / k, mejor = Array.from({ length: k + 1 }, () => Array(n + 1).fill(null)); mejor[0][0] = [0, 0]
  for (let r = 1; r <= k; r++) for (let b = r; b <= n; b++) for (let a = r - 1; a < b; a++) if (mejor[r - 1][a]) { const c = mejor[r - 1][a][0] + (suma(a, b) - ideal) ** 2 + (l[b - 1] < 3 && b < n ? ideal : 0); if (!mejor[r][b] || c < mejor[r][b][0]) mejor[r][b] = [c, a] }
  const cortes = []; for (let r = k, b = n; r; b = mejor[r][b][1], r--) cortes.unshift([mejor[r][b][1], b])
  let abre = ''
  return cortes.map(([a, b]) => {
    const t = ps.slice(a, b).join(' '), antes = abre
    for (const c of t) if ('*~'.includes(c)) abre = abre.includes(c) ? abre.replace(c, '') : abre + c
    return antes + t + [...abre].reverse().join('')
  })
}
/** Cada renglón tan grande como quepa a lo ancho: el bloque queda como un cartel. Si no trae renglones, se parte en los que lo hagan más grande sin comerse la pantalla. */
export function cartel(d, texto, w, { max = 330, min = 44, alto = 1000, come = 0.5 } = {}) {
  if (!String(texto).includes('\n') && /\S\s+\S/.test(texto)) {
    const mide = (ls) => { const ns = ls.map((l) => { const n = crea('linea', rico(l)); n.style.cssText = 'width:max-content;font-size:100px'; d.append(n); return n }), r = ns.map((n) => [Math.min(max, (w / n.offsetWidth) * 100), n.offsetHeight / 100]); ns.forEach((n) => n.remove()); return r }
    let mejor = null
    for (let k = 1; k <= Math.min(5, texto.trim().split(/\s+/).length); k++) {
      const ls = enRenglones(texto, k), r = mide(ls), h = r.reduce((s, [t, a]) => s + t * a, 0), z = Math.min(1, alto / h), v = Math.min(...r.map(([t]) => t)) * z * (1 - 0.06 * (k - 1)) * (1 - come * Math.min(1, h / alto))
      if (!mejor || v > mejor.v) mejor = { v, ls }
    }
    texto = mejor.ls.join('\n')
  }
  const ls = String(texto).split('\n').map((l) => { const n = crea('linea', rico(l)); d.append(n); return n })
  for (const l of ls) { l.style.width = 'max-content'; l.style.fontSize = '100px'; l.style.fontSize = Math.floor(lim((w / l.offsetWidth) * 100, min, max)) + 'px' }
  for (const l of ls.slice(1)) if (/[ÁÉÍÓÚÀÈÒÂÊÎÔÛÃÕÑÜÖÄ]/.test(getComputedStyle(l).textTransform === 'uppercase' ? l.textContent.toUpperCase() : l.textContent)) l.style.marginTop = '.13em' // que la tilde no pise el renglón de arriba
  const h = d.offsetHeight
  if (h > alto) for (const l of ls) l.style.fontSize = Math.floor(parseFloat(l.style.fontSize) * (alto / h)) + 'px'
  return ls
}

const titular = (e, ctx) => {
  const { n, d, w, h } = ctx.caja(e, 'titular' + (e.detras ? ' detras' : ''), { pos: e.detras ? 'arriba' : 'arriba', alinea: ctx.estilo.vars['--alinea'] || 'centro' })
  const an = e.detras ? ctx.W * 0.91 : w // con lo que crece mientras se ve, ni al final toca los bordes
  if (e.detras) Object.assign(n.style, { left: ctx.W * 0.045 + 'px', width: an + 'px', alignItems: 'center', textAlign: 'center' })
  let encima
  if (e.sobre) { encima = crea('antetitulo tx', rico(e.sobre)); d.append(encima) }
  const cuerpo = crea('cuerpo'); d.append(cuerpo)
  const enCartel = e.cartel ?? (ctx.estilo.vars['--cartel'] === '1' || e.detras)
  let ls
  const listo = () => {}
  if (enCartel) ls = null
  else { cuerpo.append(crea('linea', rico(e.texto))) }
  if (e.sub) d.append(crea('subtitulo tx', rico(e.sub)))
  let ws = []
  return {
    n, d, texto: true,
    listo() {
      if (enCartel) ls = cartel(cuerpo, e.texto, an, { max: e.tam ?? (e.detras ? 520 : 300), alto: e.alto ?? Math.min(h, ctx.H * (e.detras ? 0.42 : 0.36)), come: e.detras ? 0.25 : 0.5 })
      else {
        const cabe = () => ajusta(cuerpo, an, Math.min(h, e.alto ?? ctx.H * 0.34), e.tam ?? parseFloat(ctx.estilo.vars['--tam-titular'] || 128) * ctx.grande(e), 40), una = cuerpo.firstElementChild
        cuerpo.style.width = '100%'; const suelta = cabe()
        // Los renglones que trae el texto son los que se ven: mejor la letra algo más pequeña que una palabra colgando
        if (String(e.texto).includes('\n')) { una.style.whiteSpace = 'nowrap'; if (cabe() < suelta * 0.86 || cuerpo.scrollWidth > an + 1) { una.style.whiteSpace = ''; cabe() } }
      }
      ws = parte(cuerpo, e.entrada === 'maquina' ? 'letra' : 'palabra'); listo()
    },
    pinta(t) {
      const f = ctx.fin(t, e), r = revela(ws, t, ctx, { modo: e.entrada, paso: e.paso, ya: e.ya })
      const z = 1 + 0.035 * lim(t / Math.max(1, e.dura)) // nunca se queda del todo quieto
      d.style.opacity = f; d.style.transform = `scale(${pon(z * (0.94 + 0.06 * f), 4)})`
      for (const x of d.querySelectorAll('.antetitulo, .subtitulo')) x.style.opacity = e.ya ? 1 : lim((t - 0.16) / 0.2)
      return r + pon(f) + pon(z, 3)
    },
  }
}

export default {
  titular,
  /** Texto con fondo, para el primer segundo. */
  gancho(e, ctx) {
    const { n, d, w, h } = ctx.caja(e, 'gancho', { pos: 'arriba' })
    // Cada renglón escrito a mano se reparte por su cuenta: así ninguno deja una palabra suelta debajo
    const ls = String(e.texto ?? '').split('\n'), entera = ls.some((l) => ['*', '~'].some((c) => l.split(c).length % 2 === 0))
    d.innerHTML = (entera ? [e.texto] : ls).map((l) => `<div class="renglon"><span class="linea">${rico(l)}</span></div>`).join('')
    return { n, d, texto: true, listo() { d.style.width = '100%'; ajusta(d, w, Math.min(h, ctx.H * 0.3), e.tam ?? parseFloat(ctx.estilo.vars['--tam-gancho'] || 92) * ctx.grande(e), 40) }, pinta: (t) => ctx.aparece(d, e, t) }
  },
  /** Una palabra que llena la pantalla. */
  palabra(e, ctx) {
    const n = crea('palabra' + (e.detras ? ' detras' : '')), d = crea('dentro'), veces = e.repite ?? (ctx.estilo.vars['--repite'] | 0)
    n.style.cssText = `left:0;top:0;width:${ctx.W}px;height:${ctx.H}px`
    n.append(d); let ls
    return {
      n, d, texto: true,
      listo() {
        const cu = crea('cuerpo'); d.append(cu); ls = cartel(cu, e.texto, ctx.W * (e.detras ? 1.02 : 0.88), { max: e.tam ?? 900, alto: ctx.H * 0.62 })
        for (let i = 1; i <= veces; i++) for (const s of [-1, 1]) { const c = cu.cloneNode(true); c.className = 'cuerpo eco'; c.style.cssText += `;position:absolute;left:0;top:0;width:100%`; c.dataset.i = i * s; d.append(c) }
        d.style.position = 'relative'; d.style.marginTop = ((e.y ?? (ctx.movil ? 0.44 : 0.5)) - 0.5) * 2 * ctx.H + 'px'
      },
      pinta(t) {
        const k = e.ya ? 1 : ctx.entra(t), f = ctx.fin(t, e)
        d.style.transform = `scale(${pon(mezcla(1.7, 1, k) + 0.03 * t, 4)}) rotate(${e.giro ?? 0}deg)`; d.style.opacity = Math.min(lim(k * 2), f)
        for (const c of d.querySelectorAll('.eco')) { const q = ctx.entra(t - 0.08 - Math.abs(c.dataset.i) * 0.05); c.style.transform = `translateY(${pon(c.dataset.i * 88 * q, 1)}%)`; c.style.opacity = lim(q) }
        return pon(k, 3) + pon(f) + pon(t, 2)
      },
    }
  },
  /** Etiqueta pequeña. */
  rotulo(e, ctx) {
    const { n, d } = ctx.caja(e, 'rotulo', { pos: 'arriba', alinea: 'izq', html: `<span class="tx">${rico(e.texto)}</span>` })
    // En varias líneas, parejas, y la caja ceñida a ellas
    const listo = () => { const s = d.firstChild, c = getComputedStyle(d); d.style.width = s.offsetWidth + 1 + ['paddingLeft', 'paddingRight', 'borderLeftWidth', 'borderRightWidth'].reduce((a, k) => a + parseFloat(c[k]), 0) + 'px' }
    return { n, d, texto: true, listo, pinta: (t) => ctx.aparece(d, e, t, { desde: 0.94, sube: 14 }) }
  },
  /** Quién habla: nombre y cargo. */
  nombre(e, ctx) {
    const { n, d } = ctx.caja(e, 'nombre', { pos: 'abajo', alinea: 'izq', html: `<div class="raya"></div><div class="quien"><div class="v"><span class="tx">${rico(e.nombre || e.texto)}</span></div>${e.cargo ? `<div class="c"><span class="tx">${rico(e.cargo)}</span></div>` : ''}</div>` })
    const [ra, q] = d.children, xs = [...q.children].map((x) => x.firstChild)
    return { n, d, texto: true, pinta(t) { const f = ctx.fin(t, e, 0.25), k = curva.sale5(t / 0.45); ra.style.transform = `scaleY(${pon(k * f, 3)})`; const r = xs.map((x, i) => { const a = curva.sale5((t - 0.12 - i * 0.09) / 0.5); x.style.transform = `translateX(${pon((1 - a) * -104, 1)}%)`; return pon(a) }); d.style.opacity = f; return r + pon(k) + pon(f) } }
  },
  /** Una cita. El texto entra a la vez que se lee. */
  cita(e, ctx) {
    const { n, d, w } = ctx.caja(e, 'cita', { pos: 'centro', alinea: ctx.estilo.vars['--alinea'] || 'centro' })
    d.innerHTML = `<div class="comillas">“</div><div class="cuerpo"><div class="linea">${rico(e.texto)}</div></div>${e.autor ? `<div class="autor tx">${rico(e.autor)}</div>` : ''}`
    let ws = []; const c = d.children[1]
    return {
      n, d, texto: true,
      listo() { ajusta(c, w - 40, ctx.H * 0.42, e.tam ?? parseFloat(ctx.estilo.vars['--tam-cita'] || 92) * ctx.grande(e), 38); ws = parte(c) },
      pinta(t) {
        const f = ctx.fin(t, e, 0.25), paso = Math.min(0.09, (e.dura * 0.55) / ws.length), r = revela(ws, t, ctx, { modo: e.entrada || 'borroso', paso, ya: false, retraso: 0.12 }), a = curva.sale(rampa(t, 0.1, 0.5))
        d.style.opacity = f; d.firstChild.style.opacity = a; if (e.autor) d.lastChild.style.opacity = rampa(t, paso * ws.length + 0.2, paso * ws.length + 0.6)
        return r + pon(f) + pon(a) + (e.autor ? pon(d.lastChild.style.opacity) : '')
      },
    }
  },
  /** Fecha y sitio, como sellados. */
  fecha(e, ctx) {
    const { n, d } = ctx.caja(e, 'fecha', { pos: 'arriba', alinea: 'izq', html: `<div class="f tx">${rico(e.texto || e.fecha)}</div>${e.lugar ? `<div class="l tx">${rico(e.lugar)}</div>` : ''}` })
    let ws = []
    return { n, d, texto: true, listo() { ws = parte(d, 'letra'); if (d.offsetWidth > n.clientWidth) d.style.fontSize = pon(n.clientWidth / d.offsetWidth * 0.99, 3) + 'em' }, pinta(t) { const f = ctx.fin(t, e), v = e.ya ? ws.length : Math.floor(ctx.tq(t) * (e.vel ?? 26)); ws.forEach((w, i) => { w.style.opacity = i < v ? 1 : 0 }); d.style.opacity = f; d.classList.toggle('cursor', v < ws.length + 12 && Math.floor(t * 4) % 2 === 0); return Math.min(v, ws.length) + pon(f) + d.className } }
  },
  /** Tarjeta de capítulo a pantalla completa. */
  capitulo(e, ctx) {
    const fo = fondos.fondo({ ...e, tipo: 'fondo' }, ctx), n = crea('escena capitulo'), d = crea('dentro', `${e.numero !== undefined ? `<div class="numero"><span>${limpio(e.numero)}</span></div>` : ''}<div class="cuerpo"><div class="linea">${rico(e.texto)}</div></div>${e.sub ? `<div class="subtitulo tx">${rico(e.sub)}</div>` : ''}`)
    n.append(fo.n, d); let ws = []; const c = d.querySelector('.cuerpo'), nu = d.querySelector('.numero')
    return {
      n, d, texto: true, fondo: true, cubre: true, luz: fo.luz,
      listo() { const an = Math.min(ctx.W - 150, 1400); c.style.width = an + 'px'; ajusta(c, an, ctx.H * 0.4, e.tam ?? 184, 50); ws = parte(c) },
      pinta(t) { const f = ctx.fin(t, { ...e, queda: e.enPlano }), r = revela(ws, t, ctx, { modo: e.entrada, retraso: 0.12, ya: e.ya }), k = ctx.entra(t); if (nu) nu.firstChild.style.transform = `translateY(${pon((1 - k) * 100, 1)}%)`; const s = d.querySelector('.subtitulo'); if (s) s.style.opacity = rampa(t, 0.5, 0.8); d.style.transform = `scale(${pon(1 + 0.03 * lim(t / e.dura), 4)})`; n.style.opacity = f; return fo.pinta(t) + r + pon(k) + pon(t, 2) + pon(f) },
    }
  },
  /** Párrafo con marcador fluorescente en lo importante. */
  texto(e, ctx) {
    const { n, d, w, h } = ctx.caja(e, 'texto', { pos: 'centro', alinea: 'izq', html: `<div class="cuerpo">${rico(e.texto)}</div>` })
    return { n, d, texto: true, listo() { ajusta(d.firstChild, w, h * 0.8, e.tam ?? 64, 30); parte(d.firstChild) }, pinta(t) { const f = ctx.fin(t, e), k = e.ya ? 1 : curva.sale(t / 0.4), m = curva.suave(rampa(t, 0.35, 0.95)); d.style.opacity = Math.min(k, f); d.style.transform = `translateY(${pon((1 - k) * 26, 1)}px)`; d.style.setProperty('--m', pon(m * 100, 1) + '%'); return pon(k) + pon(m) + pon(f) } }
  },
  /** Bandas de texto que corren. */
  marquesina(e, ctx) {
    const n = crea('marquesina'), filas = e.filas ?? 3, tx = limpio(llano(e.texto)) + '&nbsp;<i>●</i>&nbsp;'
    n.style.cssText = `left:0;top:${e.y ?? ctx.H * 0.36}px;width:${ctx.W}px;transform:rotate(${e.giro ?? -4}deg) scale(1.12)`
    n.innerHTML = Array.from({ length: filas }, (_, i) => `<div class="banda b${i % 2}">${tx.repeat(12)}</div>`).join('')
    return { n, fondo: true, pinta(t) { const f = ctx.fin(t, e); [...n.children].forEach((b, i) => { const k = ctx.entra(t, i); b.style.transform = `translateX(${pon((i % 2 ? -1 : 1) * -((t * (e.vel ?? 260)) % 900) - (i % 2 ? 0 : 900) + (1 - k) * (i % 2 ? 1 : -1) * ctx.W * 1.4, 1)}px)` }); n.style.opacity = f; return pon(t, 3) + pon(f) } }
  },
  /** Número enorme con su frase: para listas de «3 errores». */
  numeral(e, ctx) {
    const { n, d } = ctx.caja(e, 'numeral', { pos: 'arriba', alinea: 'izq', html: `<div class="num"><span>${limpio(e.numero)}</span></div><div class="cuerpo"><div class="linea">${rico(e.texto)}</div></div>` })
    let ws = []
    return { n, d, texto: true, listo() { const c = d.lastChild; ajusta(c, c.clientWidth, ctx.H * 0.2, e.tam ?? 96 * ctx.grande(e), 36); ws = parte(c) }, pinta(t) { const f = ctx.fin(t, e), k = e.ya ? 1 : ctx.entra(t); d.firstChild.firstChild.style.transform = `translateY(${pon((1 - k) * 110, 1)}%)`; d.style.opacity = f; return revela(ws, t, ctx, { retraso: 0.1, ya: e.ya, modo: e.entrada }) + pon(k) + pon(f) } }
  },
  cuenta_atras(e, ctx) {
    const { n, d } = ctx.caja(e, 'cuenta', { pos: 'centro', html: '<span class="tx"></span>' }), s = d.firstChild, de = e.desde ?? 3
    return { n, d, texto: true, pinta(t) { const q = Math.min(de - 1, Math.floor((t / e.dura) * de)), l = t - (q * e.dura) / de, k = muelle(l + 0.02, 3.4, 0.5); s.textContent = de - q; d.style.transform = `scale(${pon(1.6 - 0.6 * k, 3)})`; d.style.opacity = lim(k * 3); return q + pon(k, 3) } }
  },
}
