// Conversaciones, comentarios, publicaciones, reseñas y encuestas.
import { cifra, crea, curva, lim, limpio, llano, mezcla, pon, rampa, rico } from '../nucleo.js'
const cara = (x, ctx) => { const a = crea('av'); if (x.avatar) { const m = ctx.medio({ imagen: x.avatar }); a.append(m.n); a.espera = m.espera } else { a.textContent = llano(x.nombre || x.usuario || '?').replace(/^@/, '').slice(0, 1).toUpperCase(); const h = [...llano(x.nombre || x.usuario || '')].reduce((s, c) => s + c.charCodeAt(0) * 37, 0) % 360; a.style.background = `oklch(.68 .15 ${h})` } return a }
const corto = (v, id) => (typeof v !== 'number' ? v : v >= 1e6 ? cifra(v / 1e6, v % 1e6 ? 1 : 0, id) + ' M' : v >= 1e4 ? cifra(v / 1e3, v % 1e3 && v < 1e5 ? 1 : 0, id) + (id === 'es' ? ' mil' : 'K') : cifra(v, 0, id))

export default {
  /** Un chat: los mensajes del otro salen después de los puntitos. */
  chat(e, ctx) {
    const { n, d, w, h } = ctx.caja(e, 'chat', { pos: 'centro', ancho: 900 }), ms = e.mensajes.map((x) => (typeof x === 'string' ? { t: x } : x)); let en = 0.15, esp = []
    if (e.nombre) { const c = crea('cab_'), a = cara({ nombre: e.nombre, avatar: e.avatar }, ctx); esp.push(a.espera); c.append(a, crea('', `<b class="tx">${limpio(e.nombre)}</b><small>${limpio(e.estado || (ctx.idioma === 'en' ? 'online' : 'en línea'))}</small>`)); d.append(c) }
    const cu = crea('ms'); d.append(cu)
    const fs = ms.map((x, i) => { const yo = x.de === 'yo' || x.yo, f = crea('m ' + (yo ? 'yo' : 'otro')), b = crea('g'), p = crea('puntos', '<i></i><i></i><i></i>'); if (x.imagen || x.clip) { const m = ctx.medio(x); esp.push(m.espera); m.n.style.cssText = 'width:11em;height:9em;border-radius:.6em;margin-bottom:.3em'; b.append(m.n) } b.append(crea('tx', rico(x.t || ''), 'span')); f.append(b); if (!yo) f.append(p); cu.append(f); const a = x.en ?? en, esc = yo || (!i && e.ya) ? 0 : Math.min(0.75, 0.3 + llano(x.t).length * 0.012); en = a + esc + (e.paso ?? Math.max(0.5, Math.min(1.3, llano(x.t).length * 0.035))); return { f, b, p, en: a, sale: a + esc } })
    return {
      n, d, texto: true, espera: Promise.all(esp),
      pinta(t) {
        const f = ctx.aparece(d, e, t, { desde: 0.94, sube: 60 }); let r = '', alto = 0
        for (const m of fs) { const ve = t >= m.en, ya = t >= m.sale, k = ya ? ctx.entra(t - m.sale + 1 / 30) : 0; m.f.style.display = ve ? '' : 'none'; m.b.style.display = ya ? '' : 'none'; m.p.style.display = ve && !ya ? '' : 'none'; if (ve) { m.b.style.transform = `scale(${pon(0.6 + 0.4 * k, 3)})`; [...m.p.children].forEach((x, i) => { x.style.opacity = 0.35 + 0.65 * lim(Math.sin(t * 7 - i * 0.9)) }) } r += ve ? (ya ? pon(k, 3) : 'p' + pon(t)) : '-' }
        alto = cu.offsetHeight; const sobra = Math.max(0, alto - (h - (e.nombre ? 190 : 60))); cu.style.transform = sobra ? `translateY(${-pon(sobra, 0)}px)` : ''
        return f + r + pon(sobra, 0)
      },
    }
  },
  /** El comentario al que se responde, como pegatina. */
  comentario(e, ctx) {
    const { n, d } = ctx.caja(e, 'comen', { pos: 'arriba', alinea: 'izq', ancho: 760 }), a = cara(e, ctx), q = e.usuario ? '@' + limpio(e.usuario).replace(/^@/, '') : ''
    d.append(a, crea('tj globo', `<small>${ctx.idioma === 'en' ? 'Reply to' : 'Respuesta a'} ${q || (ctx.idioma === 'en' ? 'a comment' : 'un comentario')}</small><div class="tx">${rico(e.texto)}</div>`))
    return { n, d, texto: true, espera: a.espera, listo() { const b = d.querySelector('.globo .tx'); if (llano(e.texto).length > 60) b.style.fontSize = '1.1em' }, pinta(t) { return ctx.aparece(d, e, t, { desde: 0.6 }) } }
  },
  /** Una publicación de una red, sin copiar a ninguna. */
  async publicacion(e, ctx) {
    const { n, d } = ctx.caja(e, 'publi', { pos: 'centro', alinea: 'izq', ancho: 940 }), a = cara(e, ctx), m = e.imagen || e.clip ? ctx.medio(e) : null; d.classList.add('tj')
    const c = crea('fila cab_'); c.append(a, crea('', `<b class="tx">${limpio(e.nombre)}</b><small>@${limpio(e.usuario || '').replace(/^@/, '')}${e.fecha ? ' · ' + limpio(e.fecha) : ''}</small>`)); if (e.verificado) c.children[1].firstChild.append(await ctx.icono('badge-check')); d.append(c, crea('cu tx', rico(e.texto)))
    if (m) { m.n.style.height = '11em'; d.append(m.n) }
    const p = crea('fila acc'); for (const [k, i] of [['respuestas', 'message-circle'], ['compartidos', 'repeat-2'], ['likes', 'heart'], ['vistas', 'chart-no-axes-column']]) if (e[k] !== undefined) { const s = crea('fila'); s.dataset.k = k; s.append(await ctx.icono(i), crea('tx', '', 'span')); p.append(s) } if (p.children.length) d.append(p)
    return { n, d, texto: true, espera: Promise.all([a.espera, m?.espera]), pinta(t) { const f = ctx.aparece(d, e, t, { desde: 0.9, sube: 70 }), k = curva.sale5(rampa(t, 0.4, 1.6)); for (const s of p.children) s.lastChild.textContent = typeof e[s.dataset.k] === 'number' ? corto(Math.round(e[s.dataset.k] * k), ctx.idioma) : e[s.dataset.k]; return f + (p.children.length ? pon(k, 3) : '') + (m?.pinta(t, e.en) || '') } }
  },
  /** Una reseña con sus estrellas. */
  async resena(e, ctx) {
    const { n, d } = ctx.caja(e, 'resena', { pos: 'centro', ancho: 900 }), s = crea('fila est'), v = e.estrellas ?? 5; d.classList.add('tj'); for (let i = 0; i < 5; i++) { const x = await ctx.icono('star'); if (i < v) x.classList.add('si'); s.append(x) }
    d.append(s, crea('tx cu', rico(e.texto)), crea('pie_ tx', `<b>${limpio(e.nombre || '')}</b>${e.fuente ? ' · ' + limpio(e.fuente) : ''}`))
    return { n, d, texto: true, pinta(t) { return ctx.aparece(d, e, t, { desde: 0.88, sube: 50 }) + [...s.children].map((x, i) => { const k = ctx.entra(t - 0.25 - i * 0.09); x.style.transform = `scale(${pon(0.2 + 0.8 * k, 3)}) rotate(${pon((1 - k) * -70, 1)}deg)`; x.style.opacity = lim(k * 2); return pon(k) }).join() } }
  },
  /** Una pregunta con sus porcentajes. */
  encuesta(e, ctx) {
    const { n, d } = ctx.caja(e, 'encuesta', { pos: 'centro', alinea: 'izq', ancho: 940 }), os = e.opciones.map((x) => (typeof x === 'string' ? { t: x } : x)), max = Math.max(...os.map((x) => x.v ?? 0)); d.classList.add('tj')
    d.innerHTML = `<div class="titulo_">${rico(e.pregunta || e.texto)}</div>` + os.map((x) => `<div class="o_${x.v === max && max ? ' si' : ''}"><div class="p_"><span class="tx">${rico(x.t)}</span><i><span>${rico(x.t)}</span></i></div>${max ? '<b class="tx"></b>' : ''}</div>`).join(''); const fs = [...d.querySelectorAll('.o_')], en = e.revela ?? Math.min(1.1, e.dura * 0.35)
    return { n, d, texto: true, pinta(t) { const k = max ? curva.sale5((t - en) / 0.9) : 0; return ctx.aparece(d, e, t, { desde: 0.9, sube: 60 }) + fs.map((f, i) => { const a = ctx.entra(t - 0.12 - i * 0.08); f.style.opacity = lim(a * 2); const v = os[i].v ?? 0, tx = k > 0 ? Math.round(v * k) + '%' : ''; f.firstChild.lastChild.style.clipPath = `inset(0 ${pon(100 - k * v, 2)}% 0 0)`; if (max) f.lastChild.textContent = tx; return pon(a) }).join() + pon(k, 3) } }
  },
  /** Los seguidores (o lo que sea) subiendo. */
  perfil(e, ctx) {
    const { n, d } = ctx.caja(e, 'perfil', { pos: 'centro', ancho: 760 }), a = cara(e, ctx), v = e.valor ?? e.seguidores ?? 1000; d.classList.add('tj'); d.append(a, crea('nom_ tx', limpio(e.nombre || e.usuario || ctx.marca.nombre || '')), crea('cifra'), crea('que', rico(e.texto || (ctx.idioma === 'en' ? 'followers' : 'seguidores')))); const c = d.querySelector('.cifra')
    return { n, d, texto: true, espera: a.espera, pinta(t) { const k = curva.sale5(rampa(t, 0.25, Math.min(2.2, e.dura * 0.7))); c.textContent = cifra(Math.round(mezcla(e.desde ?? 0, v, k)), 0, ctx.idioma); return ctx.aparece(d, e, t, { desde: 0.85, sube: 40 }) + c.textContent } }
  },
}
