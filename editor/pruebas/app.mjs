// Usa la app entera como lo haría una persona, en un canal nuevo de una carpeta aparte.
//   node editor/pruebas/app.mjs [carpeta para las capturas] [--deprisa]      --deprisa: sin hacer el vídeo final
// No llama a la IA, no publica nada y no toca tus vídeos.
import { spawn, spawnSync } from 'node:child_process'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { APP, navegador } from '../capa/navegador.mjs'

const args = process.argv.slice(2), deprisa = args.includes('--deprisa'), fotos = args.find((x) => !x.startsWith('--'))
const PUERTO = 4890, U = `http://127.0.0.1:${PUERTO}/`, TMP = fs.mkdtempSync(path.join(os.tmpdir(), 'vc-prueba-')), TALLER = path.join(TMP, 'taller')
if (fotos) fs.mkdirSync(fotos, { recursive: true })
const py = ['.venv/Scripts/python.exe', '.venv/bin/python'].map((x) => path.join(APP, x)).find(fs.existsSync) || 'python3'
let mal = 0, salida = ''; const t0 = Date.now()
const ok = (n, b, x = '') => { if (!b) mal++; console.log(`${b ? '✓' : '✗'} ${n}${x && ` · ${x}`}  [${Math.round((Date.now() - t0) / 1000)} s]`) }
const s = spawn(py, ['editor/vc.py', 'app', '--callado', '--puerto', String(PUERTO)], { cwd: APP, env: { ...process.env, VC_CASA: path.join(TMP, 'casa'), VC_TALLER: TALLER, VC_SIN_PILOTO: '1', VC_CLAUDE: 'no', VC_MODELOS: process.env.VC_MODELOS || path.join(process.env.VC_CASA || path.join(os.homedir(), '.videoclaud'), 'modelos') } })
s.stdout.on('data', (d) => (salida += d)); s.stderr.on('data', (d) => (salida += d))
const api = async (r, d) => { const x = await fetch(U + 'api/' + r, d ? { method: 'POST', headers: { 'X-VC': '1', 'Content-Type': 'application/json' }, body: JSON.stringify(d) } : {}); return x.json() }
const dicho = async () => (await api('todo')).charla.filter((x) => x.quien === 'fallo').slice(-3).map((x) => x.texto).join(' | ').slice(-900) // lo que la app ha dicho que ha ido mal
let b
try {
  for (let i = 0; ; i++) { try { await fetch(U); break } catch { if (i > 80) throw Error('no abre'); await new Promise((r) => setTimeout(r, 500)) } }
  ok('se abre', true)
  b = await navegador()
  const c = await b.newContext({ viewport: { width: 1500, height: 900 }, locale: 'es-ES' }), p = await c.newPage(), errores = []
  p.setDefaultTimeout(20000)
  p.on('pageerror', (e) => errores.push(e.message)); p.on('console', (m) => m.type() === 'error' && !/favicon/.test(m.location().url) && errores.push(m.text().slice(0, 200) + ' ' + m.location().url))
  let nf = 0; const foto = (n) => fotos && p.screenshot({ path: path.join(fotos, `${String(++nf).padStart(2, '0')}-${n}.jpg`), type: 'jpeg', quality: 80 }).catch((e) => console.log(`  (sin foto de «${n}»: ${e.message.split('\n')[0]})`))
  const quieto = (ms = 350) => p.waitForTimeout(ms), acaba = async (f, s = 20) => { for (let i = 0; i < s * 5; i++) { if (await f()) return true; await quieto(200) } return false } // hay máquinas muy lentas
  // Un `x && h(…)` mal puesto escribe «false» en la página
  const basura = () => p.evaluate(() => { const t = [], w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); while (w.nextNode()) if (/^\s*(false|true|null)\s*$|undefined|NaN|\[object /.test(w.currentNode.data) && !w.currentNode.parentElement.closest('style,script')) t.push(w.currentNode.data.trim().slice(0, 60)); return t })
  const ve = async (r) => { await p.evaluate((r) => (location.hash = r), r); await quieto(900) }
  const libre = () => p.waitForFunction(() => !document.querySelector('.entrevista footer .pensando'), null, { timeout: 60000 })
  const sigue = async () => { await libre(); if (await p.locator('.entrevista').count()) await p.click('.entrevista footer .principal'); await quieto(300); await libre(); await quieto(150) }, titulo = () => p.locator('.paso h1').textContent()

  // ---- la primera vez
  await p.goto(U); await p.waitForSelector('.entrevista'); await foto('hola')
  await p.locator('.paso button', { hasText: 'Español' }).click(); await quieto(700)
  await p.locator('.paso input').first().fill('Canal de prueba'); await sigue(); await quieto(700)
  for (let k = 0; k < 16 && (await p.locator('.entrevista').count()); k++) {
    const t = await titulo()
    if (/De qué hablas/.test(t)) await p.locator('.paso textarea').fill('Robots hechos en casa, para gente que no sabe nada de electrónica')
    else if (/Para quién/.test(t)) await p.locator('.paso textarea').fill('Gente de 25 a 45 que quiere empezar')
    else if (/Tu marca/.test(t)) await foto('marca')
    if (/Qué buscas|Qué se ve de ti/.test(t)) { await p.locator('.paso .elige button').first().click(); await quieto(500); if ((await titulo()) !== t) continue }
    await sigue(); await quieto(300)
  }
  await p.waitForFunction(() => !document.querySelector('.entrevista'), null, { timeout: 20000 })
  const perfil = (await api('todo')).perfil; ok('las preguntas de la primera vez se guardan', /Robots/.test(perfil.que) && perfil.objetivo && perfil.sale, `${perfil.objetivo}, ${perfil.sale}`)
  await quieto(800); await foto('inicio')

  // ---- un vídeo con un clip
  await ve('#/nuevo/clips'); await p.setInputFiles('.suelta input', path.join(APP, 'editor/banco/muestras/puente.mp4'))
  await p.waitForFunction(() => [...document.querySelectorAll('.subida i')].some((x) => x.style.width === '100%'), null, { timeout: 30000 }); await sigue()
  await p.locator('.paso textarea').fill('Una discusión en un puente sobre robots'); await sigue()
  for (let k = 0; k < 4 && !(await p.locator('.paso .estilo').count()); k++) await sigue()
  await foto('estilos')
  await p.locator('.paso .estilo', { hasText: 'Impacto' }).first().click(); await quieto()
  for (let k = 0; k < 8 && !/Así lo voy a hacer/.test(await titulo()); k++) await sigue()
  await foto('resumen'); await sigue()
  await p.waitForURL(/#\/video\/V001/, { timeout: 20000 })
  await p.waitForSelector('.bloque.plano', { timeout: 300000 }); await quieto(1200)
  const lee = async () => (await api('video/V001')).montaje, txt = JSON.stringify
  const m1 = await lee(); ok('hay un primer montaje', m1.planos.length > 1 && m1.estilo, `${m1.planos.length} planos, estilo ${txt(m1.estilo)}`); await foto('editor')

  // ---- tocar la línea de tiempo
  const listo = async () => { await quieto(300); await p.waitForFunction(() => !document.querySelector('.editor.pensando'), null, { timeout: 90000 }) }
  const caja = async (l) => { for (let i = 0; i < 60; i++) { const q = await l.boundingBox(); if (q) return q; await quieto(50) } throw Error('no se ve el bloque') }
  const bloque = (que, i) => p.locator(`.bloque.${que}`).nth(i)
  await listo()
  const q = await caja(bloque('plano', 1)); await p.mouse.click(q.x + q.width / 2, q.y + 15); await quieto()
  const reg = await p.locator('.regla').boundingBox(); await p.mouse.click(q.x + q.width / 2, reg.y + 12); await quieto(); await p.keyboard.press('s'); await listo()
  ok('partir un plano', (await lee()).planos.length === m1.planos.length + 1)
  await p.keyboard.press('Delete'); await listo(); ok('quitarlo', (await lee()).planos.length === m1.planos.length)
  await p.keyboard.press('Control+z'); await p.keyboard.press('Control+z'); await listo(); ok('deshacer las dos cosas, muy seguidas', txt((await lee()).planos) === txt(m1.planos)) // sin esperar entre una y otra, como hace la gente
  await p.keyboard.press('Control+y'); await listo(); ok('rehacer', (await lee()).planos.length === m1.planos.length + 1); await p.keyboard.press('Control+z'); await listo()
  const n0 = errores.length, p2 = await p.evaluate(async () => { const e = document.querySelector('.editor').ed; await e.toca([{ que: 'no-existe' }]); await e.toca([{ que: 'corta', t: 1 }]); return e.m.planos.length })
  await listo(); ok('un cambio que falla no estropea los siguientes', p2 === m1.planos.length + 1, `${p2} planos`); await p.keyboard.press('Control+z'); await listo()
  for (let i = errores.length; i-- > n0;) if (/api\/toque/.test(errores[i])) errores.splice(i, 1) // ese era a propósito
  if (await p.locator('.bloque.pieza').count()) {
    await bloque('pieza', 0).click(); await quieto(500); const a = p.locator('.dentro textarea').first()
    if (await a.count()) { await a.fill('Prueba *viva*'); await a.blur(); await listo(); ok('un texto cambiado se ve al momento', await acaba(async () => /viva/i.test(await p.frameLocator('iframe').locator('body').innerText()))) }
  }
  await p.keyboard.press('Escape'); await p.mouse.click(reg.x + 4, reg.y + 12); await quieto(); await p.keyboard.press('Space'); const anda = await acaba(async () => !/^0:0[01],/.test(await p.locator('.reloj').textContent())); await p.keyboard.press('Space'); await quieto()
  ok('se reproduce', anda, await p.locator('.reloj').textContent())
  await p.locator('.solapas button').nth(1).click(); await quieto(500); await foto('texto'); const palabras = await p.locator('.dentro [data-w], .dentro .palabra').count(); ok('se entiende lo que dicen', palabras > 12, `${palabras} palabras`)
  await p.locator('.solapas button').nth(2).click(); await quieto(500); await p.locator('.lado .estilo', { hasText: 'Editorial' }).first().click(); await quieto(500); await listo()
  ok('cambiar de estilo', /editorial/.test(txt((await lee()).estilo))); await foto('otro-estilo'); await p.keyboard.press('Control+z'); await listo()
  await p.locator('.barra-linea button', { hasText: 'Gráfico' }).click(); await quieto(900); await foto('piezas'); await p.keyboard.press('Escape'); await quieto()
  ok('sin errores en el editor', !errores.length, errores.splice(0).slice(0, 3).join(' | '))

  // ---- los clips que están en el móvil: se abre la dirección del código y se suben desde una pantalla pequeña
  await ve('#/nuevo/clips'); await p.getByText('Los tengo en el móvil').click(); await p.waitForSelector('dialog[open] svg'); await quieto(300); await foto('qr')
  const mc = await b.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, locale: 'es-ES' }), m = await mc.newPage(); m.on('pageerror', (e) => errores.push('móvil: ' + e.message))
  await m.goto((await p.locator('dialog[open] code').textContent()).trim().replace(/\/\/[^:/]+:/, '//127.0.0.1:')); await m.locator('details[open] input[type=file]').first().setInputFiles(path.join(APP, 'editor/banco/muestras/puente.mp4'))
  ok('los clips del móvil llegan solos', await acaba(async () => /Tengo 1/.test(await p.locator('dialog[open]').textContent()), 40)); if (fotos) await m.screenshot({ path: path.join(fotos, 'movil.jpg'), type: 'jpeg', quality: 80 }); await mc.close()
  await p.getByText('Ya están todos').click(); await sigue(); ok('y la entrevista sigue', !(await p.locator('dialog[open]').count()) && !/suelta|clips/i.test(await titulo()), await titulo()); ok('sin errores al subir desde el móvil', !errores.length, errores.splice(0).slice(0, 3).join(' | '))
  { const id = (await api('tablero')).tablero.map((v) => v.id).sort().pop(); await ve('#/video/V001/editar'); await p.waitForSelector('.bloque.plano'); if (id !== 'V001') { const r = await api('borra/' + id, {}); ok('se tira un vídeo recién subido', !r.error, r.error) } }

  // ---- las imágenes libres, con unas webs de mentira: una pide un respiro, una miniatura falla a la primera y la foto no se deja bajar
  {
    let veces = 0, minis = 0; const n = errores.length, una = (k, ancho) => ({ clave: k, titulo: k, autor: 'A', licencia: 'CC0', tipo: 'foto', ancho, alto: 2000, mini: `https://x.invalid/${k}.png` })
    await p.route('**/api/archivo?*', (r) => r.fulfill({ json: veces++ ? { resultados: [una('dos', 3000), una('uno', 500)], fallos: {} } : { resultados: [una('uno', 500)], fallos: { 'Wikimedia Commons': 'pide esperar 1 s' }, espera: 1 } }))
    await p.route('https://x.invalid/**', (r) => r.fulfill(minis++ ? { contentType: 'image/svg+xml', body: '<svg xmlns="http://www.w3.org/2000/svg" width="40" height="30"/>' } : { status: 429, contentType: 'text/html', body: 'no' }))
    await p.route('**/api/baja/**', (r) => r.fulfill({ status: 400, json: { error: 'Hoy no' } }))
    await ve('#/video/V001/clips'); await p.getByText('Buscar imágenes libres').first().click(); const v = p.locator('dialog[open]'); await v.locator('input').first().fill('faro'); await v.getByText('Fotos', { exact: true }).click()
    ok('buscar imágenes libres: lo que tarda llega solo y no mueve lo demás', await acaba(async () => (await v.locator('.clip-g b').allTextContents()).join() === 'uno,dos'))
    ok('una miniatura que falla se vuelve a pedir', await acaba(() => v.locator('.clip-g img').evaluateAll((l) => l.length === 2 && l.every((i) => i.naturalWidth && i.style.visibility !== 'hidden'))))
    await foto('imagenes-libres'); await v.locator('.clip-g button').first().click(); await quieto(500) // la foto, antes: en una máquina lenta tarda más de lo que dura un aviso
    ok('los avisos se leen aunque haya una ventana abierta', await p.evaluate(() => { const a = document.querySelector('.aviso'), r = a?.getBoundingClientRect(); return !!a && a.contains(document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2)) }))
    await p.keyboard.press('Escape'); ok('y siguen ahí al cerrarla', await acaba(async () => !(await p.locator('dialog').count()) && await p.locator('.aviso').isVisible(), 4)); await p.unrouteAll()
    for (let i = errores.length; i-- > n;) if (/x\.invalid|api\/baja/.test(errores[i])) errores.splice(i, 1)
    ok('sin errores al buscar imágenes', !errores.length, errores.splice(0).slice(0, 3).join(' | ')); await ve('#/video/V001/editar'); await p.waitForSelector('.bloque.plano')
  }

  // ---- hacerlo
  if (!deprisa) {
    await p.locator('.acciones button', { hasText: 'Hacer el vídeo' }).click()
    let v; const t = Date.now(); do { await quieto(2000); v = await api('video/V001') } while (!(v.al_dia && v.revision && v.final) && Date.now() - t < 900000 && (await api('todo')).cola.trabajos.length)
    ok('el vídeo final', v.al_dia && v.final, `${Math.round((Date.now() - t) / 1000)} s, nota ${v.revision?.nota}${v.revision?.mal?.length ? ' · ' + v.revision.mal.map((x) => x.que).join(' · ') : ''}${v.al_dia ? '' : ' · ' + await dicho()}`)
    await ve('#/video/V001/publicar'); await p.waitForSelector('.nota-g'); await quieto(2500); await foto('publicar')
    ok('con su portada y sus subtítulos', v.portada && (await (await fetch(U + 'api/subtitulos/V001')).text()).includes('-->'))
    await p.locator('.red input[type=url]').first().fill('https://www.tiktok.com/@prueba/video/1'); await p.locator('.red button').first().click(); await quieto(900)
    ok('apuntar dónde se ha publicado', Object.values((await api('video/V001')).redes).some((r) => r.estado === 'publicado'))
  }

  // ---- las demás páginas, en los dos idiomas y en estrecho
  const paginas = ['inicio', 'videos', 'ideas', 'resultados', 'marca', 'ajustes', 'video/V001/guion', 'video/V001/clips', 'video/V001/editar', 'video/V001/publicar', 'nuevo/clips', 'nuevo/idea', 'nuevo/ia', 'nuevo/largo', 'nuevo/copia']
  const ancho = () => p.evaluate(() => { const m = document.scrollingElement, sobra = m.scrollWidth - innerWidth; return sobra > 1 ? `${sobra} px` : '' })
  for (const lang of ['es', 'en']) {
    await api('ordenador', { idioma: lang }); await p.goto(U); await quieto(900); const raro = [], sale = [], restos = []
    for (const r of paginas) {
      await p.setViewportSize({ width: 1500, height: 900 }); await ve('#/' + r); await quieto(500); await foto(`${lang}-${r.replace(/\W/g, '_')}`)
      if (r === 'video/V001/editar' && await p.locator('.bloque.pieza').count()) { await p.locator('.bloque.pieza').first().click(); await quieto(600); await p.evaluate(() => document.querySelectorAll('.dentro details').forEach((d) => (d.open = true))); await foto(`${lang}-pieza`) }
      restos.push(...(await basura()).map((x) => `${r}: ${x}`))
      if (lang === 'en') raro.push(...(await p.evaluate(() => {
        const t = []; const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); while (w.nextNode()) if (w.currentNode.parentElement.offsetParent && !w.currentNode.parentElement.closest('style,script,.charla,.titulo-v')) t.push(w.currentNode.data)
        for (const x of document.querySelectorAll('[title],[placeholder],[aria-label]')) t.push(x.title, x.placeholder, x.getAttribute('aria-label'))
        return t.filter((x) => x && /[ñ¿¡]|\b(el|la|los|las|que|con|para|una|del|sin|más|vídeos?|tu|todavía|aquí|cuando)\b/i.test(x)).map((x) => x.trim().slice(0, 80))
      })).filter((x) => !/Una discusión|Canal de prueba|Robots hechos|Gente de|Español|^Plano \d|^Cambia |\(?Del\)?$/.test(x)).map((x) => `${r}: ${x}`))
      for (const w of [1024, 720]) { await p.setViewportSize({ width: w, height: 800 }); await quieto(200); const a = await ancho(); if (a) sale.push(`${r} a ${w}: ${a}`) }
      if (lang === 'es') await foto(`estrecho-${r.replace(/\W/g, '_')}`)
    }
    ok(`páginas en ${lang}`, !errores.length, errores.splice(0).slice(0, 4).join(' | ')); ok(`nada se sale por un lado (${lang})`, !sale.length, sale.join(', ')); ok(`ni restos del programa a la vista (${lang})`, !restos.length, restos.slice(0, 8).join(' | '))
    if (lang === 'en') ok('nada sin traducir', !raro.length, [...new Set(raro)].slice(0, 25).join(' | '))
  }

  // ---- lo que no se debe poder
  const pide = (r, o = {}) => fetch(U + r, { method: 'POST', body: '{}', ...o }).then((x) => x.status)
  ok('otra web no puede mandar', (await pide('api/para')) === 403 && (await pide('api/para', { headers: { 'X-VC': '1', Origin: 'https://otra.com' } })) === 403)
  const deja = []; for (const x of ['_c/..%2f..%2f..%2fcasa%2fordenador.json', 'editor/..%2f.git/config', 'node_modules/..%2f.git/config', 'web/..%2f..%2fnucleo/comun.py', '_t/..%2f..%2fcanal.json', 'editor/..%5C.git/config', '_c/.cache/app.json']) if ((await fetch(U + x)).status < 400) deja.push(x)
  ok('no enseña lo que no toca', !deja.length, deja.join(' '))

  // ---- lo que graba cualquiera: los colores que entran son los que salen, las fotos de cualquier móvil y los clips que tiemblan
  for (const [f, que] of [['colores', 'los colores salen como entran, también los de un móvil en HDR'], ['fotos', 'las fotos salen derechas, con su color y con relieve'], ['moviles', 'a los clips de móvil se les quita el temblor y van seguidos']]) {
    const r = spawnSync(py, [`editor/pruebas/${f}.py`], { cwd: APP, encoding: 'utf8', env: { ...process.env, VC_CASA: path.join(TMP, 'casa'), PYTHONIOENCODING: 'utf-8' } })
    ok(que, r.status === 0, (r.stdout || '').split('\n').filter((x) => x.startsWith('✗')).join(' | ') || (r.stderr || '').slice(-900))
  }
} catch (e) { ok('la prueba llega al final', false, e.message.slice(0, 600) + '\n' + await dicho().catch(() => '') + '\n' + salida.slice(-1500)) } finally {
  await b?.close(); s.kill(); await new Promise((r) => setTimeout(r, 800)); try { fs.rmSync(TMP, { recursive: true, force: true, maxRetries: 5 }) } catch { /* Windows a veces lo tiene cogido */ }
}
console.log(mal ? `${mal} mal` : 'Todo bien')
process.exit(mal ? 1 : 0)
