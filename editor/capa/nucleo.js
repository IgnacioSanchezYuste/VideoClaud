// Herramientas de dibujo. Todo es función del tiempo: nada de relojes ni de azar sin semilla, para que
// el segundo t se vea siempre igual, en la vista previa y en el vídeo final.
export const lim = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x))
export const mezcla = (a, b, k) => a + (b - a) * k
export const rampa = (t, a, b) => lim((t - a) / (b - a || 1e-6))
/** [a, b] va de uno a otro; un número se queda quieto. */
export const tramo = (v, k, def) => (Array.isArray(v) ? mezcla(v[0], v[1], k) : (v ?? def))
export const pon = (x, n = 2) => +(+x).toFixed(n)

export const curva = {
  recta: (x) => lim(x),
  sale: (x) => 1 - (1 - lim(x)) ** 3,
  sale5: (x) => 1 - (1 - lim(x)) ** 5,
  entra: (x) => lim(x) ** 3,
  suave: (x) => ((x = lim(x)), x * x * (3 - 2 * x)),
  suave5: (x) => ((x = lim(x)), x * x * x * (x * (x * 6 - 15) + 10)),
  expo: (x) => ((x = lim(x)), x >= 1 ? 1 : 1 - 2 ** (-10 * x)),
  vaiven: (x) => ((x = lim(x)), x < 0.5 ? 8 * x ** 4 : 1 - (-2 * x + 2) ** 4 / 2),
  rebote: (x) => ((x = lim(x)), 1 + 2.7 * (x - 1) ** 3 + 1.7 * (x - 1) ** 2),
}
/** Un muelle que va de 0 a 1. f: rapidez en Hz; z: amortiguación (1 no rebota, 0,4 rebota bastante). */
export function muelle(t, f = 2.4, z = 0.6) {
  if (t <= 0) return 0
  const w = 2 * Math.PI * f
  if (z >= 1) return 1 - Math.exp(-w * t) * (1 + w * t)
  const d = w * Math.sqrt(1 - z * z)
  return 1 - Math.exp(-z * w * t) * (Math.cos(d * t) + ((z * w) / d) * Math.sin(d * t))
}
/** Azar con semilla. */
export function azar(semilla = 1) {
  let a = typeof semilla === 'number' ? semilla >>> 0 : [...String(semilla)].reduce((h, c) => Math.imul(h ^ c.charCodeAt(0), 16777619) >>> 0, 2166136261)
  return () => { a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296 }
}
/** Ruido suave de una dimensión, entre −1 y 1. */
export function ruido(semilla = 1) {
  const r = azar(semilla), v = Array.from({ length: 256 }, () => r() * 2 - 1)
  return (x) => { const i = Math.floor(x), k = x - i, s = k * k * (3 - 2 * k); return mezcla(v[i & 255], v[(i + 1) & 255], s) }
}

export const limpio = (s) => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;')
/** *resalta*, _cursiva_, ~tachado~ y saltos de línea. */
export const rico = (s) => limpio(s).replace(/\*(.+?)\*/g, '<em>$1</em>').replace(/(^|[\s¿¡(])_(.+?)_(?=$|[\s,.;:!?)])/g, '$1<i>$2</i>').replace(/~(.+?)~/g, '<s>$1</s>').replace(/\n/g, '<br>')
export const llano = (s) => String(s ?? '').replace(/[*_~]/g, '')
export function crea(clase = '', html = '', tag = 'div') {
  const n = document.createElement(tag)
  if (clase) n.className = clase
  if (html) n.innerHTML = html
  return n
}
export function svg(html, o = {}) {
  const n = document.createElementNS('http://www.w3.org/2000/svg', 'svg')
  for (const k in o) n.setAttribute(k, o[k])
  n.innerHTML = html
  return n
}
export function lienzo(w, h) { const c = document.createElement('canvas'); c.width = Math.round(w); c.height = Math.round(h); return c }
export async function foto(u) { const i = new Image(); i.src = u; await i.decode(); return i }

