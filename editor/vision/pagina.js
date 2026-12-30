// Lo que ve el ordenador en un fotograma: caras y personas. MediaPipe corre aquí, en local; no sale nada de esta máquina.
import { FilesetResolver, FaceDetector, FaceLandmarker, ImageSegmenter } from '/node_modules/@mediapipe/tasks-vision/vision_bundle.mjs'
const wasm = await FilesetResolver.forVisionTasks('/node_modules/@mediapipe/tasks-vision/wasm')
const base = (m) => ({ baseOptions: { modelAssetPath: '/_m/' + m, delegate: 'CPU' }, runningMode: 'IMAGE' })
const abre = async (u) => { const i = new Image(); i.src = u; await i.decode(); return i }
let caras, rostro, gente = {}

window.caras = async (u) => {
  caras ??= await FaceDetector.createFromOptions(wasm, { ...base('blaze_face_full_range.tflite'), minDetectionConfidence: 0.5 })
  const i = await abre(u)
  return caras.detect(i).detections.map(({ boundingBox: b, categories: [c] }) => [(b.originX + b.width / 2) / i.width, (b.originY + b.height / 2) / i.height, b.height / i.height, b.width / i.width, +c.score.toFixed(2)].map((v) => +v.toFixed(4)))
}

/** Cómo sale una cara, de 0 a 1: [ojos abiertos, mira a la cámara, expresión, boca a medio decir algo]. null si no se le ve bien. */
window.gestos = async (u) => {
  rostro ??= await FaceLandmarker.createFromOptions(wasm, { ...base('face_landmarker.task'), numFaces: 1, minFaceDetectionConfidence: 0.35, outputFaceBlendshapes: true, outputFacialTransformationMatrixes: true })
  const { faceBlendshapes: [f], facialTransformationMatrixes: [m] } = rostro.detect(await abre(u)); if (!f || !m) return null
  const b = Object.fromEntries(f.categories.map((c) => [c.categoryName, c.score])), dos = (k) => (b[k + 'Left'] + b[k + 'Right']) / 2, lim = (v) => Math.min(1, Math.max(0, v)), d = m.data
  const giro = Math.max(Math.abs(Math.atan2(d[8], d[10])), 1.2 * Math.abs(Math.asin(lim(Math.abs(d[9]))))) * 180 / Math.PI
  const aparta = Math.max(...['Out', 'In', 'Up', 'Down'].flatMap((k) => [b[`eyeLook${k}Left`], b[`eyeLook${k}Right`]]))
  const ojos = 1 - lim((Math.max(b.eyeBlinkLeft, b.eyeBlinkRight) - 0.25) / 0.35), mira = (1 - lim((giro - 8) / 30)) * (1 - 0.6 * lim((aparta - 0.25) / 0.5))
  const gesto = lim(Math.max(1.2 * dos('mouthSmile'), 0.8 * b.browInnerUp + 0.6 * dos('eyeWide'), b.jawOpen > 0.4 ? b.jawOpen : 0))
  const rara = lim(Math.max(b.mouthPucker * 0.8, b.mouthFunnel, b.mouthLeft, b.mouthRight, b.cheekPuff, b.jawOpen > 0.08 && b.jawOpen < 0.35 ? 0.35 : 0))
  return [ojos, mira, gesto, rara].map((v) => +v.toFixed(2))
}

/** Media en una ventana de radio r, en dos pasadas. */
function caja(s, w, h, r) {
  const t = new Float32Array(s.length), d = new Float32Array(s.length)
  for (let y = 0; y < h; y++) {
    const o = y * w; let a = 0
    for (let x = 0; x <= Math.min(r, w - 1); x++) a += s[o + x]
    for (let x = 0; x < w; x++) { t[o + x] = a / (Math.min(w - 1, x + r) - Math.max(0, x - r) + 1); if (x + r + 1 < w) a += s[o + x + r + 1]; if (x - r >= 0) a -= s[o + x - r] }
  }
  const f = new Float32Array(w)
  for (let y = 0; y <= Math.min(r, h - 1); y++) for (let x = 0; x < w; x++) f[x] += t[y * w + x]
  for (let y = 0; y < h; y++) {
    const n = Math.min(h - 1, y + r) - Math.max(0, y - r) + 1
    for (let x = 0; x < w; x++) d[y * w + x] = f[x] / n
    if (y + r + 1 < h) for (let x = 0; x < w; x++) f[x] += t[(y + r + 1) * w + x]
    if (y - r >= 0) for (let x = 0; x < w; x++) f[x] -= t[(y - r) * w + x]
  }
  return d
}
/** Filtro guiado: pega el borde del recorte al borde de verdad de la imagen. */
function afina(m, g, w, h, r, eps) {
  const n = m.length, gm = new Float32Array(n), gg = new Float32Array(n)
  for (let i = 0; i < n; i++) { gm[i] = g[i] * m[i]; gg[i] = g[i] * g[i] }
  const G = caja(g, w, h, r), M = caja(m, w, h, r), GM = caja(gm, w, h, r), GG = caja(gg, w, h, r)
  for (let i = 0; i < n; i++) { const a = (GM[i] - G[i] * M[i]) / (GG[i] - G[i] * G[i] + eps); gm[i] = a; gg[i] = M[i] - a * G[i] }
  const A = caja(gm, w, h, r), B = caja(gg, w, h, r)
  for (let i = 0; i < n; i++) M[i] = Math.min(1, Math.max(0, A[i] * g[i] + B[i]))
  return M
}

