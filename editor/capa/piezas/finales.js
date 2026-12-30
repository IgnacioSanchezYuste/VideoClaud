// Cierres y lo que acompaña todo el vídeo.
import { ajusta, crea, curva, lim, limpio, mezcla, muelle, parte, pon, rampa, rico } from '../nucleo.js'
import fondos from './fondos.js'
import { revela } from './titulos.js'

export default {
  /** La despedida: una frase, qué hacer ahora y dónde estás. */
  cierre(e, ctx) {
    const fo = fondos.fondo({ ...e, tipo: 'fondo', color: e.color }, ctx), n = crea('escena cierre'), d = crea('dentro'), M = ctx.marca, en = ctx.idioma === 'en'; const lo = e.logo ?? (e.con_logo === false ? null : M.logo); let m; n.append(fo.n, d)
    const R = ctx.hueco({ ...e, enPlano: true }); d.style.cssText = `position:absolute;left:0;right:0;top:${R.y}px;height:${R.h}px;justify-content:center`
    if (lo) { m = ctx.medio({ imagen: lo }, { entero: true, clase: 'logo_' }); d.append(m.n) }
    const cu = crea('cuerpo', `<div class="linea tt">${rico(e.texto || (en ? 'See you in the next one' : 'Nos vemos en el siguiente'))}</div>`); d.append(cu); const b = e.cta === false ? null : crea('cta', rico(e.cta || (en ? 'Follow' : 'Sígueme'))); if (b) d.append(b); const u = e.usuario ?? M.usuario ?? M.web; if (u) d.append(crea('url tx', limpio(u))); let ws = []
    return {
      n, d, texto: true, fondo: true, cubre: true, espera: m?.espera, luz: fo.luz,
      listo() { const an = Math.min(ctx.W - 150, 1300); cu.style.width = an + 'px'; ajusta(cu, an, Math.min(ctx.H * 0.36, R.h * 0.6), e.tam ?? 164, 50); ws = parte(cu) },
      pinta(t) { const r = revela(ws, t, ctx, { retraso: 0.1, ya: e.ya }), k = e.ya ? 1 : ctx.entra(t - 0.45), l = m ? ctx.entra(t) : 0, p = t > 1.1 ? 1 + 0.035 * Math.max(0, Math.sin((t - 1.1) * 5)) : 1; if (m) { m.n.style.transform = `scale(${pon(l, 3)})`; m.n.style.opacity = lim(l * 2) } if (b) { b.style.transform = `scale(${pon((0.5 + 0.5 * k) * p, 3)})`; b.style.opacity = lim(k * 3) } const q = d.querySelector('.url'); if (q) q.style.opacity = rampa(t, 0.6, 0.9); return fo.pinta(t) + r + pon(k, 3) + pon(l, 3) + pon(p, 3) + (q ? pon(q.style.opacity) : '') },
    }
  },
  /** El botón de seguir, que se pulsa solo. */
  async suscribete(e, ctx) {
    const pone = e.texto || (ctx.idioma === 'en' ? 'Follow' : 'Seguir')
    // al pulsarlo solo cambia lo que cambia de verdad en las redes: «Pídelo en la web» se queda como está
    const luego = e.hecho || [[/^\W*(seguir|s[ií]gue)/i, 'Siguiendo'], [/^\W*suscr/i, 'Suscrito'], [/^\W*follow/i, 'Following'], [/^\W*subscr/i, 'Subscribed']].find(([q]) => q.test(pone))?.[1]
    const { n, d } = ctx.caja(e, 'suscr', { pos: 'abajo' }), b = crea('boton', `<span class="a_">${rico(pone)}</span><span class="b_">${rico(luego || '')}</span>`), c = crea('cursor_'); c.append(await ctx.icono('mouse-pointer-2')); b.append(c); d.append(b); const cl = e.clic ?? 0.85
    return { n, d, texto: true, pinta(t) { const f = ctx.aparece(d, e, t, { desde: 0.5 }), k = curva.suave5(rampa(t, 0.3, cl - 0.05)), p = t >= cl && t < cl + 0.16 ? 0.93 : 1, h = !!luego && t >= cl + 0.06; b.classList.toggle('hecho', h); b.style.transform = `scale(${p})`; c.style.transform = `translate(${pon(mezcla(260, 0, k), 1)}px,${pon(mezcla(260, 0, k), 1)}px) scale(${p})`; c.style.opacity = t > cl + 0.5 ? 1 - rampa(t, cl + 0.5, cl + 0.8) : lim(k * 6); return f + pon(k, 3) + p + h + pon(c.style.opacity) } }
  },
  /** Barra de avance, entera o por partes. */
  barra(e, ctx) {
    const n = crea('barra_'), N = e.partes ?? 1, d = crea('dentro', '<i><b></b></i>'.repeat(N)); n.append(d); n.style.cssText = `left:${ctx.movil ? ctx.zona.izq : 0}px;width:${ctx.movil ? ctx.W - 2 * ctx.zona.izq : ctx.W}px;top:${e.y ?? (ctx.movil ? ctx.zona.arriba - 60 : ctx.H - 12)}px`; const bs = [...d.querySelectorAll('b')], cs = e.cortes
    return { n, d, fondo: true, pinta(t) { const total = ctx.datos.fotogramas / ctx.fps, a = e.en + t; return bs.map((b, i) => { const x0 = cs ? (cs[i - 1] ?? 0) : (i / N) * total, x1 = cs ? (cs[i] ?? total) : ((i + 1) / N) * total, k = pon(rampa(a, x0, x1), 4); b.style.transform = `scaleX(${k})`; return k }).join() } }
  },
  /** El nombre del canal, discreto. */
  marca_agua(e, ctx) {
    const { n, d } = ctx.caja({ pos: 'abajo', ...e }, 'agua', { alinea: 'izq', html: `<span class="tx">${limpio(e.texto || ctx.marca.usuario || ctx.marca.nombre || '')}</span>` }); if (ctx.marca.logo && e.logo !== false) { const m = ctx.medio({ imagen: ctx.marca.logo }, { entero: true, clase: 'logo_' }); d.prepend(m.n); return { n, d, espera: m.espera, pinta: () => '' } }
    return { n, d, pinta: () => '' }
  },
  /** Créditos y fuentes, en pequeño. */
  creditos(e, ctx) {
    const { n, d } = ctx.caja(e, 'credi', { pos: 'centro', alinea: 'centro', html: `<div class="titulo_">${rico(e.titulo || (ctx.idioma === 'en' ? 'Sources' : 'Fuentes'))}</div>${(e.lineas || []).map((x) => `<p class="tx">${rico(x)}</p>`).join('')}` })
    return { n, d, texto: true, pinta: (t) => ctx.aparece(d, e, t, { desde: 1, sube: 30 }) }
  },
  /** El logo de la marca. */
  logo(e, ctx) {
    const { n, d, w, h } = ctx.caja(e, 'logo', { pos: 'centro' }), m = ctx.medio({ imagen: e.logo || e.imagen || ctx.marca.logo }, { entero: true }), T = e.tam ?? Math.min(w * 0.72, h * 0.5); m.n.style.cssText = `width:${T}px;height:${T * 0.7}px;overflow:visible`; const b = crea('barrido'); d.append(m.n); if (e.texto) d.append(crea('tx pie_', rico(e.texto))); void b
    return { n, d, espera: m.espera, pinta(t) { const f = ctx.fin(t, e), k = e.ya ? 1 : ctx.entra(t, 0, 0.8), z = 1 + 0.03 * lim(t / e.dura), q = curva.suave(rampa(t, 0.25, 0.9)); m.n.style.transform = `scale(${pon((0.7 + 0.3 * k) * z, 4)})`; m.n.style.opacity = Math.min(f, lim(k * 2)); m.n.style.clipPath = `inset(0 ${pon((1 - q) * 100, 1)}% 0 0)`; const p = d.querySelector('.pie_'); if (p) p.style.opacity = Math.min(f, rampa(t, 0.7, 1)); return pon(k, 3) + pon(z, 4) + pon(q, 3) + pon(f) + (p?.style.opacity ?? '') } }
  },
}
void muelle
