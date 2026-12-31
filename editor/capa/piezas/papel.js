// Papel y fotos: documentos, periódicos, notas, collages, recortes con trama y sellos.
import { azar, camino, crea, curva, lienzo, lim, limpio, llano, mezcla, papel, parte, pon, rampa, rasgado, rico, svg, trazo } from '../nucleo.js'

const rgb = (c) => { const n = parseInt(c.slice(1), 16); return [n >> 16, (n >> 8) & 255, n & 255] }
/** Una imagen en puntos de imprenta. Devuelve un lienzo con la forma del original (si es un recorte, se respeta). */
export function trama(im, { ancho = 900, paso = 9, angulo = 0.35, tinta = '#141414', papel: pa = null, contraste = 1.35 } = {}) {
  const h = Math.round((ancho * im.naturalHeight) / im.naturalWidth), c = lienzo(ancho, h), g = c.getContext('2d', { willReadFrequently: true })
  g.drawImage(im, 0, 0, ancho, h)
  const d = g.getImageData(0, 0, ancho, h), o = d.data, [r1, g1, b1] = rgb(tinta), P = pa ? rgb(pa) : null, co = Math.cos(angulo), se = Math.sin(angulo), f = (2 * Math.PI) / paso
  for (let y = 0; y < h; y++) for (let x = 0; x < ancho; x++) {
    const i = (y * ancho + x) * 4; if (!o[i + 3]) continue
    let l = (0.3 * o[i] + 0.59 * o[i + 1] + 0.11 * o[i + 2]) / 255; l = lim((l - 0.5) * contraste + 0.54)
    const u = x * co - y * se, v = x * se + y * co, m = 0.5 + 0.25 * (Math.cos(u * f) + Math.cos(v * f)), k = lim((l - (1 - m)) * 5 + 0.5) // 1: papel, 0: tinta
    if (P) { o[i] = mezcla(r1, P[0], k); o[i + 1] = mezcla(g1, P[1], k); o[i + 2] = mezcla(b1, P[2], k) } else { o[i] = r1; o[i + 1] = g1; o[i + 2] = b1; o[i + 3] *= 1 - k }
  }
  g.putImageData(d, 0, 0)
  return c
}
/** Blanco y negro o a dos tintas. */
export function duotono(im, { ancho = 900, oscuro = '#141414', claro = '#f3ead8', contraste = 1.2 } = {}) {
  const h = Math.round((ancho * im.naturalHeight) / im.naturalWidth), c = lienzo(ancho, h), g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(im, 0, 0, ancho, h)
  const d = g.getImageData(0, 0, ancho, h), o = d.data, A = rgb(oscuro), B = rgb(claro)
  for (let i = 0; i < o.length; i += 4) { const l = lim(((0.3 * o[i] + 0.59 * o[i + 1] + 0.11 * o[i + 2]) / 255 - 0.5) * contraste + 0.5); for (let j = 0; j < 3; j++) o[i + j] = mezcla(A[j], B[j], l) }
  g.putImageData(d, 0, 0); return c
}
const hoja = (n, ctx, o = {}) => { n.style.backgroundImage = `url(${papel({ color: o.color || '#f6f1e4', mancha: o.mancha ?? 0.35, w: 500, h: 700, semilla: o.semilla || 3 })})`; n.style.backgroundSize = '1000px 1400px' }
/** Trata una foto según `tinta`: 'color' (tal cual), 'bn', 'trama' o 'duotono'. */
function tratada(e, ctx) {
  const m = ctx.medio(e), que = e.tinta || ctx.estilo.vars['--foto'] || 'color'
  if (m.clip || !m.im) { if (que !== 'color') m.n.style.filter = 'grayscale(1) contrast(1.15)'; return m }
  if (que === 'bn') m.n.style.filter = 'grayscale(1) contrast(1.18) brightness(1.02)'
  else if (que !== 'color') m.espera = m.espera.then(() => { const V = ctx.vars(e), c = que === 'trama' ? trama(m.im, { ancho: Math.min(1100, m.w), tinta: V['--c-negro'], papel: e.recorta ? '#ffffff' : V['--c-papel'] }) : duotono(m.im, { ancho: Math.min(1100, m.w), oscuro: V['--c-negro'], claro: V['--c-acento'] }); m.n.replaceChildren(c) })
  return m
}
const cinta = (r) => { const c = crea('celo'); c.style.cssText = `transform:rotate(${pon(-8 + r() * 16, 1)}deg)`; return c }
/** Entrada de cosas que caen sobre la mesa. */
function cae(n, k, giro, f = 1) { n.style.transform = `rotate(${pon(giro + (1 - k) * (giro > 0 ? 16 : -16), 2)}deg) scale(${pon(1.5 - 0.5 * k, 3)})`; n.style.opacity = Math.min(lim(k * 4), f) }

