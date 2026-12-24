// Fotografía la capa fotograma a fotograma. Uso: node render.mjs encargo.json
// encargo: { datos, salida, cuadros, mapa, resto, sal, solo? }. Los dibujos ya hechos se guardan por su contenido: cambiar un título solo repinta ese título.
import crypto from 'node:crypto'
import fs from 'node:fs'
import path from 'node:path'
import { navegador, sirve } from './navegador.mjs'
const o = JSON.parse(fs.readFileSync(process.argv[2], 'utf8')), { datos, salida, almacen } = o
fs.rmSync(salida, { recursive: true, force: true })
fs.mkdirSync(salida, { recursive: true }); fs.mkdirSync(almacen, { recursive: true })
const nombre = (i) => path.join(salida, String(i).padStart(5, '0') + '.png')
const lista = o.solo ? o.solo : Array.from({ length: datos.fotogramas }, (_, i) => i)
const n = Math.max(1, Math.min(datos.hilos || 4, Math.ceil(lista.length / 24)))
const fuera = {}, avisos = {}
let fotos = 0, latido = Date.now(), hechos = 0, dicho = 0
// Si el navegador se queda colgado, mejor decirlo que esperar para siempre
setInterval(() => { if (Date.now() - latido > 120_000) console.error('El navegador que dibuja no contesta. Cierra programas y prueba otra vez.'), process.exit(1) }, 5000).unref()
const s = await sirve({ '/_f/': o.cuadros || salida, ...o.mapa }, o.resto)
const enlaza = (de, a) => { try { fs.linkSync(de, a) } catch { fs.copyFileSync(de, a) } }
// Los tramos se reparten en trozos pequeños: así ningún trabajador se queda con lo difícil
const trozos = []
for (let i = 0; i < lista.length; i += 15) trozos.push(lista.slice(i, i + 15))
async function trabajador() {
  const b = await navegador(), p = await b.newPage({ viewport: { width: datos.ancho, height: datos.alto } }), fallos = []
  p.on('pageerror', (e) => fallos.push(e.message))
  const c = await p.context().newCDPSession(p)
  await c.send('Emulation.setDefaultBackgroundColorOverride', { color: { r: 0, g: 0, b: 0, a: 0 } })
  await p.goto(s.url + '/editor/capa/capa.html')
  await p.waitForFunction(() => window.listo)
  await p.evaluate((d) => window.preparar(d), datos)
  for (let tr; (tr = trozos.shift()); ) for (const i of tr) {
    latido = Date.now()
    const f = await p.evaluate(async ([i, t]) => { await window.trae(i); return window.pintar(t) }, [i, i / datos.fps])
    if (fallos.length) throw Error(fallos.join('\n'))
    const g = path.join(almacen, crypto.createHash('sha1').update(o.sal + f).digest('hex') + '.png')
    if (!fs.existsSync(g)) {
      const r = await c.send('Page.captureScreenshot', { format: 'png', optimizeForSpeed: true, captureBeyondViewport: false }), tmp = g + '.' + i
      fs.writeFileSync(tmp, Buffer.from(r.data, 'base64')); fs.renameSync(tmp, g); fotos++
    } else fs.utimesSync(g, new Date(), new Date())
    enlaza(g, nombre(i))
    if (++hechos - dicho >= lista.length / 20) { dicho = hechos; process.stderr.write(`@avance ${(hechos / lista.length).toFixed(2)}\n`) }
  }
  Object.assign(fuera, await p.evaluate(() => window.fuera)); Object.assign(avisos, await p.evaluate(() => window.avisos))
  await b.close()
}
await Promise.all(Array.from({ length: n }, trabajador))
s.cierra()
console.log(JSON.stringify({ fotos, fuera, avisos }))
