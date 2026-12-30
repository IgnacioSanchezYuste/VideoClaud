// Móviles, navegadores, terminales y capturas.
import { crea, curva, lim, limpio, llano, mezcla, muelle, pon, rampa, rico, svg } from '../nucleo.js'

/** Escribe un texto letra a letra. Devuelve cuántas van. */
const teclea = (n, texto, t, { en = 0, vel = 18, cursor = true } = {}) => { const v = Math.floor(lim((t - en) * vel, 0, texto.length)); n.textContent = texto.slice(0, v); n.classList.toggle('teclea', cursor && t >= en && (v < texto.length || Math.floor(t * 2.2) % 2 === 0)); return v }
/** Recorre una captura larga y se acerca a donde se le diga. pasos: [{en, y, x, zoom}] con x e y de 0 a 1. */
function viaje(m, e, ctx) {
  const ps = (e.pasos || (e.desplaza ? [{ en: 0, y: 0 }, { en: e.dura * 0.25, y: e.desplaza === true ? 1 : e.desplaza, dura: e.dura * 0.6 }] : [])).map((p) => ({ x: 0.5, y: 0, zoom: 1, dura: 0.7, ...p }))
  if (ps.length && (ps[0].en ?? 0) > 0) ps.unshift({ en: 0, x: 0.5, y: 0, zoom: 1 }) // hasta el primer paso se ve entera
  const va = (t, an, al) => {
    if (!m.im || !ps.length) return ''
    const h0 = (an * m.h) / m.w; let a = ps[0]
    for (const p of ps.slice(1)) { const k = curva.suave5((t - p.en) / p.dura); if (k <= 0) break; a = { x: mezcla(a.x, p.x, k), y: mezcla(a.y, p.y, k), zoom: mezcla(a.zoom, p.zoom, k) } }
    const z = a.zoom, x = -a.x * (an * z - an), y = z > 1.01 ? lim(al / 2 - a.y * h0 * z, Math.min(0, al - h0 * z), 0) : -a.y * Math.max(0, h0 - al)
    Object.assign(m.im.style, { inset: 'auto', left: 0, top: 0, height: h0 + 'px', width: an + 'px', objectFit: 'fill', transformOrigin: '0 0', transform: `translate(${pon(x, 1)}px,${pon(y, 1)}px) scale(${pon(z, 4)})` })
    va.donde = (a, b) => [x + a * an * z, y + b * h0 * z] // de la captura a la pantalla
    return pon(x, 1) + pon(y, 1) + pon(z, 4)
  }
  return va
}
/** Dedos que tocan: x e y van sobre la captura, aunque la cámara se haya movido. */
const toques = (e, n, via) => (e.toques || []).map((q) => { const o = crea('toque'); o.style.left = q.x * 100 + '%'; o.style.top = q.y * 100 + '%'; n.append(o); return (t) => { if (via?.donde) { const [a, b] = via.donde(q.x, q.y); o.style.left = a + 'px'; o.style.top = b + 'px' } const k = rampa(t, q.en, q.en + 0.45); o.style.opacity = k > 0 && k < 1 ? 1 - k : 0; o.style.transform = `translate(-50%,-50%) scale(${pon(0.3 + 1.2 * curva.sale(k), 3)})`; return pon(k) } })
const barra = '<svg viewBox="0 0 120 26" fill="currentColor"><rect x="0" y="14" width="6" height="10" rx="2"/><rect x="9" y="10" width="6" height="14" rx="2"/><rect x="18" y="6" width="6" height="18" rx="2"/><rect x="27" y="2" width="6" height="22" rx="2"/><path d="M55 6c6 0 11 2 15 6l-3 3a17 17 0 0 0-24 0l-3-3c4-4 9-6 15-6zm0 9c3 0 6 1 8 3l-8 8-8-8c2-2 5-3 8-3z"/><rect x="82" y="4" width="32" height="18" rx="5" fill="none" stroke="currentColor" stroke-width="2.500"/><rect x="85" y="7" width="22" height="12" rx="3"/><rect x="115" y="9" width="3" height="8" rx="1.500"/></svg>'

