// Fotografía la capa fotograma a fotograma. Uso: node render.mjs encargo.json
// Lo transparente va en PNG (salida/00012.png) y lo opaco en JPEG (salida/o/00012.jpg), que ocupa cuatro veces menos.
// encargo: { datos, salida, cuadros, mapa, resto, sal, solo? }. Los dibujos ya hechos se guardan por su contenido: cambiar un título solo repinta ese título.
import crypto from 'node:crypto'
import fs from 'node:fs'
import path from 'node:path'
import zlib from 'node:zlib'
import { navegador, sirve } from './navegador.mjs'
const o = JSON.parse(fs.readFileSync(process.argv[2], 'utf8')), { datos, salida, almacen } = o
fs.rmSync(salida, { recursive: true, force: true })
fs.mkdirSync(path.join(salida, 'o'), { recursive: true }); fs.mkdirSync(almacen, { recursive: true })
const nombre = (i, opaco) => path.join(salida, opaco ? 'o' : '', String(i).padStart(5, '0') + (opaco ? '.jpg' : '.png'))
const lista = o.solo ? o.solo : Array.from({ length: datos.fotogramas }, (_, i) => i)
const n = Math.max(1, Math.min(datos.hilos || 4, Math.ceil(lista.length / 24)))
const fuera = {}, avisos = {}, letra = {}, opacos = []
let fotos = 0, latido = Date.now(), hechos = 0, dicho = 0
// Si el navegador se queda colgado, mejor decirlo que esperar para siempre
setInterval(() => { if (Date.now() - latido > 120_000) console.error('El navegador que dibuja no contesta. Cierra programas y prueba otra vez.'), process.exit(1) }, 5000).unref()
const s = await sirve({ '/_f/': o.cuadros || salida, ...o.mapa }, o.resto)
const enlaza = (de, a) => { try { fs.linkSync(de, a) } catch { fs.rmSync(a, { force: true }); fs.copyFileSync(de, a) } } // sin borrar antes, se escribiría encima de otro dibujo guardado: son el mismo archivo
// Los tramos se reparten en trozos pequeños: así ningún trabajador se queda con lo difícil
const trozos = []
for (let i = 0; i < lista.length; i += 15) trozos.push(lista.slice(i, i + 15))
/** Un PNG transparente entero. */
function transparente(w, h) {
  const crc = (b) => { let c = ~0; for (const x of b) { c ^= x; for (let k = 0; k < 8; k++) c = (c >>> 1) ^ (0xedb88320 & -(c & 1)) } return ~c >>> 0 }
  const trozo = (n, d) => { const t = Buffer.concat([Buffer.from(n), d]), r = Buffer.alloc(t.length + 8); r.writeUInt32BE(d.length, 0); t.copy(r, 4); r.writeUInt32BE(crc(t), t.length + 4); return r }
  const cab = Buffer.alloc(13); cab.writeUInt32BE(w, 0); cab.writeUInt32BE(h, 4); cab[8] = 8; cab[9] = 6
  return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), trozo('IHDR', cab), trozo('IDAT', zlib.deflateSync(Buffer.alloc((w * 4 + 1) * h))), trozo('IEND', Buffer.alloc(0))])
}
async function trabajador() {
  const b = await navegador(), p = await b.newPage({ viewport: { width: datos.ancho, height: datos.alto } }), fallos = []
  p.on('pageerror', (e) => fallos.push(e.message))
  const c = await p.context().newCDPSession(p)
  await c.send('Emulation.setDefaultBackgroundColorOverride', { color: { r: 0, g: 0, b: 0, a: 0 } })
  await p.goto(s.url + '/editor/capa/capa.html')
  await Promise.race([p.waitForFunction(() => window.listo), new Promise((_, mal) => { const v = setInterval(() => { if (fallos.length) { clearInterval(v); mal(Error(fallos.join('\n'))) } }, 100); v.unref() })])
  await p.evaluate((d) => window.preparar(d), datos)
  for (let tr; (tr = trozos.shift()); ) for (const i of tr) {
    latido = Date.now()
    const f = await p.evaluate(async ([i, t]) => { await window.trae(i); return window.pintar(t) }, [i, i / datos.fps])
    if (fallos.length) throw Error(fallos.join('\n'))
    const opaco = f[0] === '#', g = path.join(almacen, crypto.createHash('sha1').update(o.sal + f).digest('hex') + (opaco ? '.jpg' : '.png'))
    if (opaco) opacos.push(i)
    if (!fs.existsSync(g)) {
      const r = await c.send('Page.captureScreenshot', { ...(opaco ? { format: 'jpeg', quality: 92 } : { format: 'png' }), optimizeForSpeed: true, captureBeyondViewport: false }), tmp = `${g}.${process.pid}-${i}`
      fs.writeFileSync(tmp, Buffer.from(r.data, 'base64')); fotos++
      try { fs.renameSync(tmp, g) } catch (e) { fs.rmSync(tmp, { force: true }); if (!fs.existsSync(g)) throw e } // otro ha hecho el mismo a la vez
    } else fs.utimesSync(g, new Date(), new Date())
    enlaza(g, nombre(i, opaco))
    if (++hechos - dicho >= lista.length / 50) { dicho = hechos; try { fs.writeFileSync(process.argv[2] + '.avance', (hechos / lista.length).toFixed(3)) } catch { /* es solo para la barra */ } }
  }
  Object.assign(fuera, await p.evaluate(() => window.fuera)); Object.assign(avisos, await p.evaluate(() => window.avisos)); Object.assign(letra, await p.evaluate(() => window.letra))
  await b.close()
}
await Promise.all(Array.from({ length: n }, trabajador))
s.cierra()
// ffmpeg quiere la serie de PNG sin huecos: donde el dibujo es opaco va uno vacío
opacos.sort((a, b) => a - b)
const tramos = []
for (const i of opacos) { const u = tramos.at(-1); u && u[1] === i ? (u[1] = i + 1) : tramos.push([i, i + 1]) }
if (opacos.length && !o.solo) {
  const vacio = path.join(salida, 'vacio.dat')
  fs.writeFileSync(vacio, transparente(datos.ancho, datos.alto)) // del mismo tamaño: si cambia a mitad, ffmpeg vuelve a empezar
  for (const i of opacos) enlaza(vacio, nombre(i, false))
}
console.log(JSON.stringify({ fotos, fuera, avisos, letra, opacos: tramos }))
