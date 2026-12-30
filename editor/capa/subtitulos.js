// Subtítulos. Los grupos de palabras vienen partidos desde Python; aquí cada estilo los enseña a su manera.
import { crea, curva, lim, limpio, muelle } from './nucleo.js'

/** Reparte un grupo en líneas de tamaños distintos: lo importante, grande. */
function bloque(g) {
  const lineas = []
  let l = { ps: [], clave: false }
  for (const p of g.palabras) {
    if (p.clave !== l.clave && l.ps.length) { lineas.push(l); l = { ps: [], clave: p.clave } }
    l.clave = p.clave; l.ps.push(p)
  }
  lineas.push(l)
  return lineas
}
const MODOS = {
  // palabra a palabra, la que suena destacada
  palabras: { html: (g) => g.palabras.map((p, i) => `<span class="w${p.clave ? ' clave' : ''}" data-i="${i}">${limpio(p.t)}</span>`).join(' '), entra: 'grupo' },
  // cada palabra aparece al decirla
  salta: { html: (g) => g.palabras.map((p, i) => `<span class="w${p.clave ? ' clave' : ''}" data-i="${i}">${limpio(p.t)}</span>`).join(' '), entra: 'palabra' },
  // líneas de tamaños distintos, lo importante enorme
  bloque: { html: (g) => bloque(g).map((l) => `<div class="li${l.clave ? ' clave' : ''}">${l.ps.map((p) => `<span class="w${p.clave ? ' clave' : ''}" data-i="${g.palabras.indexOf(p)}">${limpio(p.t)}</span>`).join(' ')}</div>`).join(''), entra: 'palabra' },
  // una caja que va saltando de palabra en palabra
  caja: { html: (g) => g.palabras.map((p, i) => `<span class="w${p.clave ? ' clave' : ''}" data-i="${i}">${limpio(p.t)}</span>`).join(' '), entra: 'grupo' },
  // una línea limpia, de cine
  linea: { html: (g) => `<span class="fr">${g.palabras.map((p, i) => `<span class="w${p.clave ? ' clave' : ''}" data-i="${i}">${limpio(p.t)}</span>`).join(' ')}</span>`, entra: 'suave' },
  // máquina de escribir
  maquina: { html: (g) => `<span class="fr">${g.palabras.map((p, i) => `<span class="w${p.clave ? ' clave' : ''}" data-i="${i}">${[...p.t].map((c) => `<b>${limpio(c)}</b>`).join('')}</span>`).join(' ')}</span>`, entra: 'letra' },
  // la frase entera, quieta, encima de una franja: se lee sobre lo que sea
  franja: { html: (g) => `${g.nombre ? `<span class="et">${limpio(g.nombre)}</span><br>` : ''}<span class="fr">${(g.corte ? [g.palabras.slice(0, g.corte), g.palabras.slice(g.corte)] : [g.palabras]).map((ps, l) => `<div class="li">${ps.map((p, i) => `<span class="w${p.clave ? ' clave' : ''}" data-i="${i + l * (g.corte || 0)}">${limpio(p.t)}</span>`).join(' ')}</div>`).join('')}</span>`, entra: 'corte' },
}

