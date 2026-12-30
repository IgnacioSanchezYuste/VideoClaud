// Dónde se pone el vídeo dentro de la pantalla. Cada marco dice su hueco, el sitio que deja libre para los gráficos (`panel`)
// y, si no vale la altura de siempre, dónde van los subtítulos (`sub`).
import { mezcla } from './nucleo.js'

export const marcos = {
  lleno: ({ W, H }) => ({ x: 0, y: 0, w: W, h: H, r: 0, giro: 0 }),
  // el vídeo abajo y los gráficos arriba
  abajo: ({ W, H, zona: z }) => H > W
    ? { x: 0, y: H * 0.47, w: W, h: H * 0.53, r: 0, giro: 0, sub: H * 0.72, panel: { x: z.izq, y: z.arriba - 40, w: W - 2 * z.izq, h: H * 0.47 - z.arriba } }
    : { x: 0, y: H * 0.4, w: W, h: H * 0.6, r: 0, giro: 0, panel: { x: z.izq, y: z.arriba, w: z.der - z.izq, h: H * 0.4 - z.arriba - 20 } },
  arriba: ({ W, H, zona: z }) => ({ x: 0, y: 0, w: W, h: H * 0.5, r: 0, giro: 0, sub: H * 0.5 - (H > W ? 190 : 130), panel: { x: z.izq, y: H * 0.5 + 40, w: z.der - z.izq, h: z.abajo - H * 0.5 - 40 } }),
  // una tarjeta con aire alrededor
  tarjeta: ({ W, H, zona: z }) => H > W
    ? { x: 60, y: H * 0.43, w: W - 120, h: H * 0.46, r: 44, giro: 0, sombra: 1, panel: { x: z.izq, y: z.arriba - 40, w: W - 2 * z.izq, h: H * 0.43 - z.arriba } }
    : { x: W * 0.52, y: H * 0.1, w: W * 0.42, h: H * 0.8, r: 40, giro: 0, sombra: 1, panel: { x: z.izq, y: H * 0.1, w: W * 0.42, h: H * 0.8 } },
  lado: ({ W, H, zona: z }) => H > W
    ? { x: W * 0.46, y: H * 0.16, w: W * 0.54 + 40, h: H * 0.5, r: 36, giro: 0, sombra: 1, sub: H * 0.7, panel: { x: z.izq, y: H * 0.16, w: W * 0.46 - z.izq - 30, h: H * 0.5 } }
    : { x: W * 0.5, y: 0, w: W * 0.5, h: H, r: 0, giro: 0, panel: { x: z.izq, y: z.arriba, w: W * 0.5 - z.izq - 50, h: z.abajo - z.arriba } },
  // redondo o pequeño en una esquina, con todo lo demás para gráficos
  burbuja: ({ W, H, zona: z }) => { const d = Math.min(W, H) * 0.34; return { x: z.izq, y: z.abajo - d, w: d, h: d, r: d / 2, giro: 0, sombra: 1, borde: 1, sub: z.abajo - d - (H > W ? 170 : 110), panel: { x: z.izq, y: z.arriba, w: z.der - z.izq, h: z.abajo - z.arriba - d - (H > W ? 210 : 130) } } },
  esquina: ({ W, H, zona: z }) => { const w = Math.min(W, H) * 0.36, h = w * 1.28; return { x: z.der - w, y: z.abajo - h, w, h, r: 34, giro: 0, sombra: 1, borde: 1, sub: z.abajo - h - (H > W ? 170 : 110), panel: { x: z.izq, y: z.arriba, w: z.der - z.izq, h: z.abajo - z.arriba - h - (H > W ? 210 : 130) } } },
  // como una foto sobre la mesa
  foto: ({ W, H }) => H > W ? { x: 120, y: H * 0.155, sub: H * 0.72, w: W - 240, h: H * 0.5, r: 4, giro: -2.2, sombra: 1, clase: 'polaroid' } : { x: W * 0.24, y: H * 0.1, w: W * 0.52, h: H * 0.72, r: 4, giro: -2, sombra: 1, clase: 'polaroid' },
  cine: ({ W, H, zona: z }) => { const h = H > W ? W * 0.78 : W / 2.39; return { x: 0, y: (H - h) / 2 - (H > W ? H * 0.04 : 0), w: W, h, r: 0, giro: 0, sub: H > W ? (H + h) / 2 - H * 0.04 + 46 : undefined, ...(H > W ? { panel: { x: z.izq, y: z.arriba - 30, w: z.der - z.izq, h: (H - h) / 2 - H * 0.04 - z.arriba } } : {}) } },
  pantalla: ({ W, H }) => H > W ? { x: W * 0.19, y: H * 0.12, w: W * 0.62, h: H * 0.68, r: 66, giro: 0, sombra: 1, clase: 'telefono' } : { x: W * 0.36, y: H * 0.05, w: W * 0.28, h: H * 0.9, r: 54, giro: 0, sombra: 1, clase: 'telefono' },
  fuera: ({ W, H, zona: z }) => ({ x: W * 0.2, y: H * 1.1, w: W * 0.6, h: H * 0.4, r: 40, giro: 0, panel: { x: z.izq, y: z.arriba, w: z.der - z.izq, h: z.abajo - z.arriba } }),
}
export function marco(m, ctx) {
  const o = typeof m === 'string' ? { tipo: m } : m || { tipo: 'lleno' }
  const f = marcos[o.tipo || 'lleno']
  if (!f) throw Error(`No existe el marco «${o.tipo}». Hay: ${Object.keys(marcos).join(', ')}`)
  const b = f(ctx)
  return { sombra: 0, borde: 0, clase: '', ...b, ...Object.fromEntries(['x', 'y', 'w', 'h', 'r', 'giro', 'panel', 'sub'].filter((k) => o[k] !== undefined).map((k) => [k, o[k]])), fx: o.mira?.[0], fy: o.mira?.[1], z: o.acerca || 1, tipo: o.tipo || 'lleno', salta: o.salta, fondo: o.fondo, tono: o.tono }
}
export const entre = (a, b, k) => ({ ...b, ...Object.fromEntries(['x', 'y', 'w', 'h', 'r', 'giro', 'sombra', 'borde', 'z'].map((q) => [q, mezcla(a[q] ?? 0, b[q] ?? 0, k)])), clase: k > 0.3 ? b.clase : a.clase })
/** La posición del lienzo W × H dentro del hueco: lo cubre y deja a la vista el punto (fx, fy). */
export function encaje(m, W, H, cara) {
  const s = Math.max(m.w / W, m.h / H) * (m.z || 1), w = W * s, h = H * s
  const fx = m.fx ?? cara?.[0] ?? 0.5, fy = m.fy ?? (cara ? cara[1] + 0.05 : 0.4)
  const lim = (v, a, b) => Math.min(b, Math.max(a, v))
  let y = m.h * (m.salta ? 0.17 : 0.45) - fy * h  // con `salta`, la cabeza se sale por arriba de la tarjeta
  if (cara && m.fy === undefined && !m.salta) {  // y sin él, la cabeza entera: ni el pelo ni la barbilla fuera del hueco
    const alta = (cara[1] - cara[2] * 0.95) * h, baja = (cara[1] + cara[2] * 0.6) * h
    if (baja - alta < m.h * 0.94) y = Math.min(Math.max(y, m.h * 0.04 - alta), m.h * 0.98 - baja)
  }
  return { s, x: lim(m.w / 2 - fx * w, m.w - w, 0), y: lim(y, m.h - h, 0), w, h }
}
