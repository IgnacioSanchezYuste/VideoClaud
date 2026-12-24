// La pantalla de una cámara de los noventa: grabando, fecha y contador.
import { crea } from '/editor/capa/nucleo.js'
export default {
  camara_casera(e, ctx) {
    const { W, zona: z, movil } = ctx, n = crea('casera'), y = movil ? 150 : 48, en = ctx.idioma === 'en'
    n.innerHTML = `<span style="left:${z.izq}px;top:${y}px"><i>●</i> REC</span><span style="right:${W - (movil ? 1020 : z.der)}px;top:${y}px"></span>${e.fecha || ctx.datos.fecha ? `<span style="left:${z.izq}px;top:${y + 46}px">${e.fecha || ctx.datos.fecha}</span>` : ''}`
    const [r, c] = n.children
    return { n, fondo: true, pinta(t) { const s = Math.floor(e.en + t), v = s % 2; r.firstChild.style.opacity = v ? 0.15 : 1; c.textContent = `${en ? 'SP' : 'SP'} 0:${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`; return String(s) } }
  },
}