/** Quita las manchas: trozos sueltos que no llegan al 7 % de la persona (una barandilla, un bolso, algo del fondo). */
function limpia(m, w, h) {
  const q = 4, W = Math.ceil(w / q), H = Math.ceil(h / q), de = new Int32Array(W * H), area = [0], pila = []
  const hay = (i) => { const a = i % W, b = (i - a) / W; return m[Math.min(h - 1, b * q + 2) * w + Math.min(w - 1, a * q + 2)] > 0.3 }
  for (let i = 0; i < de.length; i++) {
    if (de[i] || !hay(i)) continue
    const n = area.push(0) - 1
    for (de[i] = n, pila.push(i); pila.length;) {
      const o = pila.pop(), a = o % W; area[n]++
      for (const [s, bien] of [[o - 1, a > 0], [o + 1, a < W - 1], [o - W, o >= W], [o + W, o < W * (H - 1)]]) if (bien && !de[s] && hay(s)) { de[s] = n; pila.push(s) }
    }
  }
  const tope = Math.max(...area) * 0.07
  if (area.length < 2) return m
  const vale = caja(Float32Array.from(de, (n) => +(area[n] >= tope && n > 0)), W, H, 2)
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) if (!vale[(y >> 2) * W + (x >> 2)]) m[y * w + x] = 0
  return m
}

const c = document.createElement('canvas'), x = c.getContext('2d', { willReadFrequently: true })
let antes = null
/** Quién es persona y quién fondo, en gris. `modelo`: rapido o fino. Devuelve un JPEG en base64. */
window.persona = async (u, modelo, sigue) => {
  const s = (gente[modelo] ??= await ImageSegmenter.createFromOptions(wasm, { ...base(modelo === 'fino' ? 'selfie_multiclass_256x256.tflite' : 'selfie_segmenter.tflite'), outputCategoryMask: false, outputConfidenceMasks: true }))
  const i = await abre(u), w = i.width, h = i.height, r = s.segment(i), k = r.confidenceMasks[0].getAsFloat32Array(), m = new Float32Array(w * h)
  for (let j = 0; j < m.length; j++) { const v = modelo === 'fino' ? 1 - k[j] : k[j]; m[j] = Math.min(1, Math.max(0, (v - 0.16) / 0.68)) }
  r.close()
  c.width = w; c.height = h; x.drawImage(i, 0, 0)
  const p = x.getImageData(0, 0, w, h), g = new Float32Array(w * h)
  for (let j = 0; j < g.length; j++) g[j] = (p.data[4 * j] * 0.3 + p.data[4 * j + 1] * 0.59 + p.data[4 * j + 2] * 0.11) / 255
  let a = afina(limpia(m, w, h), g, w, h, Math.round(w / 60), 4e-4)
  // Entre un fotograma y el siguiente el borde no puede temblar
  if (sigue && antes?.length === a.length) for (let j = 0; j < a.length; j++) { const d = Math.abs(a[j] - antes[j]); if (d < 0.35) a[j] += (antes[j] - a[j]) * 0.45 }
  antes = a
  for (let j = 0; j < g.length; j++) { const v = 255 * Math.min(1, Math.max(0, (a[j] - 0.06) / 0.86)); p.data[4 * j] = p.data[4 * j + 1] = p.data[4 * j + 2] = v; p.data[4 * j + 3] = 255 }
  x.putImageData(p, 0, 0)
  return c.toDataURL('image/jpeg', 0.94).split(',')[1]
}
window.lista = true