/** Parte el texto de un nodo en palabras (.pa) o letras (.le) sin perder lo resaltado. Devuelve los trozos. */
export function parte(n, por = 'palabra') {
  const salen = []
  const anda = (x) => {
    for (const h of [...x.childNodes]) {
      if (h.nodeType !== 3) { if (h.nodeName !== 'BR') anda(h); continue }
      const f = document.createDocumentFragment()
      for (const w of h.data.split(/(\s+)/)) {
        if (!w) continue
        if (/^\s+$/.test(w)) { f.append(' '); continue }
        const p = crea('pa', '', 'span')
        if (por === 'letra') for (const c of w) { const l = crea('le', '', 'span'); l.textContent = c; p.append(l); salen.push(l) }
        else { p.textContent = w; salen.push(p) }
        f.append(p)
      }
      h.replaceWith(f)
    }
  }
  anda(n)
  // La coma de detrás de algo resaltado (o el paréntesis de delante) no se queda sola en otro renglón
  const pega = (l) => { const j = crea('junto', '', 'span'); l.find((y) => y.parentElement).before(j); j.append(...l) }
  for (const x of n.querySelectorAll('em, i, s')) {
    const es = (y) => (y?.classList?.contains('pa') ? [y] : []), antes = es(x.previousSibling), luego = es(x.nextSibling), suyas = [...x.children].filter((y) => es(y).length)
    if (!suyas.length || antes.length + luego.length === 0) continue
    if (suyas.length === 1) { pega([...antes, x, ...luego]); continue }
    if (!x.isConnected || getComputedStyle(x).backgroundImage !== 'none') continue // un subrayado de varias palabras no se parte
    const sola = (u) => { const q = x.cloneNode(false); q.append(u); return q }
    if (antes.length) pega([...antes, sola(suyas[0])])
    if (luego.length) { const u = sola(suyas.at(-1)); x.after(u); pega([u, ...luego]) }
  }
  return salen
}
/** La letra más grande con la que el nodo cabe en ancho × alto. */
export function ajusta(n, ancho, alto, max = 400, min = 24) {
  let a = min, b = max
  const cabe = (s) => { n.style.fontSize = s + 'px'; return n.scrollWidth <= ancho + 1 && n.offsetHeight <= alto + 1 }
  if (cabe(b)) return b
  while (b - a > 1) { const m = (a + b) / 2; cabe(m) ? (a = m) : (b = m) }
  n.style.fontSize = Math.floor(a) + 'px'
  return Math.floor(a)
}
/** Número con los puntos y comas del idioma. */
export function cifra(v, dec = 0, idioma = 'es') {
  return v.toLocaleString(idioma === 'es' ? 'es-ES' : idioma, { minimumFractionDigits: dec, maximumFractionDigits: dec, useGrouping: Math.abs(v) >= 10000 || idioma !== 'es' })
}
/** Un trazo de rotulador: una línea a mano por unos puntos, con grosor que cambia. Devuelve un path relleno. */
export function trazo(pts, grosor = 14, semilla = 1, temblor = 0.35) {
  const r = ruido(semilla), n = pts.length, iz = [], de = []
  for (let i = 0; i < n; i++) {
    const a = pts[Math.max(0, i - 1)], b = pts[Math.min(n - 1, i + 1)], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1
    const nx = -(b[1] - a[1]) / l, ny = (b[0] - a[0]) / l, k = i / Math.max(1, n - 1)
    const g = grosor * (0.5 + temblor * 0.5 * r(i * 0.21)) * (0.55 + 0.45 * Math.sin(Math.PI * lim(k * 1.15 + 0.06)) ** 0.5)
    const [x, y] = [pts[i][0] + nx * r(i * 0.13 + 40) * grosor * 0.18, pts[i][1] + ny * r(i * 0.13 + 40) * grosor * 0.18]
    iz.push([x + nx * g, y + ny * g]); de.push([x - nx * g, y - ny * g])
  }
  return 'M' + [...iz, ...de.reverse()].map((p) => p.map((v) => v.toFixed(1)).join(' ')).join('L') + 'Z'
}
/** Un borde de papel rasgado entre dos puntos. */
export function rasgado(x0, y0, x1, y1, semilla = 1, fuerza = 16, paso = 14) {
  const r = ruido(semilla), q = azar(semilla), l = Math.hypot(x1 - x0, y1 - y0), n = Math.max(2, Math.round(l / paso)), nx = -(y1 - y0) / l, ny = (x1 - x0) / l
  return Array.from({ length: n + 1 }, (_, i) => { const k = i / n, d = i && i < n ? (r(i * 0.31) * 0.75 + (q() - 0.5) * 0.6) * fuerza : 0; return [x0 + (x1 - x0) * k + nx * d, y0 + (y1 - y0) * k + ny * d] })
}
export const camino = (pts, cierra = true) => 'M' + pts.map((p) => p[0].toFixed(1) + ' ' + p[1].toFixed(1)).join('L') + (cierra ? 'Z' : '')