export default {
  /** Un documento con la frase importante marcada: la cámara va hasta ella. */
  documento(e, ctx) {
    const { W, H } = ctx, R = ctx.hueco(e), n = crea('documento'), d = crea('hoja'), an = Math.min(ctx.movil ? 960 : 1040, R.w * 1.02), clase = e.papel || 'informe'
    n.style.cssText = `left:0;top:0;width:${W}px;height:${H}px`
    d.className = 'hoja ' + clase; hoja(d, ctx, { color: clase === 'libro' ? '#f3ead6' : clase === 'carta' ? '#efe3c8' : '#f8f6f0', mancha: clase === 'informe' ? 0.12 : 0.7 })
    d.innerHTML = `${e.sello ? `<div class="sellado">${limpio(e.sello)}</div>` : ''}${e.cabecera ? `<div class="cab">${rico(e.cabecera)}</div>` : ''}${e.titulo ? `<h1>${rico(e.titulo)}</h1>` : ''}${e.autor ? `<div class="aut">${rico(e.autor)}</div>` : ''}<div class="cu">${String(e.texto).split('\n\n').map((p) => `<p>${rico(p)}</p>`).join('')}</div>${e.firma ? `<div class="firma">${limpio(e.firma)}</div>` : ''}`
    d.style.width = an + 'px'; n.append(d); const cu = d.querySelector('.cu'), lt = String(e.texto).length; if (lt < 260) cu.style.fontSize = lt < 130 ? '1.5em' : '1.25em' // pocas palabras: que se lean bien
    let ems = [], foco, alto
    return {
      n, d, texto: false, fondo: true,
      listo() {
        alto = d.offsetHeight; ems = [...d.querySelectorAll('.cu em, h1 em')]
        const b = d.getBoundingClientRect(), k = b.width / an, rs = ems.flatMap((x) => [...x.getClientRects()]).map((r) => [(r.left - b.left) / k, (r.top - b.top) / k, (r.right - b.left) / k, (r.bottom - b.top) / k])
        if (rs.length) foco = [Math.min(...rs.map((r) => r[0])), Math.min(...rs.map((r) => r[1])), Math.max(...rs.map((r) => r[2])), Math.max(...rs.map((r) => r[3]))]
        if (foco && (foco[2] - foco[0] > an * 0.5 || String(e.texto).length < 260)) { const q = ems[0].closest('p, h1').getBoundingClientRect(); foco[0] = (q.left - b.left) / k; foco[2] = (q.right - b.left) / k } // casi la línea entera, o un texto corto: que no se corte ninguna palabra
      },
      pinta(t) {
        const f = ctx.fin(t, e), k = e.ya ? 1 : ctx.entra(t, 0, 0.8), v = e.quieto || !foco ? 0 : curva.suave5(rampa(t, 0.45, 1.25)), g = e.giro ?? -2.4, cy = R.y + R.h / 2
        const s0 = Math.min(1, (R.h * 1.08) / alto) * (e.escala ?? 1), s1 = foco ? Math.min(2.3, W / (an * 0.6), (W * 0.86) / Math.max(420, foco[2] - foco[0]), (R.h * 0.62) / (foco[3] - foco[1])) : s0, s = mezcla(s0, s1, v) * (1 + 0.02 * lim(t / e.dura)), gi = mezcla(g, g * 0.35, v)
        const cx = mezcla(R.x + R.w / 2, R.escena ? W / 2 : R.x + R.w / 2, v), fx = mezcla(an / 2, foco ? (foco[0] + foco[2]) / 2 : 0, v), fy = mezcla(alto / 2, foco ? (foco[1] + foco[3]) / 2 : 0, v)
        d.style.transform = `translate(${pon(cx, 1)}px,${pon(cy + (1 - k) * H * 0.9, 1)}px) rotate(${pon(gi + (1 - k) * 9, 3)}deg) scale(${pon(s, 4)}) translate(${pon(-fx, 1)}px,${pon(-fy, 1)}px)`; n.style.opacity = f
        let r = ''; ems.forEach((x, i) => { const m = e.ya && e.quieto ? 1 : curva.suave(rampa(t, 0.85 + i * 0.45, 1.35 + i * 0.45)); x.style.setProperty('--m', pon(m * 100, 1) + '%'); r += pon(m) })
        return pon(k, 3) + pon(s, 4) + pon(f) + r + pon(fy, 1)
      },
    }
  },
  /** Portada de periódico. */
  periodico(e, ctx) {
    const { W, H } = ctx, R = ctx.hueco(e), n = crea('periodico'), d = crea('hoja'), an = Math.min(1000, R.w * 1.05), m = e.imagen || e.clip ? ctx.medio(e) : null
    n.style.cssText = `left:0;top:0;width:${W}px;height:${H}px`; hoja(d, ctx, { color: '#efe8d8', mancha: 0.6 }); d.style.width = an + 'px'
    const lineas = (k) => `<div class="col">${Array.from({ length: k }, (_, i) => `<i style="width:${i % 7 === 6 ? 55 + ((i * 13) % 30) : 96 + ((i * 7) % 5)}%"></i>`).join('')}</div>`
    d.innerHTML = `<div class="orejas"><span>${limpio(e.fecha || '')}</span><span>${limpio(e.seccion || '')}</span></div><div class="nom">${limpio(e.cabecera || 'El Diario')}</div><div class="tit">${rico(e.titular || e.texto)}</div>${e.entradilla ? `<div class="ent">${rico(e.entradilla)}</div>` : ''}<div class="cuerpo_">${lineas(m ? 17 : 13)}<div class="ft"></div>${lineas(m ? 17 : 13)}</div>`
    const ft = d.querySelector('.ft'); if (m) ft.append(m.n); else ft.remove()
    n.append(d); const T = d.querySelector('.tit'), ems = [...d.querySelectorAll('.tit em')]; let alto, ty
    if (m?.im) m.espera = m.espera.then(() => m.n.replaceChildren(trama(m.im, { ancho: 760, paso: 5.5, tinta: '#1c1a17', papel: '#e9e1cf' })))
    return {
      n, d, fondo: true, espera: m?.espera,
      listo() { alto = d.offsetHeight; ty = T.offsetTop + T.offsetHeight / 2 },
      pinta(t) {
        const f = ctx.fin(t, e), k = e.ya ? 1 : curva.sale5(t / 0.7), z = curva.suave5(rampa(t, 0.8, 1.7)), s = mezcla(Math.min(1, (R.h * 1.1) / alto), Math.min(1.35, (W * 0.98) / an), z) * (1 + 0.02 * lim(t / e.dura))
        d.style.transform = `translate(${R.x + R.w / 2}px,${R.y + R.h / 2}px) rotate(${pon((1 - k) * (e.gira === false ? 8 : 380) - 2.5 + z * 1.4, 2)}deg) scale(${pon(s * (0.15 + 0.85 * k), 4)}) translate(${-an / 2}px,${pon(-mezcla(alto / 2, Math.min(ty + alto * 0.12, alto / 2), z), 1)}px)`
        n.style.opacity = Math.min(f, lim(k * 4)); const q = curva.suave(rampa(t, 1.3, 1.8)); ems.forEach((x) => x.style.setProperty('--m', pon(q * 100, 1) + '%'))
        return pon(k, 3) + pon(s, 4) + pon(f) + pon(q) + (m?.pinta(t, e.en) || '')
      },
    }
  },
  /** Una nota escrita a mano, pegada con cinta. */
  nota(e, ctx) {
    const { n, d } = ctx.caja(e, 'nota', { pos: 'centro', ancho: 760 }), r = ctx.r, c = e.color || '#ffe27a', q = crea('papelito', `<div class="tx">${rico(e.texto)}</div>`)
    hoja(q, ctx, { color: c, mancha: 0.2 }); d.append(q); if (e.cinta !== false) q.append(cinta(r)); const g = e.giro ?? -3 + r() * 5
    return { n, d, texto: true, pinta(t) { const f = ctx.fin(t, e), k = e.ya ? 1 : ctx.entra(t); cae(q, k, g, f); return pon(k, 3) + pon(f) } }
  },
  /** Una foto o un clip con su marco. */
  foto(e, ctx) {
    const { n, d, w, h } = ctx.caja(e, 'foto', { pos: 'centro' }), marco = e.marco_foto || e.marco || ctx.estilo.vars['--marco-foto'] || 'limpia', q = crea('marco_ ' + marco), m = tratada(e, ctx), g = e.giro ?? { polaroid: -3, rasgada: 1.6, limpia: 0, cinta: -2 }[marco] ?? 0
    q.append(m.n); if (e.pie) q.append(crea('pie tx', rico(e.pie))); if (e.fuente) q.append(crea('credito_', limpio(e.fuente))); if (marco === 'cinta') q.append(cinta(ctx.r)); d.append(q)
    const [z0, z1] = Array.isArray(e.zoom) ? e.zoom : [1, e.zoom ?? 1.07], [x, y] = e.mira || [0.5, 0.5]
    return {
      n, d, espera: m.espera,
      listo() {
        const an = Math.min(w, e.ancho_foto ?? w) * (marco === 'polaroid' ? 0.84 : 1), al = Math.min((h - 60) * (e.pie ? 0.86 : 1), e.alto ?? (an * m.h) / m.w); let a = an; if ((al * m.w) / m.h < an && !e.alto) a = (al * m.w) / m.h
        Object.assign(m.n.style, { width: a + 'px', height: al + 'px' })
        if (marco === 'rasgada') { const s = ctx.semilla, W2 = a, H2 = al, b = [...rasgado(6, 6, W2 - 6, 6, s, 9, 11), ...rasgado(W2 - 6, 6, W2 - 6, H2 - 6, s + 1, 9, 11), ...rasgado(W2 - 6, H2 - 6, 6, H2 - 6, s + 2, 9, 11), ...rasgado(6, H2 - 6, 6, 6, s + 3, 9, 11)]; m.n.style.clipPath = `path('${camino(b)}')`; const f = svg(`<path fill="#fbf7ec" d="${camino([...rasgado(-4, -4, W2 + 4, -4, s + 5, 10, 12), ...rasgado(W2 + 4, -4, W2 + 4, H2 + 4, s + 6, 10, 12), ...rasgado(W2 + 4, H2 + 4, -4, H2 + 4, s + 7, 10, 12), ...rasgado(-4, H2 + 4, -4, -4, s + 8, 10, 12)])}"/>`, { width: W2, height: H2, class: 'borde_' }); q.prepend(f) }
      },
      pinta(t) {
        const f = ctx.fin(t, e), k = e.ya ? 1 : ctx.entra(t), z = mezcla(z0, z1, curva.recta(t / e.dura)), i = m.n.firstChild
        if (marco === 'limpia') { q.style.transform = `translateY(${pon((1 - k) * 70, 1)}px) scale(${pon(0.9 + 0.1 * k, 4)}) rotate(${g}deg)`; q.style.opacity = Math.min(lim(k * 3), f) } else cae(q, k, g, f)
        if (i) { i.style.transform = `scale(${pon(z, 4)})`; i.style.transformOrigin = `${x * 100}% ${y * 100}%` }
        return pon(k, 3) + pon(f) + pon(z, 4) + m.pinta(t, e.en)
      },
    }
  },
  /** Varias fotos que van cayendo sobre la mesa, o en rejilla. */
  fotos(e, ctx) {
    const { n, d, w, h } = ctx.caja(e, 'fotos', { pos: 'centro' }), xs = e.fotos.map((x) => (typeof x === 'string' ? { imagen: x } : x)), N = xs.length, modo = e.modo || 'mesa', r = ctx.r, marco = e.marco_foto || (modo === 'rejilla' ? 'limpia' : 'polaroid')
    d.style.cssText = `position:absolute;left:0;top:0;width:${w}px;height:${h}px`
    const cols = modo === 'rejilla' ? (N <= 2 ? 1 : ctx.movil ? 2 : Math.min(4, N)) : 1, filas = Math.ceil(N / cols), gap = 18
    const ps = xs.map((x, i) => {
      const m = tratada({ ...x, tinta: x.tinta ?? e.tinta }, ctx), q = crea('marco_ ' + marco); q.append(m.n); if (x.pie) q.append(crea('pie tx', rico(x.pie))); d.append(q)
      if (modo === 'rejilla') { const a = (w - gap * (cols - 1)) / cols, b = (Math.min(h, a * 1.25 * filas) - gap * (filas - 1)) / filas; m.n.style.cssText += `;width:${a}px;height:${b}px`; q.style.cssText = `position:absolute;left:${(i % cols) * (a + gap)}px;top:${(h - filas * (b + gap)) / 2 + Math.floor(i / cols) * (b + gap)}px`; return { q, m, g: 0 } }
      const a = ctx.movil ? w * 0.62 : h * 0.62, an = (i / Math.max(1, N - 1) - 0.5) * 2; m.n.style.cssText += `;width:${a}px;height:${a * (x.alto ?? 1.08)}px`
      q.style.cssText = `position:absolute;left:${w / 2 - a / 2 - 26 + (ctx.movil ? (i % 2 ? 1 : -1) * w * 0.13 : an * w * 0.3) + (r() - 0.5) * 40}px;top:${h / 2 - a * 0.62 + (ctx.movil ? an * h * 0.24 : (r() - 0.5) * h * 0.12)}px`
      return { q, m, g: x.giro ?? (r() - 0.5) * 15 }
    })
    return { n, d, fondo: true, espera: Promise.all(ps.map((p) => p.m.espera)), pinta(t) { const f = ctx.fin(t, e), z = 1 + 0.03 * lim(t / e.dura); d.style.transform = `scale(${pon(z, 4)})`; d.style.opacity = f; return pon(f) + pon(z, 4) + ps.map((p, i) => { const en = xs[i].en ?? i * (e.paso ?? Math.min(0.5, (e.dura * 0.55) / N)), k = e.ya ? 1 : ctx.entra(t - en); if (modo === 'rejilla') { p.q.style.transform = `scale(${pon(0.7 + 0.3 * k, 3)})`; p.q.style.opacity = lim(k * 3) } else cae(p.q, k, p.g); return pon(k, 3) + p.m.pinta(t, e.en) }).join() } }
  },
  /** Una persona u objeto recortado, con borde de tijera y trama, sobre color. */
  recorte(e, ctx) {
    const { W, H, zona } = ctx, n = crea('recorte'), d = crea('dentro'), m = tratada({ ...e, recorta: true }, ctx), al = e.alto ?? H * (ctx.movil ? 0.56 : 0.82), s = crea('sombra_')
    n.style.cssText = `left:0;top:0;width:${W}px;height:${H}px`; m.n.classList.add('entero'); d.append(s, m.n); if (e.texto) d.append(crea('tag tx', rico(e.texto))); n.append(d)
    const lado = e.lado || 'der', borde = e.borde ?? 12
    return {
      n, d, fondo: true, espera: m.espera,
      listo() { const a = Math.min(W * 0.96, (al * m.w) / m.h), b = (a * m.h) / m.w, x = { izq: -W * 0.02, der: W - a + W * 0.02, centro: (W - a) / 2 }[lado], y = e.y ?? H - b; d.style.cssText = `position:absolute;left:${x}px;top:${y}px;width:${a}px;height:${b}px`; m.n.style.cssText = 'width:100%;height:100%;overflow:visible;background:none'; const px = (borde * m.w) / a / (m.im ? 1 : 1); void px; if (borde) m.n.style.filter = (m.n.style.filter || '') + ` drop-shadow(${borde * 0.7}px 0 0 #fff) drop-shadow(${-borde * 0.7}px 0 0 #fff) drop-shadow(0 ${borde * 0.7}px 0 #fff) drop-shadow(0 ${-borde * 0.7}px 0 #fff) drop-shadow(0 14px 18px rgba(0,0,0,.35))` },
      pinta(t) { const f = ctx.fin(t, e), k = e.ya ? 1 : ctx.entra(t, 0, 0.8), q = ctx.mov.fps ? Math.floor(t * 4) % 2 : 0, z = 1 + 0.04 * lim(t / e.dura); d.style.transform = `translate(${pon((1 - k) * (lado === 'izq' ? -1 : 1) * W * 0.8, 1)}px,${zona ? 0 : 0}px) rotate(${pon((e.giro ?? 0) + q * 0.7 + (1 - k) * 8, 2)}deg) scale(${pon(z, 4)})`; d.style.transformOrigin = '50% 100%'; d.style.opacity = f; return pon(k, 3) + pon(f) + q + pon(z, 4) },
    }
  },
  /** Un golpe de sello. */
  sello(e, ctx) {
    const { n, d } = ctx.caja(e, 'sello', { pos: 'centro' }), q = crea('tinta_ tt', rico(e.texto)); d.append(q); const g = e.giro ?? -11; let desde = 2.6 // cae desde más grande, pero sin salirse de la pantalla
    if (e.color) q.style.color = q.style.borderColor = e.color
    return { n, d, texto: true, listo() { q.style.fontSize = (e.tam ?? Math.min(170, 1250 / Math.max(5, llano(e.texto).length))) + 'px'; desde = lim((ctx.W * 0.98) / Math.max(1, q.offsetWidth), 1.2, 2.6) }, pinta(t) { const f = ctx.fin(t, e), k = e.ya ? 1 : curva.entra(t / 0.16), r = t > 0.16 && t < 0.4 ? Math.sin((t - 0.16) * 60) * (0.4 - t) * 9 : 0; d.style.transform = `rotate(${pon(g + r, 2)}deg) scale(${pon(mezcla(desde, 1, k), 3)})`; d.style.opacity = Math.min(f, lim(k * 1.4)); return pon(k, 3) + pon(f) + pon(r) } }
  },
  /** Tablón de investigación: fotos y notas unidas con hilo rojo; la cámara va de una a otra. */
  tablon(e, ctx) {
    const { W, H } = ctx, n = crea('tablon'), d = crea('muro'), xs = e.nodos, r = ctx.r, U = 44, A = ctx.movil ? 1500 : 2300, B = ctx.movil ? 1900 : 1300
    n.style.cssText = `left:0;top:0;width:${W}px;height:${H}px`; d.style.cssText = `position:absolute;left:0;top:0;width:${A}px;height:${B}px;transform-origin:0 0;font-size:${U}px`; n.append(d)
    const sitios = xs.map((x, i) => x.sitio || (ctx.movil ? [[0.28, 0.16], [0.72, 0.3], [0.3, 0.47], [0.7, 0.62], [0.32, 0.78], [0.72, 0.9]] : [[0.16, 0.3], [0.38, 0.66], [0.55, 0.28], [0.74, 0.68], [0.88, 0.3], [0.2, 0.8]])[i % 6])
    const ps = xs.map((x, i) => { const q = crea('nodo_'), [px, py] = sitios[i]; let m = null; if (x.imagen || x.clip) { m = tratada({ tinta: 'bn', ...x }, ctx); const f = crea('marco_ polaroid'); m.n.style.cssText += ';width:380px;height:400px'; f.append(m.n); if (x.t) f.append(crea('pie tx', rico(x.t))); q.append(f) } else { const p = crea('papelito chico', `<div class="tx">${rico(x.t)}</div>`); hoja(p, ctx, { color: x.color || ['#fff3b0', '#f6f1e4', '#ffd9c7'][i % 3], mancha: 0.3 }); q.append(p) } q.append(crea('chincheta')); q.style.cssText = `position:absolute;left:${px * A}px;top:${py * B}px;transform:translate(-50%,-50%) rotate(${pon(x.giro ?? (r() - 0.5) * 9, 1)}deg)`; d.append(q); return { q, m, x: px * A, y: py * B } })
    const hilos = (e.hilos || xs.slice(1).map((_, i) => [i, i + 1])).map(([a, b]) => { const l = svg('<path fill="none" stroke="#c8201c" stroke-width="9" stroke-linecap="round" pathLength="1" stroke-dasharray="1"/>', { width: A, height: B, class: 'hilo_' }); d.append(l); return { p: l.firstChild, a, b } })
    const cada = e.paso ?? e.dura / (xs.length + 0.6), en = (i) => xs[i].en ?? i * cada
    return {
      n, d, fondo: true, espera: Promise.all(ps.map((p) => p.m?.espera)),
      listo() { for (const h of hilos) { const A1 = ps[h.a], B1 = ps[h.b], ya = A1.y - A1.q.offsetHeight / 2 + 22, yb = B1.y - B1.q.offsetHeight / 2 + 22; h.p.setAttribute('d', `M${A1.x} ${ya}Q${(A1.x + B1.x) / 2} ${(ya + yb) / 2 + 40} ${B1.x} ${yb}`) } },
      pinta(t) {
        const f = ctx.fin(t, e); let x = ps[0].x, y = ps[0].y; for (let i = 1; i < ps.length; i++) { const k = curva.suave5((t - en(i) + 0.1) / 0.75); x = mezcla(x, ps[i].x, k); y = mezcla(y, ps[i].y, k) }
        const todo = e.abre === false ? 0 : curva.suave5(rampa(t, e.dura - 1.1, e.dura - 0.35)), s0 = ctx.movil ? 1.35 : 1.15, s1 = Math.max(W / A, H / B) * 1.0, s = mezcla(s0, s1, todo); x = mezcla(x, A / 2, todo); y = mezcla(y, B / 2, todo)
        d.style.transform = `translate(${pon(W / 2 - x * s, 1)}px,${pon(H * mezcla(0.42, 0.5, todo) - y * s, 1)}px) scale(${pon(s, 4)})`; n.style.opacity = f
        const hs = hilos.map((h) => { const k = curva.suave(rampa(t, en(h.b) - 0.15, en(h.b) + 0.45)); h.p.style.strokeDashoffset = 1 - k; return pon(k) })
        return pon(x, 1) + pon(y, 1) + pon(s, 4) + pon(f) + hs + ps.map((p) => p.m?.pinta(t, e.en)).join()
      },
    }
  },
  /** Una carpeta que se abre con la ficha de alguien o de algo. */
  expediente(e, ctx) {
    const { W, H } = ctx, R = ctx.hueco(e), n = crea('expediente'), d = crea('dentro'), an = Math.min(R.w, 1000), al = Math.min(R.h, an * 1.18), m = e.imagen ? tratada({ tinta: 'bn', ...e }, ctx) : null
    n.style.cssText = `left:${R.x + (R.w - an) / 2}px;top:${R.y + (R.h - al) / 2}px;width:${an}px;height:${al}px;font-size:${(an / 900) * 40}px;perspective:2400px`
    d.innerHTML = `<div class="tapa tras"></div><div class="ficha"><div class="cab">${limpio(e.cabecera || (ctx.idioma === 'en' ? 'CONFIDENTIAL' : 'CONFIDENCIAL'))}</div><div class="tit tx">${rico(e.titulo)}</div><div class="cs">${(e.campos || []).map(([a, b]) => `<div class="c_"><span>${limpio(a)}</span><b class="tx">${rico(b)}</b></div>`).join('')}</div></div><div class="tapa ante"><div class="et">${limpio(e.etiqueta || e.titulo)}</div></div>`
    hoja(d.children[1], ctx, { color: '#f6f0e0', mancha: 0.5 }); for (const q of d.querySelectorAll('.tapa')) hoja(q, ctx, { color: '#d9b77c', mancha: 0.8, semilla: 9 })
    if (m) { const f = crea('clip_'); f.append(m.n, crea('grapa')); d.children[1].append(f) }
    if (e.sello) d.children[1].append(crea('sellado', limpio(e.sello)))
    n.append(d); const tapa = d.querySelector('.ante'), cs = [...d.querySelectorAll('.c_ b')].map((b) => parte(b, 'letra')), se = d.querySelector('.sellado')
    return {
      n, d, fondo: true, espera: m?.espera,
      pinta(t) {
        const f = ctx.fin(t, e), k = e.ya ? 1 : ctx.entra(t, 0, 0.9), a = curva.suave5(rampa(t, 0.35, 1.05)); d.style.transform = `translateY(${pon((1 - k) * H * 0.7, 1)}px) rotate(${pon((e.giro ?? -1.5) + (1 - k) * 10, 2)}deg)`; d.style.opacity = f
        tapa.style.transform = `rotateY(${pon(-172 * a, 1)}deg)`; tapa.style.opacity = a > 0.98 ? 0 : 1; let v = 0; const vel = 34; let q = (t - 1) * vel
        cs.forEach((ls) => ls.forEach((l) => { l.style.opacity = q > 0 ? 1 : 0; q--; if (q > 0) v++ })); if (se) { const z = rampa(t, e.dura * 0.6, e.dura * 0.6 + 0.12); se.style.opacity = z; se.style.transform = `rotate(-9deg) scale(${pon(2 - z, 3)})`; v += '/' + pon(z) }
        return pon(k, 3) + pon(a, 3) + pon(f) + v
      },
    }
  },
}
void trazo; void azar
