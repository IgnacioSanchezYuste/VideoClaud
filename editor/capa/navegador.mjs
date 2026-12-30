// Abre el navegador que haya y le sirve los archivos del programa y del canal.
import fs from 'node:fs'
import http from 'node:http'
import path from 'node:path'
import { createRequire } from 'node:module'
import { fileURLToPath } from 'node:url'
const { chromium } = createRequire(import.meta.url)('playwright')
export const APP = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..')

/** El de Playwright va mucho más deprisa; si no está, el Edge o el Chrome del ordenador. */
export async function navegador(opciones = {}) {
  const args = ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--force-color-profile=srgb', '--autoplay-policy=no-user-gesture-required', '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1, EXCLUDE localhost', ...(opciones.args || [])]
  const intentos = [{}, { channel: 'msedge' }, { channel: 'chrome' }]
  if (process.env.VC_NAVEGADOR) intentos.unshift({ executablePath: process.env.VC_NAVEGADOR })
  let fallo
  for (const extra of intentos) {
    try { return await chromium.launch({ ...opciones, ...extra, args }) } catch (e) { fallo ??= e }
  }
  throw fallo
}

const TIPOS = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.webp': 'image/webp', '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.avif': 'image/avif', '.woff2': 'font/woff2', '.glb': 'model/gltf-binary', '.wasm': 'application/wasm', '.mp4': 'video/mp4' }

/** Un servidor solo para este ordenador. `mapa`: { '/_c/': carpeta, … }; lo que no está ahí sale del programa y, si no, de `resto`. */
export async function sirve(mapa = {}, resto = null) {
  const s = http.createServer((q, r) => {
    const u = decodeURIComponent(q.url.split('?')[0])
    if (/(^|[/\\])\./.test(u)) return r.writeHead(403), r.end() // ni «..» para salirse ni archivos ocultos
    const p = Object.keys(mapa).find((k) => u.startsWith(k))
    const prueba = p ? [[mapa[p], u.slice(p.length)]] : [[APP, u.slice(1)], ...(resto ? [[resto, u.slice(1)]] : [])]
    for (const [base, rel] of prueba) {
      if (!p && base === APP && !/^(editor|node_modules)\//.test(rel)) continue
      const f = path.resolve(base, rel)
      if (!f.startsWith(path.resolve(base) + path.sep)) continue
      try {
        const b = fs.readFileSync(f)
        r.writeHead(200, { 'content-type': TIPOS[path.extname(f).toLowerCase()] || 'application/octet-stream', 'cache-control': p === '/_f/' ? 'no-store' : 'max-age=600' })
        return r.end(b)
      } catch (e) { if (['EBUSY', 'EPERM', 'EACCES', 'EMFILE'].includes(e.code)) return r.writeHead(503), r.end() } // está, pero ahora no se deja leer. Si no está, a la siguiente carpeta
    }
    r.writeHead(404), r.end()
  })
  await new Promise((ok) => s.listen(0, '127.0.0.1', ok))
  return { url: `http://127.0.0.1:${s.address().port}`, cierra: () => (s.closeAllConnections?.(), s.close()) }
}

// Suelto, solo comprueba que hay uno
if (process.argv[1] === fileURLToPath(import.meta.url)) await (await navegador()).close()