/** Papel de verdad: fibras, manchas y un poco de sombra. Devuelve una url para usar de fondo. */
const papeles = {}
export function papel({ color = '#efe7d6', fibra = 1, mancha = 0.6, w = 540, h = 960, semilla = 3 } = {}) {
  const k = JSON.stringify([color, fibra, mancha, w, h, semilla])
  if (papeles[k]) return papeles[k]
  const c = lienzo(w, h), g = c.getContext('2d'), r = azar(semilla)
  g.fillStyle = color; g.fillRect(0, 0, w, h)
  const nube = (n, op, esc) => { // manchas grandes: ruido pequeño estirado
    const p = lienzo(n, Math.round((n * h) / w)), q = p.getContext('2d'), d = q.createImageData(p.width, p.height)
    for (let i = 0; i < d.data.length; i += 4) { const v = r(); d.data[i] = 90; d.data[i + 1] = 62; d.data[i + 2] = 28; d.data[i + 3] = v * v * op }
    q.putImageData(d, 0, 0); g.imageSmoothingQuality = 'high'; g.save(); g.filter = `blur(${esc}px)`; g.drawImage(p, -esc, -esc, w + 2 * esc, h + 2 * esc); g.restore()
  }
  nube(7, 95 * mancha, 30); nube(26, 60 * mancha, 9)
  const d = g.getImageData(0, 0, w, h)
  for (let i = 0; i < d.data.length; i += 4) { const v = (r() + r() - 1) * 13 * fibra; d.data[i] += v; d.data[i + 1] += v; d.data[i + 2] += v }
  g.putImageData(d, 0, 0)
  for (let i = 0; i < 260 * fibra; i++) { // fibras
    const x = r() * w, y = r() * h, a = r() * 6.3, l = 4 + r() * 13
    g.strokeStyle = r() < 0.5 ? 'rgba(90,66,40,.10)' : 'rgba(255,252,240,.16)'; g.lineWidth = 0.5 + r() * 0.6
    g.beginPath(); g.moveTo(x, y); g.quadraticCurveTo(x + Math.cos(a) * l * 0.5 + r() * 3, y + Math.sin(a) * l * 0.5, x + Math.cos(a) * l, y + Math.sin(a) * l); g.stroke()
  }
  return (papeles[k] = c.toDataURL('image/webp', 0.9))
}
/** Grano para poner encima con `mix-blend-mode`. */
export function grano(w = 256, semilla = 5, fuerza = 60) {
  const k = 'g' + [w, semilla, fuerza]
  if (papeles[k]) return papeles[k]
  const c = lienzo(w, w), g = c.getContext('2d'), d = g.createImageData(w, w), r = azar(semilla)
  for (let i = 0; i < d.data.length; i += 4) { d.data[i] = d.data[i + 1] = d.data[i + 2] = 128 + (r() - 0.5) * 2 * fuerza; d.data[i + 3] = 255 }
  g.putImageData(d, 0, 0)
  return (papeles[k] = c.toDataURL())
}
