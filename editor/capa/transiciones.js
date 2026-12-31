// De un plano a otro. A es lo que se va y B lo que entra; p va de 0 a 1. Sirven igual para vídeo que para escenas dibujadas.
import { azar, camino, crea, curva, lim, mezcla, rasgado, ruido, trazo } from './nucleo.js'

const filtro = (id) => document.getElementById(id)
const borroso = (n, id, x, y) => { x = Math.max(0, x); y = Math.max(0, y); if (x + y < 0.6) { n.style.filter = ''; return } filtro(id).firstElementChild.setAttribute('stdDeviation', `${x.toFixed(1)} ${y.toFixed(1)}`); n.style.filter = `url(#${id})` }
const recorta = (n, d) => { n.style.clipPath = d ? `path('${d}')` : '' }
const rect = (x, y, w, h) => `M${x.toFixed(1)} ${y.toFixed(1)}h${w.toFixed(1)}v${h.toFixed(1)}h${(-w).toFixed(1)}Z`
const DIR = { izq: [-1, 0], der: [1, 0], arriba: [0, -1], abajo: [0, 1] }

export const transiciones = {
  corte: () => {},
  fundido(A, B, p, { o }) { if (o.turnos) A.style.opacity = 1 - curva.suave(p / 0.5); B.style.opacity = curva.suave(o.turnos ? (p - 0.45) / 0.55 : p) },
  negro(A, B, p, { velo }) { A.style.opacity = p < 0.5 ? 1 : 0; B.style.opacity = p < 0.5 ? 0 : 1; velo.style.background = '#000'; velo.style.opacity = 1 - Math.abs(p * 2 - 1) },
  blanco(A, B, p, { velo }) { B.style.opacity = p < 0.35 ? 0 : 1; velo.style.background = '#fff'; velo.style.opacity = p < 0.35 ? (p / 0.35) ** 2 : (1 - (p - 0.35) / 0.65) ** 2 },
  desenfoque(A, B, p) { const k = curva.suave(p); borroso(A, 'bA', k * 46, k * 46); borroso(B, 'bB', (1 - k) * 46, (1 - k) * 46); B.style.opacity = curva.suave(p * 1.4 - 0.2) },
  // Latigazo de cámara
  latigo(A, B, p, { W, H, o }) {
    const [dx, dy] = DIR[o.hacia || 'izq'], k = curva.vaiven(p), v = Math.sin(Math.PI * lim(p)) ** 1.4 * 95
    const S = 1.02
    A.style.transform = `translate(${dx * k * W * S}px,${dy * k * H * S}px)`; B.style.transform = `translate(${-dx * (1 - k) * W * S}px,${-dy * (1 - k) * H * S}px)`
    borroso(A, 'bA', dx ? v : 0, dy ? v : 0); borroso(B, 'bB', dx ? v : 0, dy ? v : 0)
  },
  // Un paso hacia delante (o hacia atrás) y ya es el otro. Poco: con más, marea y no se sabe qué ha pasado
  zoom(A, B, p, { o }) {
    const f = o.hacia === 'fuera' ? -1 : 1, k = curva.suave(p), v = Math.sin(Math.PI * lim(p)) * 12
    A.style.transform = `scale(${f > 0 ? 1 + k * 0.2 : 1.12 - k * 0.12})`; B.style.transform = `scale(${mezcla(f > 0 ? 1.1 : 1.18, 1, curva.sale(p))})`
    B.style.opacity = curva.suave((p - 0.25) / 0.45); borroso(A, 'bA', v, v); borroso(B, 'bB', v * 0.6, v * 0.6)
  },
  // Entra con un golpe seco
  golpe(A, B, p, { velo }) { A.style.opacity = 0; B.style.transform = `scale(${1 + 0.1 * Math.exp(-p * 7)})`; velo.style.background = '#fff'; velo.style.opacity = 0.5 * Math.exp(-p * 11) },
  empuja(A, B, p, { W, H, o }) {
    const [dx, dy] = DIR[o.hacia || 'arriba'], k = curva.suave5(p)
    A.style.transform = `translate(${dx * k * W}px,${dy * k * H}px)`; B.style.transform = `translate(${-dx * (1 - k) * W}px,${-dy * (1 - k) * H}px)`
  },
  // El nuevo cae encima, como una lámina
  lamina(A, B, p, { W, H, o }) {
    const [dx, dy] = DIR[o.hacia || 'arriba'], k = curva.sale5(p)
    B.style.transform = `translate(${-dx * (1 - k) * W * 1.05}px,${-dy * (1 - k) * H * 1.05}px) rotate(${(1 - k) * 3}deg)`; B.style.boxShadow = '0 0 90px rgba(0,0,0,.55)'
    A.style.transform = `scale(${1 - 0.07 * k})`; A.style.filter = `brightness(${1 - 0.45 * k})`
  },
  // Papel que se rasga
  papel(A, B, p, { W, H, o, velo, semilla }) {
    const k = curva.suave(p), y = mezcla(H * 1.12, -H * 0.12, k), inc = W * 0.16, q = Math.floor(p * 9) // el borde cambia a saltos: parece stop-motion
    const ab = rasgado(0, y + inc, W, y - inc, semilla + q * 7, 24, 15), bl = rasgado(0, y + inc - 24, W, y - inc - 24, semilla + q * 7 + 3, 26, 17)
    recorta(B, camino([...ab, [W, H + 60], [0, H + 60]]))
    velo.style.opacity = 1; velo.style.background = 'none'
    velo.innerHTML = `<svg width="${W}" height="${H}" style="position:absolute;inset:0;filter:drop-shadow(0 -10px 16px rgba(0,0,0,.45))"><path fill="#f7f2e8" d="${camino([...bl, ...[...ab].reverse()])}"/></svg>`
  },
  // Pinceladas gordas que van tapando
  brocha(A, B, p, { W, H, semilla }) {
    const n = 5, g = H / n, r = azar(semilla), d = []
    for (let i = 0; i < n; i++) {
      const k = curva.sale(lim((p * (n * 0.55 + 1.2) - i * 0.55) / 1.2)); if (k <= 0) continue
      const izq = i % 2 === 0, x0 = izq ? -W * 0.1 : W * 1.1, x1 = mezcla(x0, izq ? W * 1.12 : -W * 0.12, k), y = g * (i + 0.5), pts = Array.from({ length: 40 }, (_, j) => [mezcla(x0, x1, j / 39), y + Math.sin(j * 0.16 + i) * g * 0.07])
      d.push(trazo(pts, g * 0.78, semilla + i * 3, 0.25)); r()
    }
    recorta(B, p >= 1 ? '' : d.join('') || 'M0 0h0Z')
  },
  tinta(A, B, p, { W, H, semilla, o }) {
    const r = azar(semilla), [ox, oy] = o.desde || [0.5, 0.42], d = [], R = Math.hypot(W, H) * 0.95
    for (let i = 0; i < 9; i++) {
      const a = r() * 6.28, l = i ? (0.12 + r() * 0.34) * W : 0, cx = ox * W + Math.cos(a) * l * 1.5, cy = oy * H + Math.sin(a) * l * 1.7, k = curva.entra(lim(p * 1.12 - i * 0.012)) * 0.75 + 0.25 * lim(p * 1.6 - i * 0.05), q = ruido(semilla + i * 11)
      const rr = k * R * (i ? 0.5 + r() * 0.35 : 1)
      if (rr > 2) d.push(camino(Array.from({ length: 72 }, (_, j) => { const b = (j / 72) * 6.283, f = 1 + 0.10 * q(j * 0.42) + 0.05 * q(j * 1.3 + 50); return [cx + Math.cos(b) * rr * f, cy + Math.sin(b) * rr * f] })))
    }
    recorta(B, p >= 1 ? '' : d.join('') || 'M0 0h0Z')
  },
  circulo(A, B, p, { W, H, o }) { const [x, y] = o.desde || [0.5, 0.42], k = curva.vaiven(p), R = Math.hypot(W, H); B.style.clipPath = `circle(${(k * R).toFixed(1)}px at ${x * W}px ${y * H}px)`; A.style.transform = `scale(${1 + 0.12 * k})` },
  // Bloques: seco, para estilos brutos
  bloques(A, B, p, { W, H, semilla, o }) {
    const n = o.partes || 6, r = azar(semilla), d = []
    for (let i = 0; i < n; i++) { const k = curva.expo(lim((p - r() * 0.42) / 0.5)); if (k > 0) d.push(i % 2 ? rect(W * (1 - k), (i * H) / n - 1, W * k + 1, H / n + 2) : rect(0, (i * H) / n - 1, W * k, H / n + 2)) }
    recorta(B, p >= 1 ? '' : d.join('') || 'M0 0h0Z')
  },
  persiana(A, B, p, { W, H, o }) {
    const n = o.partes || 7, d = []
    for (let i = 0; i < n; i++) { const k = curva.suave5(lim(p * 1.5 - (i / n) * 0.5)); if (k > 0) d.push(rect((i * W) / n - 1, 0, (W / n + 2) * k, H)) }
    recorta(B, p >= 1 ? '' : d.join('') || 'M0 0h0Z')
  },
  diagonal(A, B, p, { W, H }) { const k = curva.vaiven(p), x = mezcla(W * 1.45, -W * 0.5, k); recorta(B, `M${x} 0L${W * 2} 0L${W * 2} ${H}L${x - W * 0.42} ${H}Z`); A.style.transform = `translateX(${-k * W * 0.18}px)` },
  // Fallo digital: los canales de color se separan y la imagen salta
  glitch(A, B, p, { W, H, semilla }) {
    const q = Math.floor(p * 7), r = azar(semilla + q * 13), f = Math.sin(Math.PI * lim(p)), ve = p > 0.45 // cambia una sola vez: ir y venir entre los dos marea
    B.style.opacity = ve ? 1 : 0; const X = ve ? B : A, d = (r() - 0.5) * 64 * f
    const m = filtro('rgb').querySelectorAll('feOffset'); m[0].setAttribute('dx', d); m[1].setAttribute('dx', -d)
    X.style.filter = 'url(#rgb)'; X.style.transform = `translate(${(r() - 0.5) * 26 * f}px,${(r() - 0.5) * 12 * f}px) scale(${1 + 0.03 * f})`
    if (r() < 0.4) { const y = r() * H * 0.8, h = 40 + r() * H * 0.12; X.style.clipPath = `path(evenodd,'M0 0H${W}V${H}H0Z${rect(0, y, W, h)}')` }
  },
  // Entra una fuga de luz, como al cambiar de carrete
  luz(A, B, p, { velo, W, H, semilla }) {
    const r = azar(semilla), x = mezcla(-0.5, 1.5, p), k = Math.sin(Math.PI * lim(p)); B.style.opacity = curva.suave((p - 0.3) / 0.4)
    velo.style.opacity = 1; velo.style.mixBlendMode = 'screen'
    velo.style.background = `radial-gradient(ellipse ${W * 0.8}px ${H * 0.62}px at ${x * 100}% ${30 + r() * 40}%, rgba(255,236,190,${k}), rgba(255,132,38,${0.85 * k}) 32%, rgba(210,38,18,${0.5 * k}) 58%, transparent 78%)`
  },
  // Un parpadeo: se cierran los párpados y al abrirlos ya es otra cosa. Nunca a fogonazos, que además hacen daño a quien es sensible a la luz
  parpadeo(A, B, p, { velo }) {
    const c = curva.suave(Math.min(1, (1 - Math.abs(p * 2 - 1)) * 1.25)) * 53; B.style.opacity = p < 0.5 ? 0 : 1
    velo.style.opacity = 1; velo.style.background = `linear-gradient(#000 ${c - 5}%,transparent ${c}%,transparent ${100 - c}%,#000 ${105 - c}%)`
  },
  // Diapositiva de proyector
  carrusel(A, B, p, { H, velo }) { const k = curva.vaiven(lim(p / 0.72)), t = Math.sin(Math.max(0, p - 0.72) * 60) * (1 - p) * 26; A.style.transform = `translateY(${-k * H * 1.04}px)`; B.style.transform = `translateY(${(1 - k) * H * 1.04 + t}px)`; velo.style.background = '#000'; velo.style.opacity = 0.25 * Math.sin(Math.PI * lim(p * 1.3)) },
}

/** Deja un plano como si no hubiera pasado nada. */
export function reposo(n) { const s = n.style; s.transform = s.filter = s.clipPath = s.opacity = s.boxShadow = '' }
