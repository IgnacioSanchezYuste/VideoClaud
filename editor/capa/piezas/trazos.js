// Lo que se dibuja encima: flechas, círculos, subrayados, pegatinas, focos, lupas y confeti.
import { azar, camino, crea, curva, lienzo, lim, llano, mezcla, muelle, pon, rampa, rico, ruido, svg, trazo } from '../nucleo.js'

/** Puntos de una curva de Bézier. */
const bez = (a, c, b, n = 34) => Array.from({ length: n }, (_, i) => { const t = i / (n - 1), q = 1 - t; return [q * q * a[0] + 2 * q * t * c[0] + t * t * b[0], q * q * a[1] + 2 * q * t * c[1] + t * t * b[1]] })
const parcial = (pts, k) => { const n = Math.max(2, Math.ceil(pts.length * k)); return pts.slice(0, n) }
/** Dibuja una línea a mano (o limpia, según el estilo) hasta k. */
function raya(p, pts, k, g, s, ctx, t) {
  if (k <= 0) { p.setAttribute('d', ''); return '0' }
  const mano = ctx.estilo.vars['--trazo'] !== 'limpio', q = mano && ctx.mov.fps ? Math.floor(t * 7) % 3 : 0 // en los estilos a mano el trazo «hierve»
  if (mano) { p.setAttribute('d', trazo(parcial(pts, k), g * 0.62, s + q * 31, 0.5)); p.setAttribute('stroke', 'none'); p.setAttribute('fill', 'currentColor') } else { p.setAttribute('d', camino(parcial(pts, k), false)); p.setAttribute('fill', 'none'); p.setAttribute('stroke', 'currentColor'); p.setAttribute('stroke-width', g); p.setAttribute('stroke-linecap', 'round'); p.setAttribute('stroke-linejoin', 'round') }
  return pon(k, 3) + '.' + q
}
const hoja = (ctx, clase, e) => { const n = crea('trazo_ ' + clase), s = svg('', { width: ctx.W, height: ctx.H }); n.style.cssText = `left:0;top:0;width:${ctx.W}px;height:${ctx.H}px`; n.style.color = e.color ? ctx.color(e.color) : ''; n.append(s); return { n, s, p: (c = '') => { const x = document.createElementNS('http://www.w3.org/2000/svg', 'path'); if (c) x.setAttribute('class', c); s.append(x); return x } } }