/** `voces`: cómo se ve lo que dice alguien en particular (un personaje con su globo…): { quien(d, g, ctx) → { pinta(t) } } */
export function subtitulos({ grupos, y, modo = 'palabras', ancho, tam = 1, nombres = true }, ctx, voces = {}) {
  const m = MODOS[modo]
  if (!m) throw Error(`No existe el modo de subtítulos «${modo}». Hay: ${Object.keys(MODOS).join(', ')}`)
  const n = crea('el sub sub-' + modo), d = crea('dentro'), z = ctx.zona, an = ancho ?? z.der - z.izq
  n.append(d); n.style.cssText = `left:${z.izq + (z.der - z.izq - an) / 2}px;width:${an}px;top:${y}px`
  const quienes = [...new Set(grupos.map((g) => g.quien).filter(Boolean))].sort() // con varias voces, cada una tiene su color
  const voz = (q) => (/^\d+$/.test(q) ? +q : quienes.indexOf(q) + 1)
  if (modo === 'franja' && nombres && quienes.length > 1) for (const g of grupos) g.nombre = g.quien && !/^\d+$/.test(g.quien) ? g.quien : '' // quién habla, aunque no se le vea
  let puesto = -1, ws = [], suya = null, mide = 0
  return {
    n, texto: true,
    pinta(t, alto = y, costura = 0) {
      const i = grupos.findIndex((g) => t >= g.en - 1e-4 && t < g.fin - 1e-4)
      n.style.display = i < 0 ? 'none' : ''
      if (i < 0) return ''
      const g = grupos[i]
      if (puesto !== i) {
        puesto = i; d.innerHTML = m.html(g); d.className = 'dentro' + (g.quien ? ` quien-${limpio(g.quien)} voz-${voz(g.quien)}` : '') + (g.quien && quienes.length > 1 ? ' varias' : '') + (g.y ? ' movido' : ''); ws = [...d.querySelectorAll('.w')]; suya = g.quien && voces[g.quien] ? voces[g.quien](d, g, ctx) : null
        // Lo que no quepa a lo ancho se encoge: mejor pequeño que cortado
        d.style.zoom = tam === 1 ? '' : tam; const w = Math.max(...[...d.querySelectorAll('.li'), d].map((x) => x.scrollWidth)); if (w > an / tam + 2) d.style.zoom = an / w
        mide = d.offsetHeight * (+d.style.zoom || 1); n.classList.remove('con-luz')
        for (const w of ws) { let q = w, suyo = false; for (; q !== n && !suyo; q = q.parentElement) { const f = getComputedStyle(q); suyo = f.backgroundImage !== 'none' || !/^rgba\(.*, 0(\.[0-2]\d*)?\)$/.test(f.backgroundColor) } w.classList.toggle('con-fondo', suyo) }
      }
      // En la pantalla partida, justo encima de la raya: la letra suelta no se lee con una línea por detrás
      const arriba = Math.max(z.arriba, Math.min(g.y ?? (costura && modo !== 'franja' ? costura - mide - 12 : alto), z.abajo - mide - 14)) // un título grande puede empujarlo hacia abajo, pero no hasta los botones de las redes
      n.style.top = arriba + 'px'
      if (g.luz) { // detrás hay algo claro: más contorno, lo justo
        const k = ctx.H / g.luz.length, filas = [...g.luz.slice(Math.max(0, Math.floor(arriba / k)), Math.ceil((arriba + mide) / k))], v = lim((Math.max(...filas, 0) / 9 - 0.55) / 0.3)
        n.classList.toggle('con-luz', v > 0); n.style.setProperty('--luz', v.toFixed(2))
      }
      let activa = 0, f = ''
      g.palabras.forEach((p, k) => { if (t >= p.en - 0.02) activa = k })
      const e = ctx.tq(t)
      if (m.entra === 'palabra') ws.forEach((w) => { const p = g.palabras[+w.dataset.i], ve = p.ve ?? p.en, k = ctx.entra(e - ve + 0.03), v = t >= ve - 0.03; w.style.opacity = v ? lim(k * 3) : 0; w.style.transform = v ? `translateY(${((1 - k) * 0.28).toFixed(3)}em) scale(${(0.7 + 0.3 * k).toFixed(3)})` : ''; f += v ? k.toFixed(2) : '-' })
      else if (m.entra === 'letra') ws.forEach((w) => { const p = g.palabras[+w.dataset.i], v = Math.ceil(lim((t - p.en + 0.03) / Math.max(0.08, (p.fin - p.en) * 0.7)) * w.children.length); [...w.children].forEach((c, j) => { c.style.opacity = j < v ? 1 : 0 }); f += v })
      else if (m.entra === 'suave') { const k = curva.sale(lim((t - g.en) / 0.18)); d.style.opacity = k; f = k.toFixed(2) }
      else if (m.entra === 'corte') d.style.opacity = 1
      else { const k = ctx.entra(e - g.en + 0.04); d.style.transform = `scale(${(0.88 + 0.12 * k).toFixed(3)})`; d.style.opacity = lim(k * 3); f = k.toFixed(2) }
      ws.forEach((w) => { const k = +w.dataset.i; w.classList.toggle('activa', k === activa); w.classList.toggle('dicha', k < activa) })
      if (modo === 'caja') { const p = g.palabras[activa], k = muelle(t - p.en + 0.03, 4, 0.5); ws.forEach((w) => { w.style.transform = +w.dataset.i === activa ? `scale(${(0.94 + 0.08 * k).toFixed(3)})` : '' }); f += k.toFixed(2) }
      return `${i}.${activa}.${f}.${arriba}${suya?.pinta?.(t) ?? ''}`
    },
  }
}
