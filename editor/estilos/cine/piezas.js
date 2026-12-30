// Las bandas negras del cine. En vertical y en cuadrado son finas: el sitio hace falta. (`zona_libre`, en montar.py, cuenta con este alto.)
import { crea, curva, pon } from '/editor/capa/nucleo.js'
export default {
  bandas(e, ctx) {
    const { W, H } = ctx, h = e.alto ?? Math.round(H >= W ? H * 0.062 : (H - W / 2.35) / 2), n = crea('bandas', '<i style="top:0"></i><i style="bottom:0"></i>'); n.style.cssText = 'inset:0'
    return { n, fondo: true, pinta(t) { const k = e.ya ? 1 : curva.sale5(t / 1.1); for (const b of n.children) b.style.height = pon(h * k, 1) + 'px'; return pon(k, 3) } }
  },
}