export default {
  /** Un móvil con una captura, una grabación de pantalla o una app inventada. */
  telefono(e, ctx) {
    const { n, d, w, h } = ctx.caja(e, 'telefono', { pos: 'centro' }), al = Math.min(h, e.alto ?? h * (ctx.movil ? 0.92 : 1), w * 2.1), an = al * 0.475, m = ctx.medio(e), via = viaje(m, e, ctx)
    d.style.cssText = `width:${an}px;height:${al}px;font-size:${an / 10}px`
    const p = crea('pant'), chapa = e.barra === false ? null : crea('estado', `<b>${limpio(e.hora || '9:41')}</b><span class="isla"></span>${barra}`); p.append(m.n); if (chapa) p.append(chapa); if (e.barra_clara) chapa?.classList.add('clara')
    d.append(crea('bis'), p, crea('brillo')); const ts = toques(e, p, via), [gx, gy] = e.gira || [-8, 14]
    return {
      n, d, fondo: true, espera: m.espera,
      pinta(t) {
        const f = ctx.fin(t, e), k = e.ya ? 1 : ctx.entra(t, 0, 0.8), v = curva.suave5(rampa(t, 0.05, Math.min(1.6, e.dura * 0.5))), g = e.fijo ? 0 : 1, y = mezcla(gy * 1.7, gy * 0.35, v) * g + Math.sin(t * 0.9) * 1.4 * g, x = mezcla(gx * -1.6, gx * -0.4, v) * g
        d.style.transform = `perspective(2600px) translateY(${pon((1 - k) * ctx.H * 0.5, 1)}px) rotateX(${pon(x, 2)}deg) rotateY(${pon(y, 2)}deg) scale(${pon(0.94 + 0.06 * v, 4)})`; d.style.opacity = f; d.lastChild.style.backgroundPosition = `${pon(120 - v * 90 + Math.sin(t) * 4, 1)}% 0`
        return pon(k, 3) + pon(y, 2) + pon(x, 2) + pon(f) + via(t, p.clientWidth, p.clientHeight) + m.pinta(t, e.en) + ts.map((q) => q(t)).join()
      },
    }
  },
  /** Un navegador: teclea la dirección y enseña la página. */
  navegador(e, ctx) {
    const { n, d, w, h } = ctx.caja(e, 'navegador', { pos: 'centro' }), an = Math.min(w, 1500), al = Math.min(h * 0.9, e.alto ?? an * (ctx.movil ? 1.05 : 0.62)), m = ctx.medio(e), via = viaje(m, e, ctx), u = limpio(e.url || '')
    d.style.cssText = `width:${an}px;height:${al}px;font-size:${Math.min(40, an / 24)}px`; d.innerHTML = `<div class="cabe"><i></i><i></i><i></i><div class="dir"><span class="tx"></span></div></div><div class="pag"></div>`
    const p = d.querySelector('.pag'), s = d.querySelector('.dir span'); p.append(m.n); const ts = toques(e, p, via), carga = e.escribe === false ? 0 : 0.25 + u.length / 24
    return {
      n, d, fondo: true, espera: m.espera,
      pinta(t) { const a = ctx.aparece(d, e, t, { desde: 0.88, sube: 80 }), v = e.escribe === false ? ((s.textContent = u), 1) : teclea(s, u, t, { en: 0.2, vel: 24 }), c = carga ? rampa(t, carga, carga + 0.25) : 1; m.n.style.opacity = c; return a + v + pon(c) + s.className + via(t, p.clientWidth, p.clientHeight) + m.pinta(t, e.en) + ts.map((q) => q(t)).join() },
    }
  },
  /** Un buscador: se teclea la pregunta y salen sugerencias. */
  async buscador(e, ctx) {
    const { n, d } = ctx.caja(e, 'buscador', { pos: 'arriba', ancho: 1100 }), c = crea('campo tj'), s = crea('tx', '', 'span'), l = crea('sug tj'); c.append(await ctx.icono('search'), s); d.append(c); const vel = e.vel ?? Math.max(16, llano(e.texto).length / (e.dura * 0.4)), acaba = 0.25 + llano(e.texto).length / vel
    for (const x of e.sugerencias || []) { const f = crea('s_'); f.append(await ctx.icono('search'), crea('tx', rico(x), 'span')); l.append(f) } if (l.children.length) d.append(l)
    /** Una búsqueda va en una línea: antes que partirla se encoge la letra, hasta dos tercios. */
    const enUna = (f, xs) => { const k = Math.min(1, ...xs.map((x) => { x.style.whiteSpace = 'nowrap'; const r = f.getBoundingClientRect(), q = x.getBoundingClientRect(); return (r.right - parseFloat(getComputedStyle(f).paddingRight) * (r.width / f.offsetWidth) - q.left) / q.width })); for (const x of xs) { x.style.whiteSpace = k < 0.66 ? 'normal' : 'nowrap'; if (k < 1) x.style.fontSize = pon(Math.max(0.66, k * 0.99), 3) + 'em' } }
    return { n, d, texto: true, listo() { s.textContent = llano(e.texto); enUna(c, [s]); if (l.children.length) enUna(l, [...l.children].map((f) => f.lastChild)) }, pinta(t) { const a = ctx.aparece(d, e, t, { desde: 0.9 }), v = teclea(s, llano(e.texto), t, { en: e.ya ? 0 : 0.25, vel }); let r = ''; const k = curva.sale5((t - acaba * 0.7) / 0.35); l.style.opacity = k; l.style.clipPath = `inset(0 0 ${pon((1 - k) * 100, 1)}% 0 round 1em)`; [...l.children].forEach((x, i) => { const q = ctx.entra(t - acaba * 0.7 - 0.05 - i * 0.06); x.style.opacity = lim(q * 2); r += pon(q) }); return a + v + s.className + pon(k) + r } }
  },
  /** Una terminal: órdenes que se teclean y respuestas que aparecen. */
  terminal(e, ctx) {
    const { n, d } = ctx.caja(e, 'terminal', { pos: 'centro', alinea: 'izq', ancho: 1300 }), ls = e.lineas.map((x) => (typeof x === 'string' ? (x.startsWith('$ ') ? { orden: x.slice(2) } : { t: x }) : x)); let en = 0.3
    d.innerHTML = `<div class="cabe"><i></i><i></i><i></i><b>${limpio(e.titulo || 'terminal')}</b></div><div class="cu"></div>`; const cu = d.lastChild, vel = e.vel ?? 30
    const fs = ls.map((x) => { const f = crea('l_' + (x.orden ? ' or' : ''), x.orden ? '<u>›</u><span class="tx"></span>' : `<span class="tx">${rico(x.t)}</span>`); cu.append(f); const a = x.en ?? en; en = a + (x.orden ? x.orden.length / vel + 0.35 : 0.14); return [f, a, x] })
    const listo = () => { for (const [f, , x] of fs) if (x.orden) f.lastChild.textContent = x.orden; cu.style.minHeight = cu.offsetHeight + 'px' } // la ventana mide desde el principio lo que va a ocupar
    return { n, d, texto: true, listo, pinta(t) { return ctx.aparece(d, e, t, { desde: 0.92, sube: 50 }) + fs.map(([f, a, x]) => { const ve = t >= a; f.style.visibility = ve ? '' : 'hidden'; return ve ? (x.orden ? teclea(f.lastChild, x.orden, t, { en: a, vel }) + f.lastChild.className : 1) : 0 }).join() } }
  },
  /** Código con las líneas importantes encendidas. */
  codigo(e, ctx) {
    const { n, d, w } = ctx.caja(e, 'terminal codigo', { pos: 'centro', alinea: 'izq', ancho: 1400 }), si = new Set(e.resalta || []), TOK = /(\/\/.*|#.*|\/\*[\s\S]*?\*\/)|("(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*'|`[^`]*`)|\b(const|let|var|function|return|if|else|for|while|import|from|export|default|async|await|class|new|def|in|not|and|or|try|except|catch|with|as|True|False|None|true|false|null|public|private|static|void|int|string|select|where|insert|update)\b|\b(\d+(?:\.\d+)?)\b|([A-Za-z_]\w*)(?=\()/g
    const pinta1 = (s) => { let r = '', u = 0; for (const m of s.matchAll(TOK)) { r += limpio(s.slice(u, m.index)); r += `<i class="${['c', 's', 'k', 'n', 'f'][m.slice(1).findIndex((x) => x !== undefined)]}">${limpio(m[0])}</i>`; u = m.index + m[0].length } return r + limpio(s.slice(u)) }
    d.innerHTML = `<div class="cabe"><i></i><i></i><i></i><b>${limpio(e.titulo || '')}</b></div><div class="cu">${e.codigo.split('\n').map((l, i) => `<div class="l_${si.has(i + 1) ? ' si' : ''}"><s>${i + 1}</s><span class="tx">${pinta1(l) || ' '}</span></div>`).join('')}</div>`
    const ls = [...d.querySelectorAll('.l_')], cu = d.lastChild
    return { n, d, texto: true, listo() { const m = Math.max(...ls.map((l) => l.scrollWidth)); if (m > w - 90) cu.style.fontSize = pon(((w - 90) / m) * 0.86, 3) + 'em' }, pinta(t) { const q = si.size ? curva.suave(rampa(t, 0.5 + ls.length * 0.05, 0.9 + ls.length * 0.05)) : 0; return ctx.aparece(d, e, t, { desde: 0.92, sube: 50 }) + ls.map((l, i) => { const k = curva.sale((t - 0.2 - i * 0.05) / 0.3); l.style.opacity = pon(k * (si.size && !si.has(i + 1) ? 1 - 0.68 * q : 1)); l.style.setProperty('--q', pon(si.has(i + 1) ? q : 0)); return pon(k) }).join() + pon(q) } }
  },
  /** Avisos del móvil que van cayendo. */
  async notificaciones(e, ctx) {
    const { n, d } = ctx.caja(e, 'notis', { pos: 'arriba', ancho: 940 }), fs = []
    for (const x of e.avisos) { const f = crea('noti'), ic = crea('ic'); if (x.imagen) ic.append(ctx.medio(x).n); else ic.append(await ctx.icono(x.icono || 'bell')); f.append(ic, crea('tt_', `<div class="fila"><b class="tx">${rico(x.titulo)}</b><small>${limpio(x.hora || (ctx.idioma === 'en' ? 'now' : 'ahora'))}</small></div><div class="tx">${rico(x.texto || '')}</div>`)); d.append(f); fs.push(f) }
    return { n, d, texto: true, pinta(t) { const f = ctx.fin(t, e), al = fs[0].offsetHeight + 18; let r = ''; const en = (i) => e.avisos[i].en ?? 0.05 + i * (e.paso ?? Math.min(0.6, (e.dura * 0.6) / fs.length)); fs.forEach((x, i) => { const k = e.ya && !i ? 1 : muelle(t - en(i), 2.6, 0.7); let baja = 0; for (let j = i + 1; j < fs.length; j++) baja += muelle(t - en(j), 2.6, 0.8); x.style.transform = `translateY(${pon(baja * al - (1 - k) * 200, 1)}px) scale(${pon(0.85 + 0.15 * k, 3)})`; x.style.opacity = lim(k * 3); r += pon(k, 3) + pon(baja, 3) }); d.style.opacity = f; return r + pon(f) } }
  },
  /** Una captura con lo importante enmarcado y lo demás apagado. resalta: {x, y, w, h} de 0 a 1, o varias. */
  captura(e, ctx) {
    const { n, d, w, h } = ctx.caja(e, 'captura', { pos: 'centro' }), m = ctx.medio(e), rs = [].concat(e.resalta || []), q = crea('zoom'); q.append(m.n); d.append(q); let an, al; const os = []
    return {
      n, d, fondo: true, espera: m.espera,
      listo() { an = Math.min(w, ((h * 0.92) * m.w) / m.h); al = (an * m.h) / m.w; d.style.cssText = `width:${an}px;height:${al}px`; m.n.style.cssText = 'position:absolute;inset:0'; for (const r of rs) { const o = svg(`<path fill-rule="evenodd" fill="rgba(8,9,12,.62)" d="M0 0H${an}V${al}H0Z"/><rect fill="none" stroke="var(--acento)" stroke-width="7" rx="14" pathLength="1" stroke-dasharray="1"/>`, { width: an, height: al }); o.style.cssText = 'position:absolute;inset:0'; q.append(o); os.push(o) } },
      pinta(t) {
        const a = ctx.aparece(d, e, t, { desde: 0.9, sube: 60 }); let z = 1, fx = 0.5, fy = 0.5, r = ''
        rs.forEach((b, i) => { const en = b.en ?? 0.6 + i * (e.paso ?? 1.4), sig = rs[i + 1] ? (rs[i + 1].en ?? 0.6 + (i + 1) * (e.paso ?? 1.4)) : 1e9, k = curva.suave5(rampa(t, en, en + 0.5)), s = 1 - curva.suave(rampa(t, sig, sig + 0.35)), zz = e.acerca === false ? 1 : Math.min(2.2, 0.78 / Math.max(b.w, (b.h * al) / (h * 0.9))); if (k > 0) { z = mezcla(z, Math.max(1, zz), k); fx = mezcla(fx, b.x + b.w / 2, k); fy = mezcla(fy, b.y + b.h / 2, k) }
          const o = os[i], x = b.x * an, y = b.y * al, W = b.w * an, H = b.h * al; o.style.opacity = k * s; o.firstChild.setAttribute('d', `M0 0H${an}V${al}H0ZM${x} ${y}v${H}h${W}v${-H}Z`); const c = o.lastChild; c.setAttribute('x', x); c.setAttribute('y', y); c.setAttribute('width', W); c.setAttribute('height', H); c.style.strokeDashoffset = 1 - k; r += pon(k * s) })
        q.style.transform = `scale(${pon(z, 4)})`; q.style.transformOrigin = `${pon(fx * 100, 1)}% ${pon(fy * 100, 1)}%`
        return a + pon(z, 4) + pon(fx, 3) + pon(fy, 3) + r + m.pinta(t, e.en)
      },
    }
  },
}
