// Números, gráficos, listas y comparaciones.
import { cifra, crea, curva, lim, limpio, llano, mezcla, muelle, pon, rampa, rico, svg } from '../nucleo.js'

/** Un número con ruedas, como un cuentakilómetros: cada cifra gira hasta la suya, con su desenfoque de movimiento. */
let nRuedas = 0
export function ruedas(texto, dura = 1.2) {
  const n = crea('cifra'), rs = []
  for (const c of String(texto)) {
    if (/\d/.test(c)) {
      const v = 1 + Math.min(2, rs.length), tope = v * 10 + +c, id = `rd${++nRuedas}`
      const r = crea('rd', `<svg width="0" height="0"><filter id="${id}" x="-20%" y="-20%" width="140%" height="140%" color-interpolation-filters="sRGB"><feGaussianBlur/></filter></svg><span>${Array.from({ length: tope + 1 }, (_, i) => `<b>${i % 10}</b>`).join('')}</span>`, 'span')
      rs.push({ r, id, borra: r.querySelector('feGaussianBlur'), tira: r.lastChild, tope }); n.append(r)
    } else n.append(crea(/[^\s.,]/.test(c) ? 'un_' : '', limpio(c), 'span'))
  }
  const donde = (r, i, k) => curva.sale5(lim(k * (1 + rs.length * 0.09) - i * 0.09)) * r.tope
  return {
    n,
    pon(k) {
      let f = ''
      rs.forEach((r, i) => {
        const x = donde(r, i, k), falta = r.tope - x, va = x - donde(r, i, k - 1 / (30 * dura)), s = falta > 0.004 ? Math.min(0.3, 0.15 * va) : 0 // lo que se mueve en medio fotograma
        r.tira.style.transform = `translateY(${pon(-(falta > 0.004 ? x : r.tope) * 1.04, 3)}em)`
        r.tira.children[r.tope - 1].style.opacity = pon(lim((falta - 0.05) / 0.4), 2) // la de antes se va sin dejar el borde asomando
        r.r.classList.toggle('quieta', falta <= 0.004); r.r.style.setProperty('--des', pon(0.24 * lim(falta * 0.9), 3) + 'em')
        if (s > 0.004) { r.borra.setAttribute('stdDeviation', `0 ${pon(s * parseFloat(getComputedStyle(r.r).fontSize), 1)}`); r.r.style.filter = `url(#${r.id})` } else r.r.style.filter = ''
        f += pon(x, 2) + ' '
      })
      return f
    },
  }
}
/** La sombra de la letra, pasada a sombra de la caja: la de dentro de una rueda deja ver el recorte. */
export function sombraFuera(n) {
  n.style.textShadow = n.style.filter = ''
  const g = getComputedStyle(n), xs = [...g.textShadow.matchAll(/([a-z]+\([^)]*\))\s(-?[\d.]+)px\s(-?[\d.]+)px\s(-?[\d.]+)px/g)]
  if (xs.length) n.style.cssText += `;text-shadow:none;filter:${g.filter === 'none' ? '' : g.filter + ' '}${xs.map(([, c, x, y, r]) => `drop-shadow(${x}px ${y}px ${r / 2}px ${c})`).join(' ')}`
}
const tarjeta = (e, ctx, def = true) => ((e.tarjeta ?? def) ? ' tj' : '')
const cabeza = (e) => (e.titulo ? `<div class="titulo_">${rico(e.titulo)}</div>` : '')
const pie = (e) => (e.fuente ? `<div class="fuente tx">${limpio(e.fuente)}</div>` : '')
const num = (v, e, idioma) => limpio(e.antes || '') + cifra(v, e.dec ?? (Number.isInteger(v) ? 0 : 1), idioma) + limpio(e.unidad || '')
/** Cuándo aparece el punto i de una serie. */
const turno = (x, i, e, paso) => (typeof x === 'object' && x?.en !== undefined ? x.en : 0.25 + i * (e.paso ?? paso))
/** Una curva suave que pasa por todos los puntos sin pasarse. */
function suave(ps) {
  const n = ps.length, m = [], d = []
  for (let i = 0; i < n - 1; i++) d.push((ps[i + 1][1] - ps[i][1]) / (ps[i + 1][0] - ps[i][0] || 1))
  for (let i = 0; i < n; i++) m.push(i === 0 ? d[0] : i === n - 1 ? d[n - 2] : d[i - 1] * d[i] <= 0 ? 0 : (2 * d[i - 1] * d[i]) / (d[i - 1] + d[i]))
  return 'M' + ps[0].map((v) => pon(v, 1)) + ps.slice(1).map((p, i) => { const h = (p[0] - ps[i][0]) / 3; return `C${pon(ps[i][0] + h, 1)},${pon(ps[i][1] + m[i] * h, 1)} ${pon(p[0] - h, 1)},${pon(p[1] - m[i + 1] * h, 1)} ${pon(p[0], 1)},${pon(p[1], 1)}` }).join('')
}

