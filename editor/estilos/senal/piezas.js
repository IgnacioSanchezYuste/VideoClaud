// Lo que solo tiene este estilo: el marco de instrumentos que acompaña todo el vídeo.
import { azar, crea, pon } from '/editor/capa/nucleo.js'
export default {
  hud(e, ctx) {
    const { W, H, zona: z, movil } = ctx, n = crea('hud'), m = movil ? 40 : 44, a = movil ? 150 : 44, b = movil ? H - 360 : H - 44
    n.innerHTML = [[m, a, '4px 0 0 4px'], [W - m - 44, a, '4px 4px 0 0'], [m, b - 44, '0 0 4px 4px'], [W - m - 44, b - 44, '0 4px 4px 0']].map(([x, y, w]) => `<i style="left:${x}px;top:${y}px;border-width:${w}"></i>`).join('') + `<span style="left:${m + 64}px;top:${a + 4}px"></span><span style="right:${m + 64}px;top:${a + 4}px"></span>`
    const [s1, s2] = n.querySelectorAll('span'), id = String(Math.floor(azar(ctx.datos.fotogramas)() * 9000) + 1000)
    return { n, fondo: true, pinta(t) { const q = Math.floor((e.en + t) * 6) / 6, s = Math.floor(q), f = Math.floor((q - s) * ctx.fps); s1.textContent = `${ctx.marca.usuario || 'SIG'} · ${id}`; s2.textContent = `${Math.floor(q * 1.6) % 2 ? '●' : '○'} ${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}:${String(f).padStart(2, '0')}`; void z; return pon(q) } }
  },
}
