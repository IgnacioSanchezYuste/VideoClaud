// Mira fotogramas. Uso: node vision.mjs caras|gestos|persona encargo.json
//   caras:   { carpeta, modelos, salida }                → salida.json: { "00001.jpg": [[x, y, alto, ancho, seguridad], …] }
//   gestos:  { carpeta, modelos, salida }                → salida.json: { "00001.jpg": [ojos, mira, gesto, rara] | null }
//   persona: { carpeta, modelos, salida, modelo }        → salida/00001.jpg en gris
import fs from 'node:fs'
import path from 'node:path'
import { navegador, sirve } from '../capa/navegador.mjs'
const [, , que, archivo] = process.argv
const e = JSON.parse(fs.readFileSync(archivo, 'utf8'))
const fotos = fs.readdirSync(e.carpeta).filter((f) => f.endsWith('.jpg')).sort()
const s = await sirve({ '/_f/': e.carpeta, '/_m/': e.modelos })
const n = Math.max(1, Math.min(e.hilos || 3, Math.ceil(fotos.length / (que === 'persona' ? 6 : 24))))
const sale = {}
if (que === 'persona') fs.mkdirSync(e.salida, { recursive: true })
await Promise.all(Array.from({ length: n }, async (_, k) => {
  const b = await navegador(), p = await b.newPage(), mias = fotos.slice(Math.floor((fotos.length * k) / n), Math.floor((fotos.length * (k + 1)) / n))
  await p.goto(s.url + '/editor/vision/vision.html')
  await p.addScriptTag({ type: 'module', url: '/editor/vision/pagina.js' })
  await p.waitForFunction(() => window.lista)
  let antes = -9
  for (const f of mias) {
    const i = parseInt(f)
    if (que !== 'persona') sale[f] = await p.evaluate(([q, u]) => window[q](u), [que, '/_f/' + f])
    else fs.writeFileSync(path.join(e.salida, f), Buffer.from(await p.evaluate(([u, m, j]) => window.persona(u, m, j), ['/_f/' + f, e.modelo, i - antes <= 2]), 'base64'))
    antes = i
  }
  await b.close()
}))
if (que !== 'persona') fs.writeFileSync(e.salida, JSON.stringify(sale))
s.cierra()