export default {
  /** Un número enorme. */
  async dato(e, ctx) {
    const v = e.valor ?? parseFloat(String(e.hasta ?? '0').replace(/\./g, '').replace(',', '.')), dec = e.dec ?? (Number.isInteger(v) ? 0 : 1), { n, d, w } = ctx.caja(e, 'dato' + (e.tarjeta ? ' con-tj' : ''), { pos: 'centro', alinea: ctx.estilo.vars['--alinea'] || 'centro' })
    if (e.tarjeta) d.classList.add('tj')
    const de = e.desde ?? 0, dura = e.cuenta ?? Math.min(1.3, Math.max(0.6, e.dura * 0.45))
    const c = crea('num_'), r = e.modo === 'cuenta' ? null : ruedas(cifra(v, dec, ctx.idioma), dura), txt = r ? r.n : crea('cifra')
    if (!r) txt.textContent = cifra(v, dec, ctx.idioma)
    if (e.antes) txt.prepend(crea('un', limpio(e.antes) + ' ', 'span'))
    if (e.despues || e.unidad) txt.append(crea('un', limpio(e.despues || e.unidad), 'span'))
    if (e.icono) { const i = await ctx.icono(e.icono); i.style.cssText = 'font-size:3em;margin-bottom:.25em;color:var(--acento)' + (n.style.alignItems === 'center' ? ';margin-left:auto;margin-right:auto' : ''); d.append(i) }
    c.append(txt); d.append(c)
    if (e.texto) d.append(crea('que', rico(e.texto)))
    if (e.barra) d.append(crea('pista', '<i></i>'))
    if (e.fuente) d.append(crea('sub_ tx', limpio(e.fuente)))
    return {
      n, d, texto: true,
      listo() { const m = e.tam ?? (ctx.movil ? 330 : 260) * (ctx.hueco(e).sola && !e.tarjeta ? 1.85 : 1); txt.style.fontSize = '100px'; txt.style.fontSize = Math.floor(Math.min(m, (w * (e.tarjeta ? 0.88 : 0.98) * 100) / txt.offsetWidth)) + 'px'; if (r) sombraFuera(txt) },
      pinta(t) {
        const k = rampa(t, 0.05, 0.05 + dura), f = ctx.aparece(d, e, t, { desde: 0.86, sube: 30 }); let g = ''
        if (r) g = r.pon(k); else { const x = mezcla(de, v, curva.sale5(k)); g = cifra(x, dec, ctx.idioma); const s = [...txt.childNodes].find((y) => y.nodeType === 3); s.data = g }
        const q = d.querySelector('.que'), a = curva.sale(rampa(t, 0.22, 0.5)); if (q) { q.style.opacity = a; q.style.transform = `translateY(${pon((1 - a) * 24, 1)}px)` }
        if (e.barra) d.querySelector('.pista i').style.transform = `scaleX(${pon((curva.sale5(k) * v) / (e.de ?? 100), 4)})`
        // Al llegar, un golpecito
        const p = t - 0.05 - dura; txt.style.transform = p > 0 && p < 0.4 ? `scale(${pon(1 + 0.05 * Math.sin((p / 0.4) * Math.PI) * (1 - p / 0.4), 4)})` : ''
        return f + g + pon(a) + txt.style.transform
      },
    }
  },
  /** Barras tumbadas (o de pie, con `columnas`). Una resaltada y las demás apagadas: se entiende sin leer. */
  barras(e, ctx) {
    const { n, d } = ctx.caja(e, 'grafico ' + (e.columnas ? 'columnas' : 'barras'), { pos: 'centro', alinea: 'izq', ancho: 1150 }), ds = e.datos, max = e.max ?? Math.max(...ds.map((x) => x.v))
    d.className += tarjeta(e, ctx)
    const alguna = ds.some((x) => x.resalta), si = (x) => (alguna ? x.resalta : true)
    d.innerHTML = cabeza(e) + (e.columnas
      ? `<div class="zona">${ds.map((x) => `<div class="c${si(x) ? ' si' : ''}"><div class="v tx"></div><i style="height:${pon((86 * x.v) / max, 1)}%"></i></div>`).join('')}</div><div class="pie">${ds.map((x) => `<span class="tx${si(x) ? ' si' : ''}">${rico(x.t)}</span>`).join('')}</div>`
      : ds.map((x) => `<div class="b${si(x) ? ' si' : ''}"><div class="fila"><span class="tx">${rico(x.t)}</span><span class="v tx"></span></div><div class="p"><i style="width:${pon((100 * x.v) / max, 1)}%"></i></div></div>`).join('')) + pie(e)
    const vs = [...d.querySelectorAll('.v')], is = [...d.querySelectorAll('i')], gs = e.columnas ? [...d.querySelectorAll('.c')] : [...d.querySelectorAll('.b')]
    return {
      n, d, texto: true,
      pinta(t) {
        const f = ctx.aparece(d, e, t, { desde: 0.92, sube: 60 })
        return f + ds.map((x, i) => { const k = curva.sale5((t - turno(x, i, e, 0.12)) / 0.9), a = lim(k * 5); is[i].style.transform = e.columnas ? `scaleY(${pon(k, 4)})` : `scaleX(${pon(k, 4)})`; vs[i].textContent = llano((e.antes || '') + cifra(x.v * k, e.dec ?? (Number.isInteger(x.v) ? 0 : 1), ctx.idioma) + (e.unidad || '')); gs[i].style.opacity = e.columnas ? 1 : a; if (e.columnas) vs[i].style.opacity = a; return pon(k, 3) }).join()
      },
    }
  },
  /** Una línea que se dibuja sola y va cantando el valor. */
  linea(e, ctx) {
    const { n, d } = ctx.caja(e, 'grafico linea_', { pos: 'centro', alinea: 'izq', ancho: 1150 })
    d.className += tarjeta(e, ctx)
    d.innerHTML = cabeza(e) + '<div class="lz" style="position:relative"></div>' + pie(e)
    const z = d.querySelector('.lz'), vs = e.datos.map((x) => (typeof x === 'object' ? x.v : x)), ets = e.etiquetas || e.datos.map((x) => x?.t ?? '')
    let tr, ar, pu, glo, largo, A, notas = [], X, Y, ps = []
    /** Dónde va el valor: encima del punto y sin tapar lo ya dibujado. */
    const valorEn = (p) => { const w = glo.offsetWidth / 2, x = lim(p.x, w - 10, A - w + 10); return [x, Math.min(p.y, ...ps.filter((q) => q.x > x - w - 10 && q.x < Math.min(p.x, x + w + 10)).map((q) => q.y)) - 28] }
    return {
      n, d, texto: true,
      listo() {
        const an = z.offsetWidth, cabe = n.clientHeight - d.offsetHeight - 80, al = e.proporcion ? an * e.proporcion : Math.max(an * 0.3, Math.min(an * 0.62, cabe > 0 ? cabe : 1e4)), mi = e.min ?? Math.min(0, ...vs), ma = e.max ?? Math.max(...vs) * 1.12; A = an
        X = (i) => 8 + (i / (vs.length - 1)) * (an - 16); Y = (v) => al - ((v - mi) / (ma - mi || 1)) * al
        const c = suave(vs.map((v, i) => [X(i), Y(v)])), id = 'a' + ctx.semilla
        const s = svg(`<defs><linearGradient id="${id}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="var(--acento)" stop-opacity=".42"/><stop offset="1" stop-color="var(--acento)" stop-opacity="0"/></linearGradient><clipPath id="c${id}"><rect x="-20" y="-50" width="0" height="${al + 60}"/></clipPath></defs>
          ${[0, 1, 2, 3].map((i) => `<line class="ra" x1="0" x2="${an}" y1="${pon((al * i) / 3, 1)}" y2="${pon((al * i) / 3, 1)}"/>`).join('')}
          <path d="${c}L${X(vs.length - 1)},${al}L${X(0)},${al}Z" fill="url(#${id})" clip-path="url(#c${id})"/><path class="tr" d="${c}"/><circle class="pu" r="13"/>
          ${ets.map((x, i) => (x === '' || (ets.length > 7 && i % Math.ceil(ets.length / 5) && i !== ets.length - 1) ? '' : `<text class="ej" x="${X(i)}" y="${al + 46}" text-anchor="${i === 0 ? 'start' : i === ets.length - 1 ? 'end' : 'middle'}">${limpio(x)}</text>`)).join('')}`, { width: an, height: al + 60 })
        z.append(s); tr = s.querySelector('.tr'); ar = s.querySelector('rect'); pu = s.querySelector('.pu'); largo = tr.getTotalLength()
        glo = crea('glo tx', num(vs.at(-1), { ...e, dec: e.dec ?? 0 }, ctx.idioma)); z.append(glo)
        // Cada nota, donde menos lejos quede de su punto sin pisar la línea, ni otra nota, ni el valor del final
        ps = Array.from({ length: 241 }, (_, i) => tr.getPointAtLength((largo * i) / 240))
        const fin = valorEn(ps[240])[1], ocupado = [[an - glo.offsetWidth - 6, fin - glo.offsetHeight - 6, an + 40, fin + 6]]
        notas = (e.notas || []).map((x) => {
          const q = crea('nt tx', `${rico(x.t)}<i></i>`); z.append(q)
          const w = q.offsetWidth, h = q.offsetHeight, px = X(x.i), py = Y(vs[x.i]); let mejor = null
          for (const [dx, pega] of [[-w / 2, 0], [-w + 26, 16], [-26, 16]]) {
            const a = lim(px + dx, -10, an - w + 10), ys = ps.filter((p) => p.x > a - 14 && p.x < a + w + 14).map((p) => p.y), sube = Math.min(py, ...ys) - 34 - h, baja = Math.max(py, ...ys) + 34
            for (const [y, cuesta] of [[sube, py - sube - h + (sube < -14 ? 900 : 0)], [baja, baja - py + 8 + (baja + h > al - 6 ? 900 : 0)]]) {
              const pisa = ocupado.some((c) => a < c[2] && a + w > c[0] && y < c[3] && y + h > c[1]), k = cuesta + pega + (pisa ? 700 : 0)
              if (!mejor || k < mejor.k) mejor = { k, a, y }
            }
          }
          const { a, y } = mejor, r = q.lastChild, encima = y < py
          q.style.left = a + 'px'; q.style.top = y + 'px'; ocupado.push([a - 8, y - 8, a + w + 8, y + h + 8])
          r.style.cssText = `left:${px - a}px;top:${encima ? h + 5 : py + 18 - y}px;height:${Math.max(0, encima ? py - 18 - y - h - 5 : y - py - 23)}px`
          return [q, x.i]
        })
      },
      pinta(t) {
        const f = ctx.aparece(d, e, t, { desde: 0.92, sube: 60 }), k = curva.suave(rampa(t, 0.3, 0.3 + (e.dibuja ?? Math.min(2.4, e.dura * 0.6)))), p = tr.getPointAtLength(largo * k)
        tr.style.strokeDasharray = largo; tr.style.strokeDashoffset = largo * (1 - k); ar.setAttribute('width', p.x + 20); pu.setAttribute('cx', p.x); pu.setAttribute('cy', p.y)
        const q = lim((p.x - 8) / (A - 16)) * (vs.length - 1), i = Math.min(vs.length - 2, Math.floor(q)), v = mezcla(vs[i], vs[i + 1], q - i)
        glo.innerHTML = num(k >= 1 ? vs.at(-1) : v, { ...e, dec: e.dec ?? 0 }, ctx.idioma); const [gx, gy] = valorEn(p); glo.style.left = gx + 'px'; glo.style.top = gy + 'px'
        for (const [x, j] of notas) x.style.opacity = j < vs.length - 1 ? lim((q - j) * 6) : lim((q - j) * 6 + 1)
        return f + pon(k, 4)
      },
    }
  },
  /** Puntos que van saliendo de uno en uno. */
  async lista(e, ctx) {
    const { n, d } = ctx.caja(e, 'lista', { pos: 'arriba', alinea: 'izq', ancho: 1150 }), ps = e.puntos.map((x) => (typeof x === 'string' ? { t: x } : x)), modo = e.modo || 'bien'
    d.className += tarjeta(e, ctx)
    if (e.titulo) d.append(crea('titulo_', rico(e.titulo)))
    const fs = []
    for (const [i, x] of ps.entries()) {
      const mal = x.mal ?? modo === 'mal', f = crea('p' + (mal ? ' mal' : '')), m = crea('mk')
      if (modo === 'numero') m.textContent = i + 1; else m.append(await ctx.icono(x.icono || (mal ? 'x' : 'check')))
      f.append(m, crea('tx', rico(x.t) + (x.detalle ? `<div class="dt">${rico(x.detalle)}</div>` : ''))); d.append(f); fs.push(f)
    }
    return {
      n, d, texto: true,
      pinta(t) {
        const f = ctx.aparece(d, e, t, { desde: 0.94, sube: 50 }), cu = ps.map((x, i) => turno(x, i, e, Math.min(0.7, (e.dura * 0.7) / ps.length)))
        const activo = cu.filter((x) => t >= x).length - 1
        return f + fs.map((x, i) => { const k = ctx.entra(t - cu[i]), a = Math.min(lim(k * 3), e.foco && i < activo ? 0.45 : 1); x.style.opacity = pon(a); x.style.transform = `translateX(${pon((1 - k) * -50, 1)}px)`; x.firstChild.style.transform = `scale(${pon(0.3 + 0.7 * k, 3)})`; return pon(k, 3) + pon(a) }).join()
      },
    }
  },
  async pasos(e, ctx) {
    const { n, d } = ctx.caja(e, 'pasos', { pos: 'arriba', alinea: 'izq', ancho: 1000 }), ps = e.puntos.map((x) => (typeof x === 'string' ? { t: x } : x))
    d.className += tarjeta(e, ctx); if (e.titulo) d.append(crea('titulo_', rico(e.titulo)))
    const fs = []
    for (const [i, x] of ps.entries()) { const p = crea('p', `<div class="n">${i + 1}</div><div class="t tx">${rico(x.t)}${x.detalle ? `<small>${rico(x.detalle)}</small>` : ''}</div>${i < ps.length - 1 ? '<div class="hilo"></div>' : ''}`); if (x.icono) p.firstChild.replaceChildren(await ctx.icono(x.icono)); d.append(p); fs.push(p) }
    return {
      n, d, texto: true,
      pinta(t) {
        const f = ctx.aparece(d, e, t, { desde: 0.94, sube: 50 })
        return f + fs.map((x, i) => { const en = turno(ps[i], i, e, Math.min(0.8, (e.dura * 0.7) / ps.length)), k = ctx.entra(t - en), sig = i < ps.length - 1 ? turno(ps[i + 1], i + 1, e, Math.min(0.8, (e.dura * 0.7) / ps.length)) : 0, h = curva.suave(rampa(t, en + 0.12, Math.max(en + 0.2, sig))); x.children[0].style.transform = `scale(${pon(k, 3)})`; x.children[1].style.opacity = lim(k * 2 - 0.3); x.children[1].style.transform = `translateX(${pon((1 - k) * 34, 1)}px)`; if (x.children[2]) x.children[2].style.transform = `scaleY(${pon(h, 3)})`; return pon(k, 3) + pon(h) }).join()
      },
    }
  },
  /** Dos columnas enfrentadas. */
  async comparativa(e, ctx) {
    const { n, d, h } = ctx.caja(e, 'vs', { pos: 'centro', alinea: 'centro', ancho: 1300 }), ls = [e.a, e.b], cols = [], pts = []
    for (const [i, l] of ls.entries()) {
      const c = crea('lado tj', `<div class="cab">${rico(l.titulo)}</div>`)
      if (l.imagen || l.clip) { const m = ctx.medio(l); c.prepend(m.n); cols[i] = m }
      for (const p of l.puntos || []) { const o = typeof p === 'string' ? { t: p } : p, mal = o.mal ?? (e.gana ? e.gana !== 'ab'[i] : i === 0), q = crea('pt'); const ic = await ctx.icono(mal ? 'x' : 'check', mal ? 'no' : 'si'); q.append(ic, crea('tx', rico(o.t), 'span')); c.append(q) }
      d.append(c); pts.push([...c.querySelectorAll('.pt')])
    }
    const cs = [...d.children]
    return {
      n, d, texto: true, espera: Promise.all(cols.map((m) => m?.espera)),
      listo() { // a solas en la pantalla, tan grande como quepa sin partir palabras
        if (!ctx.hueco(e).sola || !ctx.movil || e.escala) return
        const base = parseFloat(getComputedStyle(d).fontSize), xs = [...d.querySelectorAll('.tx, .cab')], filas = () => xs.map((x) => Math.round(x.offsetHeight / parseFloat(getComputedStyle(x).lineHeight))), son = filas()
        for (let k = 1.4; k > 1; k -= 0.04) { d.style.fontSize = base * k + 'px'; if (d.offsetHeight < h * 0.66 && xs.every((x) => x.scrollWidth <= x.clientWidth + 1) && filas().every((f, i) => f <= son[i])) return }
        d.style.fontSize = ''
      },
      pinta(t) {
        const f = ctx.fin(t, e), fin = e.gana ? curva.suave(rampa(t, e.dura * 0.62, e.dura * 0.62 + 0.35)) : 0; let r = ''
        cs.forEach((c, i) => {
          const k = ctx.entra(t - i * 0.14), g = e.gana ? (e.gana === 'ab'[i] ? 1 : -1) * fin : 0
          c.style.opacity = pon(Math.min(lim(k * 3), f) * (g < 0 ? 1 + 0.5 * g : 1)); c.style.transform = `translateX(${pon((1 - k) * (i ? 160 : -160), 1)}px) scale(${pon(1 + 0.045 * g, 4)})`; c.classList.toggle('gana', g > 0.5)
          pts[i].forEach((p, j) => { const en = 0.45 + (e.alterna === false ? j : j * 2 + i) * (e.paso ?? Math.min(0.32, (e.dura * 0.42) / (pts[0].length * 2))), q = ctx.entra(t - en); p.style.opacity = lim(q * 3); p.style.transform = `translateY(${pon((1 - q) * 22, 1)}px)`; r += pon(q) })
          r += pon(k, 3) + (cols[i]?.pinta(t, e.en) || '')
        })
        return r + pon(f) + pon(fin)
      },
    }
  },
  /** Fechas en una línea, con la cámara que va de una a otra. */
  cronologia(e, ctx) {
    const v = ctx.movil, { n, d, w, h } = ctx.caja(e, 'crono', { pos: 'arriba', alinea: 'izq' }), hs = e.hitos, U = ctx.unidad(w, e), foto = hs.some((x) => x.imagen || x.clip), paso = v ? U * (foto ? 19 : 10.4) : U * 15.5, cada = e.paso ?? (e.dura - 0.6) / hs.length
    n.style.overflow = 'hidden'; d.style.cssText = `position:absolute;left:0;top:0;width:${w}px;height:${h}px`
    const pista = crea('pista_'), via = crea('via', '<i></i>'); pista.style.cssText = 'position:absolute;inset:0'; d.append(pista); pista.append(via)
    if (v) via.style.cssText = `left:${U * 0.45}px;top:0;width:${U * 0.2}px;height:${paso * (hs.length - 1)}px`; else via.style.cssText = `top:${h * 0.5}px;left:0;height:${U * 0.2}px;width:${paso * (hs.length - 1)}px`
    const ms = [], ns = hs.map((x, i) => {
      const q = crea('h', `<div class="f tx">${rico(x.fecha)}</div><div class="t tx">${rico(x.t || x.texto || '')}</div>`), p = crea('pto')
      if (x.imagen || x.clip) { const m = ctx.medio(x); q.append(m.n); ms.push([m, i]) }
      if (v) { q.style.cssText = `left:${U * 2.1}px;top:${paso * i - U * 1.5}px;width:${w - U * 2.4}px`; p.style.cssText = `left:0;top:${paso * i - U * 0.55}px` }
      else { q.style.cssText = `left:${paso * i}px;top:${h * 0.5 + U * 1.3}px;width:${paso - U * 1.6}px`; p.style.cssText = `top:${h * 0.5 - U * 0.45}px;left:${paso * i}px` }
      pista.append(p, q); return [q, p]
    })
    return {
      n, d, texto: true, fondo: true, espera: Promise.all(ms.map(([m]) => m.espera)),
      pinta(t) {
        const f = ctx.fin(t, e), a = curva.sale(t / 0.35); let x = 0
        for (let i = 1; i < hs.length; i++) x += curva.suave5((t - 0.2 - (hs[i].en ?? i * cada)) / 0.55)
        pista.style.transform = v ? `translateY(${pon(h * (foto ? 0.3 : 0.44) - x * paso, 1)}px)` : `translateX(${pon(w * 0.12 - x * paso, 1)}px)`
        via.firstChild.style.transform = v ? `scaleY(${pon(x / (hs.length - 1), 4)})` : `scaleX(${pon(x / (hs.length - 1), 4)})`
        ns.forEach(([q, p], i) => { const c = 1 - lim(Math.abs(x - i)); q.style.opacity = pon(0.36 + 0.64 * c); q.style.transform = `scale(${pon(0.9 + 0.1 * c, 3)})`; q.style.transformOrigin = '0 20%'; p.style.transform = `scale(${pon((i <= x + 0.02 ? 1 : 0.6) + 0.35 * c, 3)})`; p.style.background = i <= x + 0.5 ? '' : 'var(--pz-raya)' })
        d.style.opacity = Math.min(a, f)
        return pon(x, 4) + pon(a) + pon(f) + ms.map(([m]) => m.pinta(t, e.en)).join()
      },
    }
  },
  /** «3 de cada 10», con personas. */
  proporcion(e, ctx) {
    const { n, d, w, h } = ctx.caja(e, 'propor', { pos: 'centro' }), de = e.de ?? 10, alto = e.forma === 'punto' ? 1 : 1.4, W = Math.min(w, 1000), H = h * (e.texto ? 0.74 : 0.92)
    // Las filas, completas siempre que se pueda: un muñeco suelto en la última distrae
    let col = e.columnas ?? de
    if (!e.columnas && de > 5) for (let c = 3, m = 9; c <= Math.max(12, Math.sqrt(de * 3)); c++) { const r = Math.ceil(de / c), k = Math.abs(Math.log((c / r) / ((W / H) * alto))) + (r * c > de ? 0.5 + (0.5 * (r * c - de)) / c : 0); if (k < m) { m = k; col = c } }
    const an = Math.min(W / col, H / Math.ceil(de / col) / (alto + 0.08)) * 0.93
    const p = e.forma === 'punto' ? '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9" fill="currentColor"/></svg>' : '<svg viewBox="0 0 24 34" fill="currentColor"><circle cx="12" cy="6" r="5"/><path d="M12 12.5c-5 0-8 2.6-8 7v6c0 1.5 1 2.5 2.4 2.5H7l.6 4.4c.1.9.8 1.6 1.7 1.6h5.4c.9 0 1.6-.7 1.7-1.6L17 28h.6c1.400 0 2.400-1 2.400-2.500v-6c0-4.400-3-7-8-7z"/></svg>'
    d.innerHTML = `<div class="g" style="grid-template-columns:repeat(${col},auto);gap:${pon(an * 0.15, 1)}px ${pon(an * 0.075, 1)}px">${`<div class="u" style="width:${pon(an, 1)}px;height:${pon(an * alto, 1)}px">${p}</div>`.repeat(de)}</div>${e.texto ? `<div class="que"><p>${rico(e.texto)}</p>${e.caen && e.antes ? `<p>${rico(e.antes)}</p>` : ''}</div>` : ''}`
    const us = [...d.querySelectorAll('.u')], a = e.valor ?? e.a, [q, q0] = d.querySelectorAll('.que p')
    // Con `caen`, los demás se van al suelo, y los que cuentan se juntan en el centro, más grandes
    const cae = e.caen ? (typeof e.caen === 'number' ? e.caen : Math.min(1.1, e.dura * 0.38)) : null, az = us.map(() => [ctx.r(), ctx.r(), ctx.r()]); let va = []
    if (cae !== null) n.classList.add('caen')
    return { n, d, texto: true, listo() {
      if (cae === null) return
      const g = d.querySelector('.g'), c2 = Math.min(a, Math.ceil(Math.sqrt(a * 2.1))), f2 = Math.ceil(a / c2), { offsetWidth: uw, offsetHeight: uh } = us[0], s = Math.min(3.4, (g.offsetWidth * 0.94) / c2 / (uw * 1.16), (g.offsetHeight * 0.86) / f2 / (uh * 1.12)), cw = uw * 1.16 * s, ch = uh * 1.12 * s
      va = us.slice(0, a).map((u, i) => { const fila = Math.floor(i / c2), en = fila === f2 - 1 ? a - fila * c2 : c2; return [g.offsetLeft + g.offsetWidth / 2 + ((i % c2) - (en - 1) / 2) * cw - u.offsetLeft - uw / 2, g.offsetTop + g.offsetHeight * 0.98 - (f2 - fila - 0.5) * ch - u.offsetTop - uh / 2, s] })
    }, pinta(t) {
      const f = ctx.fin(t, e), i0 = Math.min(0.05, 0.6 / de), en = cae ?? 0.55; let r = ''
      us.forEach((u, i) => {
        const k = ctx.entra(t - i * i0), si = i < a, c = si ? ctx.entra(t - en - i * Math.min(0.16, (cae !== null ? 0.4 : 0.9) / a)) : 0
        let x = 0, y = 0, g = 0, z = k * (1 + (cae !== null ? 0.28 : 0.16) * Math.sin(lim(c) * Math.PI))
        if (cae !== null && !si) { const q = Math.max(0, ctx.tq(t) - en - az[i][0] * 0.6); y = 2900 * q * q - 260 * q * (q < 0.4 ? 1 : 0.4 / q); x = (az[i][1] - 0.5) * 300 * q; g = (az[i][2] - 0.5) * 520 * q; u.style.visibility = y > ctx.H ? 'hidden' : '' }
        if (va[i]) { const q = curva.suave5(rampa(ctx.tq(t), en + 0.62 + (i / a) * 0.2, en + 1.2 + (i / a) * 0.2)); x = va[i][0] * q; y = va[i][1] * q; z *= mezcla(1, va[i][2], q) }
        u.style.transform = `translate(${pon(x, 1)}px,${pon(y, 1)}px) rotate(${pon(g, 1)}deg) scale(${pon(z, 3)})`; u.classList.toggle('si', c > 0.3); r += pon(z, 3) + pon(c) + pon(y, 0)
      })
      if (q) q.style.opacity = rampa(t, en + 0.05 + (cae !== null ? 0.6 : 0), en + 0.3 + (cae !== null ? 0.6 : 0)); if (q0) q0.style.opacity = pon(rampa(t, 0.1, 0.35) * (1 - rampa(t, en + 0.1, en + 0.35)), 3)
      d.style.opacity = f; return r + pon(f) + (q?.style.opacity || '') + (q0?.style.opacity || '')
    } }
  },
  /** Un porcentaje en un anillo. */
  anillo(e, ctx) {
    const { n, d, w, h } = ctx.caja(e, 'anillo', { pos: 'centro' }), D = Math.min(w, h, 700) * (e.escala ?? 1), g = D * 0.1, R = (D - g) / 2, L = 2 * Math.PI * R, r = ruedas(String(Math.round(e.valor)))
    d.append(svg(`<circle cx="${D / 2}" cy="${D / 2}" r="${R}" fill="none" stroke="var(--pz-raya)" stroke-width="${g}"/><circle cx="${D / 2}" cy="${D / 2}" r="${R}" fill="none" stroke="var(--acento)" stroke-width="${g}" stroke-linecap="round" stroke-dasharray="${L}"/>`, { width: D, height: D }))
    const b = crea('b'); r.n.append(crea('un', limpio(e.unidad ?? '%'), 'span')); b.append(r.n); if (e.texto) b.append(crea('que', rico(e.texto))); d.append(b); const c = d.querySelectorAll('circle')[1]
    return { n, d, texto: true, pinta(t) { const k = curva.sale5(rampa(t, 0.1, 1.4)); c.style.strokeDashoffset = L * (1 - (k * e.valor) / 100); return ctx.aparece(d, e, t, { desde: 0.7 }) + r.pon(rampa(t, 0.1, 1.3)) + pon(k, 4) } }
  },
  /** Una tabla que se llena fila a fila. */
  tabla(e, ctx) {
    const { n, d } = ctx.caja(e, 'tabla', { pos: 'centro', alinea: 'izq', ancho: 1200 })
    d.className += tarjeta(e, ctx)
    const cs = Math.max(...e.filas.map((f) => f.length)) - 1, uno = cs > 1 ? 38 : 48
    d.innerHTML = cabeza(e) + `<table>${cs > 0 ? `<colgroup><col style="width:${uno}%">${`<col style="width:${pon((100 - uno) / cs, 1)}%">`.repeat(cs)}</colgroup>` : ''}${e.cabecera ? `<tr>${e.cabecera.map((x) => `<th class="tx">${rico(x)}</th>`).join('')}</tr>` : ''}${e.filas.map((f, i) => `<tr class="f_${(e.resalta ?? -1) === i ? ' si' : ''}">${f.map((x) => `<td class="tx">${rico(x)}</td>`).join('')}</tr>`).join('')}</table>` + pie(e)
    const fs = [...d.querySelectorAll('.f_')]
    return { n, d, texto: true, pinta(t) { return ctx.aparece(d, e, t, { desde: 0.94, sube: 50 }) + fs.map((x, i) => { const k = ctx.entra(t - turno({}, i, e, 0.16)); x.style.opacity = lim(k * 2); x.style.transform = `translateX(${pon((1 - k) * -36, 1)}px)`; return pon(k) }).join() } }
  },
}
void muelle