export default {
  /** Una flecha de `de` a `a` (en píxeles), con un texto si quieres. */
  flecha(e, ctx) {
    const h = hoja(ctx, 'flecha', e), [a, b] = [e.de, e.a], l = Math.hypot(b[0] - a[0], b[1] - a[1]), cu = e.curva ?? 0.28, c = [(a[0] + b[0]) / 2 - (b[1] - a[1]) * cu, (a[1] + b[1]) / 2 + (b[0] - a[0]) * cu], pts = bez(a, c, b), g = e.grosor ?? 17, an = Math.atan2(b[1] - c[1], b[0] - c[0]), L = e.punta ?? Math.min(84, l * 0.32), s = ctx.semilla
    const p = h.p(), q1 = h.p(), q2 = h.p(), al = (d) => bez(b, [b[0] - Math.cos(an + d * 0.55) * L * 0.5, b[1] - Math.sin(an + d * 0.55) * L * 0.5], [b[0] - Math.cos(an + d * 0.62) * L, b[1] - Math.sin(an + d * 0.62) * L], 14), A1 = al(1), A2 = al(-1); let tx
    if (e.texto) { tx = crea('letrero tx', rico(e.texto)); const arriba = a[1] < b[1]; tx.style.cssText = `position:absolute;left:${lim(a[0], 200, ctx.W - 200)}px;top:${a[1] + (arriba ? -26 : 26)}px;transform:translate(-50%,${arriba ? -100 : 0}%)`; h.n.append(tx) }
    return { n: h.n, d: tx, texto: !!tx, pinta(t) { const f = ctx.fin(t, e); h.n.style.opacity = f; if (tx) tx.style.opacity = lim(t / 0.15); return raya(p, pts, curva.suave(t / 0.32), g, s, ctx, t) + raya(q1, A1, rampa(t, 0.28, 0.38), g, s + 1, ctx, t) + raya(q2, A2, rampa(t, 0.36, 0.46), g, s + 2, ctx, t) + pon(f) + (tx ? pon(tx.style.opacity) : '') } }
  },
  /** Rodea, subraya, tacha o encuadra algo: x, y es el centro. */
  marca(e, ctx) {
    const h = hoja(ctx, 'marca', e), { x, y, w = 300, h: H = 160 } = e, tipo = e.forma || 'circulo', g = e.grosor ?? 16, r = ruido(ctx.semilla), P = []
    const O = (v = 1.15, d = 0) => Array.from({ length: 60 }, (_, i) => { const a = -2.2 + (i / 59) * 6.283 * v, k = 1 + 0.05 * r(i * 0.12 + d) + (i / 59) * 0.05; return [x + (Math.cos(a) * w * k) / 2, y + (Math.sin(a) * H * k) / 2] }), Lh = (yy, d = 0) => Array.from({ length: 30 }, (_, i) => [x - w / 2 + (w * i) / 29, yy + r(i * 0.16 + d) * 7 + Math.sin(i * 0.11) * 5])
    if (tipo === 'circulo') P.push(O(), ...(e.doble ? [O(1.06, 30)] : []))
    else if (tipo === 'subraya') P.push(Lh(y + H / 2), ...(e.doble ? [Lh(y + H / 2 + g * 1.6, 20).reverse()] : []))
    else if (tipo === 'tacha') P.push(...[Lh(y, 3).map(([a, b], i) => [a, b - H * 0.18 + (i / 29) * H * 0.36])], ...(e.doble === false ? [] : [Lh(y, 9).map(([a, b], i) => [a, b + H * 0.18 - (i / 29) * H * 0.36]).reverse()]))
    else if (tipo === 'garabato') P.push(Array.from({ length: 90 }, (_, i) => { const k = i / 89; return [x - w / 2 + w * k + Math.sin(i * 0.9) * 14, y + Math.sin(i * 0.95) * (H / 2) * (0.75 + 0.25 * r(i * 0.3))] }))
    else if (tipo === 'caja') { const q = [[x - w / 2, y - H / 2], [x + w / 2, y - H / 2], [x + w / 2, y + H / 2], [x - w / 2, y + H / 2]]; P.push([...q, q[0]].flatMap((a, i, l) => (l[i + 1] ? bez(a, [(a[0] + l[i + 1][0]) / 2 + r(i) * 6, (a[1] + l[i + 1][1]) / 2 + r(i + 9) * 6], l[i + 1], 14) : []))) }
    else if (tipo === 'esquinas') { const m = Math.min(w, H) * 0.24; for (const [a, b] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) { const X = x + (a * w) / 2, Y = y + (b * H) / 2; P.push([[X, Y - b * m], [X, Y - b * m * 0.5], [X, Y], [X - a * m * 0.5, Y], [X - a * m, Y]]) } }
    else throw Error(`marca: no existe la forma «${tipo}». Hay: circulo, subraya, tacha, garabato, caja, esquinas`)
    const ps = P.map(() => h.p()), du = e.dibuja ?? 0.38, junto = tipo === 'esquinas'
    return { n: h.n, pinta(t) { const f = ctx.fin(t, e); h.n.style.opacity = f; return ps.map((p, i) => raya(p, P[i], curva.suave((t - (junto ? 0 : i * du * 0.8)) / du), g, ctx.semilla + i, ctx, t)).join() + pon(f) } }
  },
  /** Un icono que se dibuja solo. */
  async icono(e, ctx) {
    const { n, d } = ctx.caja(e, 'icono_', { pos: 'centro' }), i = await ctx.icono(e.icono || e.nombre), T = e.tam ?? 260; i.style.fontSize = T + 'px'; if (e.color) i.style.color = ctx.color(e.color); if (e.grosor) i.setAttribute('stroke-width', e.grosor); const q = crea(e.placa === false ? '' : 'placa'); q.append(i); d.append(q); if (e.texto) d.append(crea('tx pie_', rico(e.texto)))
    const ps = [...i.children]; ps.forEach((p) => { p.style.strokeDasharray = '1 1' })
    return { n, d, texto: !!e.texto, pinta(t) { return ctx.aparece(d, e, t, { desde: 0.5 }) + ps.map((p, j) => { const k = e.ya ? 1 : curva.suave((t - 0.1 - j * 0.07) / 0.4); p.style.strokeDashoffset = 1 - k; p.style.opacity = k > 0.01 ? 1 : 0; return pon(k) }).join() } }
  },
  /** Una pegatina: emoji, imagen recortada o palabra. */
  pegatina(e, ctx) {
    const T = e.tam ?? 280, n = crea('pega'), d = crea('dentro'), q = crea('cosa'); n.style.cssText = `left:${(e.x ?? ctx.W / 2) - T / 2}px;top:${(e.y ?? ctx.H * 0.4) - T / 2}px;width:${T}px;height:${T}px`; let m
    if (e.imagen) { m = ctx.medio(e, { entero: true }); m.n.style.cssText = 'width:100%;height:100%;overflow:visible'; q.append(m.n) } else if (e.emoji) { q.textContent = e.emoji; q.style.fontSize = T * 0.78 + 'px'; q.classList.add('emo') } else { q.className = 'cosa pal tt'; q.innerHTML = rico(e.texto); q.style.fontSize = Math.min(T * 0.5, (T * 1.9) / Math.max(3, llano(e.texto).length)) + 'px' }
    if (e.borde !== false && !e.texto) { const b = Math.max(3, T * 0.022); q.style.filter = `drop-shadow(${b}px 0 0 #fff) drop-shadow(${-b}px 0 0 #fff) drop-shadow(0 ${b}px 0 #fff) drop-shadow(0 ${-b}px 0 #fff) drop-shadow(0 ${b * 2}px ${b * 2}px rgba(0,0,0,.35))` }
    d.append(q); n.append(d); const g = e.giro ?? -8 + ctx.r() * 16
    return { n, d, espera: m?.espera, pinta(t) { const f = ctx.fin(t, e), k = e.ya ? 1 : muelle(ctx.tq(t) + 0.02, 3, 0.42), b = ctx.mov.fps ? (Math.floor(t * 5) % 2 ? 1.6 : -1.6) : Math.sin(t * 2.1) * 1.8; d.style.transform = `rotate(${pon(g + b + (1 - k) * -40, 2)}deg) scale(${pon(k, 3)})`; d.style.opacity = f; return pon(k, 3) + pon(b, 2) + pon(f) } }
  },
  /** Apaga todo menos una zona. */
  foco(e, ctx) {
    const { W, H } = ctx, h = hoja(ctx, 'foco', e), p = h.p(), { x = W / 2, y = H * 0.4, w = 420, h: hh = 420 } = e, r = e.redondo ?? true; p.setAttribute('fill-rule', 'evenodd'); p.setAttribute('fill', `rgba(4,5,8,${e.oscuro ?? 0.72})`)
    return { n: h.n, fondo: true, pinta(t) { const f = ctx.fin(t, e), k = e.ya ? 1 : curva.sale5(t / 0.5), a = (w / 2) * mezcla(3, 1, k), b = (hh / 2) * mezcla(3, 1, k); p.setAttribute('d', `M0 0H${W}V${H}H0Z` + (r ? `M${x - a} ${y}a${a} ${b} 0 1 0 ${2 * a} 0a${a} ${b} 0 1 0 ${-2 * a} 0Z` : `M${x - a} ${y - b}h${2 * a}v${2 * b}h${-2 * a}Z`)); h.n.style.opacity = Math.min(f, lim(k * 1.5)); return pon(k, 3) + pon(f) } }
  },
  /** Una lupa sobre el propio vídeo. */
  lupa(e, ctx) {
    const T = e.tam ?? 460, z = e.zoom ?? 2.2, n = crea('lupa'), d = crea('dentro'), c = lienzo(T, T), g = c.getContext('2d'), X = e.x ?? ctx.W / 2, Y = e.y ?? ctx.H * 0.4, [px, py] = e.pon || [X, Y - T * 0.75]; d.append(c); n.append(d); n.style.cssText = `left:${px - T / 2}px;top:${py - T / 2}px;width:${T}px;height:${T}px`
    return { n, d, pinta(t) { const f = ctx.aparece(d, e, t, { desde: 0.2 }), i = Math.round((e.en + t) * ctx.fps); ctx.F.dibuja(g, 'base', T / 2 - X * z, T / 2 - Y * z, ctx.W * z, ctx.H * z); return f + '#' + i } }
  },
  /** Rayos que salen de un punto: para celebrar o señalar. */
  estallido(e, ctx) {
    const h = hoja(ctx, 'estallido', e), x = e.x ?? ctx.W / 2, y = e.y ?? ctx.H * 0.4, R = e.radio ?? 300, N = e.rayos ?? 14, ps = Array.from({ length: N }, () => h.p()), r = azar(ctx.semilla), ls = ps.map(() => 0.75 + r() * 0.5)
    return { n: h.n, pinta(t) { const k = rampa(t, 0, e.dibuja ?? 0.5), a = curva.sale5(k), b = curva.sale(rampa(k, 0.25, 1)); ps.forEach((p, i) => { const g = (i / N) * 6.283 + 0.1, l = ls[i] * R, i0 = R * 0.35 + l * b, i1 = R * 0.35 + l * a; p.setAttribute('d', k >= 1 ? '' : `M${x + Math.cos(g) * i0} ${y + Math.sin(g) * i0}L${x + Math.cos(g) * i1} ${y + Math.sin(g) * i1}`); p.setAttribute('stroke', 'currentColor'); p.setAttribute('stroke-width', (e.grosor ?? 14) * (1 - k * 0.6)); p.setAttribute('stroke-linecap', 'round') }); return pon(k, 3) } }
  },
  confeti(e, ctx) {
    const { W, H } = ctx, n = crea('confeti'), c = lienzo(W / 2, H / 2), g = c.getContext('2d'), r = azar(ctx.semilla), V = ctx.vars(e), col = e.colores || [V['--acento'], V['--acento2'], V['--tinta'], '#ffffff'], ps = Array.from({ length: e.cuantos ?? 130 }, (_, i) => ({ l: i % 2, a: -1.57 + (r() - 0.5) * 1.1, v: 900 + r() * 1200, w: 9 + r() * 13, g: r() * 6, s: (r() - 0.5) * 14, c: col[i % col.length], d: r() * 0.12 })); n.style.cssText = `left:0;top:0;width:${W}px;height:${H}px`; c.style.cssText = `width:${W}px;height:${H}px`; n.append(c)
    return { n, fondo: true, pinta(t) { g.setTransform(0.5, 0, 0, 0.5, 0, 0); g.clearRect(0, 0, W, H); for (const p of ps) { const q = Math.max(0, t - p.d), a = p.a + (p.l ? -0.45 : 0.45), ro = 1 - Math.exp(-q * 1.7), x = (p.l ? W * 0.95 : W * 0.05) + (Math.cos(a) * p.v * ro) / 1.7 + Math.sin(q * 3 + p.g) * 22, y = H * 0.82 + (Math.sin(a) * p.v * ro) / 1.1 + 330 * q * q * 0.9; g.save(); g.translate(x, y); g.rotate(p.g + p.s * q); g.scale(1, Math.cos(q * 9 + p.g)); g.fillStyle = p.c; g.globalAlpha = lim((e.dura - t) * 3); g.fillRect(-p.w, -p.w * 0.55, p.w * 2, p.w * 1.1); g.restore() } return pon(t, 3) } }
  },
}
