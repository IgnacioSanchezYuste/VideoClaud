// Producto y marca: modelos en 3D, vitrinas, rejillas de ventajas, detalles señalados, precios y antes/después.
import * as THREE from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js'
import { STLLoader } from 'three/addons/loaders/STLLoader.js'
import { toCreasedNormals } from 'three/addons/utils/BufferGeometryUtils.js'
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js'
import { ajusta, cifra, crea, curva, lim, limpio, llano, mezcla, parte, pon, rampa, rico, svg } from '../nucleo.js'
import { revela } from './titulos.js'
import { luz } from './fondos.js'

/** Un plató de fotografía para que lo que brilla refleje luces de verdad: softboxes sobre negro (o sobre blanco). */
function plato(claro, tinte) {
  const s = new THREE.Scene(), caja = (w, h, x, y, z, i, c = '#ffffff') => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(i), side: THREE.DoubleSide })); m.position.set(x, y, z); m.lookAt(0, 0, 0); s.add(m) }
  s.background = new THREE.Color(claro ? '#c9ccd2' : '#1c1e23')
  caja(6, 3.4, 0, 6, 1, claro ? 5 : 7); caja(2.2, 6, -6, 1.4, 2.5, claro ? 4 : 8); caja(1.1, 6, 6, 1, 1.5, claro ? 3.4 : 6.5); caja(5, 1.2, 1, 2.2, -6, 5, tinte); caja(12, 12, 0, -5, 0, claro ? 0.75 : 0.06)
  return s
}
/** Un solo motor 3D para todos los productos del vídeo: el navegador aguanta unos pocos a la vez, y así cada textura se carga una vez. */
let motor = null
const platos = new Map()
function motor3d() {
  if (!motor || motor.getContext().isContextLost()) { motor = new THREE.WebGLRenderer({ canvas: document.createElement('canvas'), alpha: true, antialias: true, powerPreference: 'low-power' }); motor.setPixelRatio(1); motor.setScissorTest(true); motor.toneMapping = THREE.NeutralToneMapping; platos.clear() }
  return motor
}
function luces(re, claro, tinte) {
  const k = claro + tinte; if (!platos.has(k)) { const pm = new THREE.PMREMGenerator(re); platos.set(k, pm.fromScene(plato(claro, tinte), 0.03).texture) }
  return platos.get(k)
}
const memoria = {}
const falla = (mal, u) => () => mal(Error(`No se puede leer el modelo ${decodeURIComponent(u)}: tiene que ser un .glb o un .stl`))
/** Las piezas para imprimir (.stl) vienen sin color y tumbadas. */
const cargaStl = (u) => new Promise((ok, mal) => new STLLoader().load(u, (g) => { const m = new THREE.Mesh(toCreasedNormals(g, 0.6), new THREE.MeshStandardMaterial({ name: 'todo', color: '#d6d8dc', roughness: 0.52, metalness: 0.04 })), s = new THREE.Group(); m.rotation.x = -Math.PI / 2; s.add(m); ok({ scene: s }) }, undefined, falla(mal, u)))
const carga = (u) => (memoria[u] ??= /\.stl(\?|$)/i.test(u) ? cargaStl(u) : new Promise((ok, mal) => { const l = new GLTFLoader(), d = new DRACOLoader(); d.setDecoderPath('/node_modules/three/examples/jsm/libs/draco/gltf/'); l.setDRACOLoader(d); l.setMeshoptDecoder(MeshoptDecoder); l.load(u, ok, undefined, falla(mal, u)) }))
/** Los colores de un modelo: los que trae dentro, por su nombre, o los que se pidan: {material: '#color'} (`todo`, el modelo entero). */
async function vestidor({ parser }, g, pedidos) {
  const nombres = (parser?.json.extensions?.KHR_materials_variants?.variants || []).map((v) => v.name), mallas = [], hechos = {}, k = (p) => JSON.stringify(p ?? null)
  g.traverse((o) => o.isMesh && mallas.push([o, o.material]))
  const suyos = [...new Set(mallas.map(([, m]) => m.name).filter(Boolean))]
  for (const p of pedidos) {
    if (hechos[k(p)]) continue
    if (typeof p === 'string') {
      const i = nombres.findIndex((n) => n.toLowerCase() === p.toLowerCase())
      if (i < 0) throw Error(`El modelo no trae el color «${p}». ${nombres.length ? 'Trae: ' + nombres.join(', ') : 'No trae ninguno: escribe {"todo": "#color"}'}`)
      hechos[k(p)] = await Promise.all(mallas.map(([o, m]) => { const x = o.userData.gltfExtensions?.KHR_materials_variants?.mappings?.find((q) => q.variants.includes(i)); return x ? parser.getDependency('material', x.material) : m }))
    } else if (p) {
      const no = Object.keys(p).filter((n) => n !== 'todo' && !suyos.includes(n)); if (no.length) throw Error(`El modelo no tiene el material «${no[0]}». Tiene: ${suyos.join(', ') || 'ninguno con nombre: usa "todo"'}`)
      hechos[k(p)] = mallas.map(([, m]) => { const c = p[m.name] ?? p.todo; if (!c) return m; const n = m.clone(); n.color = new THREE.Color(c); return n })
    } else hechos[k(p)] = mallas.map(([, m]) => m)
  }
  return (p) => mallas.forEach(([o], i) => { o.material = hechos[k(p)][i] })
}
/** Entre las paradas de una cámara. */
function parada(ps, t, claves) {
  let a = { ...ps[0] }
  for (const p of ps.slice(1)) { const k = curva.suave5((t - p.en) / (p.mueve ?? 0.9)); if (k <= 0) break; const b = {}; for (const c of claves) b[c] = Array.isArray(p[c] ?? a[c]) ? (p[c] ?? a[c]).map((v, i) => mezcla(a[c][i], v, k)) : mezcla(a[c], p[c] ?? a[c], k); a = b }
  return a
}
const sombraSuelo = () => { const c = document.createElement('canvas'); c.width = c.height = 256; const g = c.getContext('2d'), r = g.createRadialGradient(128, 128, 0, 128, 128, 128); r.addColorStop(0, 'rgba(0,0,0,.85)'); r.addColorStop(0.35, 'rgba(0,0,0,.42)'); r.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = r; g.fillRect(0, 0, 256, 256); return new THREE.CanvasTexture(c) }

/** Una etiqueta unida por una raya a un punto. En vertical sale hacia arriba o hacia abajo; en horizontal, hacia un lado. */
function lapa(p, ctx) {
  const q = crea('lapa', `<i></i><s></s><div class="tj"><b class="tx">${rico(p.t)}</b>${p.sub ? `<small class="tx">${rico(p.sub)}</small>` : ''}</div>`), [i, s, b] = q.children; let w, h, lado
  return { n: q, en(X, Y, W, H, k, op, ext = 0) {
    w ??= b.offsetWidth; h ??= b.offsetHeight; lado ??= p.lado || (ctx.movil ? (Y < H / 2 ? 'arriba' : 'abajo') : X < W / 2 ? 'izq' : 'der')
    const L = p.largo ?? 100, v = lado === 'arriba' || lado === 'abajo', g = lado === 'arriba' || lado === 'izq' ? -1 : 1
    q.style.transform = `translate(${pon(X, 1)}px,${pon(Y, 1)}px)`; q.style.opacity = op; i.style.transform = `translate(-50%,-50%) scale(${pon(k, 3)})`
    s.style.cssText = v ? `width:4px;height:${L}px;left:-2px;top:${g < 0 ? -L : 0}px;transform-origin:50% ${g < 0 ? 100 : 0}%;transform:scaleY(${pon(lim(k), 3)})` : `height:4px;width:${L}px;top:-2px;left:${g < 0 ? -L : 0}px;transform-origin:${g < 0 ? 100 : 0}% 50%;transform:scaleX(${pon(lim(k), 3)})`
    const x = v ? lim(-w / 2, 16 - X - ext, W + ext - 16 - w - X) : g < 0 ? -L - w : L, y = v ? (g < 0 ? -L - h : L) : -h / 2
    b.style.transform = `translate(${pon(x, 1)}px,${pon(y, 1)}px) scale(${pon(0.7 + 0.3 * k, 3)})`; b.style.transformOrigin = `${pon(-x, 0)}px ${v ? (g < 0 ? h : 0) : h / 2}px`
  } }
}
const moneda = (v, e, ctx) => { if (typeof v !== 'number') return limpio(v); const m = e.moneda ?? '€', n = cifra(v, Number.isInteger(v) ? 0 : 2, ctx.idioma); return m === '€' && ctx.idioma !== 'en' ? `${n}<span class="un">€</span>` : `<span class="un">${limpio(m)}</span>${n}` }

export default {
  /** Un modelo 3D (.glb) en un plató: gira, la cámara se acerca y se señalan partes. */
  async producto3d(e, ctx) {
    const { W, H } = ctx, R = e.enPlano || e.pos === undefined ? { x: 0, y: 0, w: W, h: H } : ctx.hueco(e), n = crea('p3d'), c = document.createElement('canvas'), f = e.calidad ?? 0.72, V = ctx.vars(e), claro = luz(V['--fondo']) > 0.5
    n.style.cssText = `left:${R.x}px;top:${R.y}px;width:${R.w}px;height:${R.h}px`; c.style.cssText = `width:${R.w}px;height:${R.h}px`; n.append(c)
    const s = new THREE.Scene(), lapiz = c.getContext('2d'), pw = (c.width = Math.round(R.w * f)), ph = (c.height = Math.round(R.h * f))
    const cam = new THREE.PerspectiveCamera(24, R.w / R.h, 0.05, 60), gltf = await carga(e.modelo), g = gltf.scene.clone(true), caja = new THREE.Box3().setFromObject(g), T = caja.getSize(new THREE.Vector3()), C = caja.getCenter(new THREE.Vector3()), k = 2 / Math.max(T.x, T.y, T.z), eje = new THREE.Group()
    g.position.copy(C).multiplyScalar(-1); eje.add(g); eje.scale.setScalar(k); const raiz = new THREE.Group(); raiz.add(eje); s.add(raiz); if (e.tumba) eje.rotation.set(...e.tumba.map((x) => (x * Math.PI) / 180))
    const clave = new THREE.DirectionalLight('#ffffff', claro ? 1.6 : 2.2); clave.position.set(-3, 5, 4); s.add(clave); const borde = new THREE.DirectionalLight(V['--acento'], claro ? 0.6 : 2); borde.position.set(4, 2, -4); s.add(borde)
    const su = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map: sombraSuelo(), transparent: true, depthWrite: false, opacity: claro ? 0.62 : 0.9 })); su.rotation.x = -Math.PI / 2; const an = Math.hypot(T.x, T.z) * k; su.scale.set(an * 1.5, an * 1.15, 1); su.position.y = (-T.y * k) / 2 - 0.02; if (e.suelo !== false) s.add(su)
    const base = { gira: e.gira ?? -28, sube: e.sube ?? 12, zoom: e.zoom ?? 1, mira: e.mira3d || [0, 0, 0], en: 0 }, ps = [base, ...(e.pasos || [])], vel = e.vel ?? (e.pasos ? 4 : 26)
    // Para que quepa entero en su hueco (de 0 a 1: izquierda, arriba, derecha, abajo), gire como gire. Visto desde arriba, su fondo también
    // ocupa a lo alto: manda la cámara más alta del plano
    const radio = Math.hypot(T.x, T.z) * k * 0.5, al = T.y * k * 0.5, tan = Math.tan((12 * Math.PI) / 180), alturas = ps.map((p) => { const b = (Math.abs(p.sube ?? base.sube) * Math.PI) / 180; return [al * Math.cos(b) + radio * Math.sin(b), radio * Math.cos(b) - al * Math.sin(b), p.zoom ?? base.zoom] })
    const pie = Math.min(0.9, ctx.zona.abajo / H + 0.03); let hueco, dx, alto, lejos
    const coloca = (x0, y0, x1, y1) => {
      hueco = [x0, y0, x1, y1]; dx = 0.5 - (x0 + x1) / 2; alto = e.alto ?? 0.5 - (y0 + y1) / 2
      lejos = Math.max((radio / (tan * cam.aspect * (x1 - x0))) * 1.12 + radio * 0.35, ...alturas.map(([m, z]) => (m / (tan * (y1 - y0)) + z) * 1.06))
    }
    coloca(...({ arriba: [0, 0.37, 1, pie], abajo: [0, 0.1, 1, 0.61], izquierda: [0.46, 0, 0.96, 1], derecha: [0.04, 0, 0.54, 1] }[e.deja] ?? (ctx.movil ? [0, -0.03, 1, 0.97] : [0, 0, 1, 1])))
    // Los colores cambian con una cortina que recorre el producto mientras gira
    const ropa = [{ en: -9, v: e.variante }, ...(e.pasos || []).filter((p) => p.variante !== undefined).map((p) => ({ en: p.en + Math.max(0, (p.mueve ?? 0.9) - 0.65) / 2, v: p.variante }))], viste = await vestidor(gltf, g, ropa.map((x) => x.v)), ancho = Math.hypot(T.x, T.y, T.z) * k * 0.5
    const dibuja = (t) => {
      const i = Math.max(0, ropa.findLastIndex((x) => x.en <= t)), q = i ? lim((t - ropa[i].en) / 0.65) : 1, re = motor3d(), lz = re.domElement
      if (lz.width < pw || lz.height < ph) re.setSize(Math.max(lz.width, pw), Math.max(lz.height, ph), false)
      re.setViewport(0, 0, pw, ph); re.setScissor(0, 0, pw, ph); re.toneMappingExposure = e.luz ?? (claro ? 0.98 : 1.05); s.environment = luces(re, claro, V['--acento'])
      re.autoClear = true; re.clippingPlanes = []; viste(ropa[i].v)
      if (q >= 1) re.render(s, cam)
      else {
        const n = new THREE.Vector3(1, 0.22, 0).normalize().applyQuaternion(cam.quaternion), x = mezcla(-ancho, ancho, curva.vaiven(q)) + n.dot(raiz.position)
        re.clippingPlanes = [new THREE.Plane(n.clone().negate(), x)]; re.render(s, cam)
        re.autoClear = false; viste(ropa[i - 1].v); re.clippingPlanes = [new THREE.Plane(n, -x)]; re.render(s, cam)
      }
      lapiz.clearRect(0, 0, pw, ph); lapiz.drawImage(lz, 0, lz.height - ph, pw, ph, 0, 0, pw, ph)
      return i + pon(q, 3)
    }
    const camara = (t) => {
      const x = parada(ps, t, ['gira', 'sube', 'zoom', 'mira']), en = e.ya ? 1 : ctx.entra(t, 0, 0.6), a = ((x.gira + vel * t + (1 - Math.min(1, en)) * -110) * Math.PI) / 180, b = (x.sube * Math.PI) / 180, d = lejos / x.zoom
      raiz.position.y = (e.flota ? Math.sin(t * 1.6) * 0.035 + 0.12 : 0) + (1 - en) * -0.25; raiz.rotation.y = a
      const m = new THREE.Vector3(...x.mira).applyAxisAngle(new THREE.Vector3(0, 1, 0), a); cam.position.set(0, Math.sin(b) * d, Math.cos(b) * d).add(m); cam.lookAt(m); cam.setViewOffset(R.w, R.h, R.w * dx, R.h * alto, R.w, R.h); cam.updateMatrixWorld()
      return en
    }
    // Los puntos van de -1 a 1 en cada eje de la caja del modelo: [derecha, arriba, delante]
    const lapas = (e.puntos || []).map((p) => { const q = lapa(p, ctx); n.append(q.n); const [x, y, z] = p.donde || [0, 0, 1]; return { q, p, v: new THREE.Vector3((x * T.x) / 2, (y * T.y) / 2, (z * T.z) / 2) } })
    return {
      n, d: lapas[0]?.q.n.lastChild, fondo: true, texto: !!lapas.length,
      /** La letra ya tiene su sitio: el producto se queda con el que deja libre. `letra`, sus cajas; `sub`, dónde empiezan los subtítulos (de 0 a 1).
       *  Si no le deja ni para verse, dice cuánto le falta a lo alto, para que se encoja ella. */
      aparta(letra, sub, sea) {
        let [x0, y0, x1, y1] = hueco; const g = 0.025, en = (i, a, b) => letra.filter((c) => (c[i] + c[i + 2]) / 2 > a && (c[i] + c[i + 2]) / 2 < b)
        let l = { arriba: () => en(1, 0, 0.6), abajo: () => en(1, 0.4, 1), izquierda: () => en(0, 0, 0.6), derecha: () => en(0, 0.4, 1) }[e.deja]?.() ?? []
        if (e.deja === undefined && letra.length && e.alto === undefined && (e.enPlano || e.pos === undefined)) { // sin decirle nada, se aparta de donde esté la letra
          l = letra; const U = [0, 1, 2, 3].map((i) => Math[i < 2 ? 'min' : 'max'](...l.map((c) => c[i]))), medio = (U[0] + U[2]) / 2, cabe = pie - U[3] > U[1] - 0.1 // si está en el centro, donde más sitio quede
          if (!ctx.movil && U[2] < 0.6 && medio < 0.42) [x0, x1] = [U[2] + g, 0.96]
          else if (!ctx.movil && U[0] > 0.4 && medio > 0.58) [x0, x1] = [0.04, U[0] - g]
          else { const [de, a] = [true, false].map((z) => l.filter((c) => { const y = (c[1] + c[3]) / 2; return (y > 0.38 && y < 0.62 ? cabe : y < 0.5) === z })); y0 = de.length ? Math.max(...de.map((c) => c[3])) + g / 2 : 0.1; y1 = a.length ? Math.min(...a.map((c) => c[1])) - g / 2 : pie }
          if (!e.pasos && base.zoom > 1) base.zoom = alturas[0][2] = 1 // de cerca volvería a meterse debajo
        }
        if (l.length && e.deja === 'arriba') y0 = Math.max(...l.map((c) => c[3])) + g / 2
        if (l.length && e.deja === 'abajo') y1 = Math.min(...l.map((c) => c[1])) - g / 2
        if (l.length && e.deja === 'izquierda') x0 = Math.max(...l.map((c) => c[2])) + g
        if (l.length && e.deja === 'derecha') x1 = Math.min(...l.map((c) => c[0])) - g
        const falta = l.length && y1 - y0 < 1 ? 0.28 - (Math.min(y1, sub ? sub - g : 1) - y0) : 0
        if (falta > 0 && !sea) return falta
        if (x1 - x0 > 0.2 && y1 - y0 > 0.2) coloca(x0, y0, x1, y1)
        // Los subtítulos no le tapan los pies, salvo que la cámara esté cerca a propósito
        const suelo = 0.5 - alto + Math.max(...alturas.filter(([, , z]) => z < 1.2).map(([m, q, z]) => m / (tan * (lejos / z - q)) / 2), -1)
        if (sub && e.alto === undefined && suelo > sub - 0.01 && sub - g - Math.max(y0, 0.1) > 0.2) coloca(x0, Math.max(y0, 0.1), x1, sub - g)
      },
      /** Si se sale de la pantalla casi todo el rato. De cerca vale para señalar algo (`puntos`) o mirar una parte (`mira3d`): si no, parece un fallo. */
      cortado() {
        if (e.puntos?.length || e.mira3d || e.pasos?.some((p) => p.mira)) return false
        const vs = [], q = new THREE.Vector3(); g.traverse((o) => { const p = o.isMesh && o.geometry.attributes.position; if (p) for (let i = 0; i < p.count; i += Math.ceil(p.count / 200)) vs.push([o, p, i]) })
        return [0.2, 0.35, 0.5, 0.65, 0.8, 0.95].filter((r) => {
          camara(r * e.dura); raiz.updateMatrixWorld(true); let lados = 0, alto_ = 0
          for (const [o, p, i] of vs) { q.fromBufferAttribute(p, i).applyMatrix4(o.matrixWorld).project(cam); lados += Math.abs(q.x) > 1; alto_ += Math.abs(q.y) > 1 }
          return lados > vs.length * 0.03 || alto_ > vs.length * 0.15
        }).length > 3
      },
      pinta(t) {
        const fi = ctx.fin(t, { ...e, queda: e.enPlano || e.queda }), en = camara(t), color = dibuja(t)
        c.style.opacity = Math.min(fi, lim(en * 2.5))
        for (const { q, p, v } of lapas) { // las etiquetas siguen al punto del modelo
          const w = eje.localToWorld(v.clone()).project(cam), kk = ctx.entra(t - (p.en ?? 0.6)), sal = p.hasta !== undefined ? 1 - rampa(t, p.hasta - 0.2, p.hasta) : 1
          q.en(((w.x + 1) / 2) * R.w, ((1 - w.y) / 2) * R.h, R.w, R.h, kk, Math.min(lim(kk * 2), sal, fi), -40)
        }
        return pon(t, 3) + pon(fi) + color
      },
    }
  },
  /** El producto como en un escaparate: recortado, con su sombra, un barrido de luz y su nombre. */
  vitrina(e, ctx) {
    const { W, H } = ctx, R = ctx.hueco(e), n = crea('vitrina'), d = crea('dentro'), m = ctx.medio(e, { entero: true }), luzN = crea('luz_'), som = crea('som_'), tx = crea('txs', `${e.sobre ? `<div class="antetitulo tx">${rico(e.sobre)}</div>` : ''}${e.titulo ? `<div class="cuerpo tt"><div class="linea">${rico(e.titulo)}</div></div>` : ''}${e.sub ? `<div class="sub_ tx">${rico(e.sub)}</div>` : ''}`), hor = W > H && (e.titulo || e.sub)
    n.style.cssText = `left:0;top:0;width:${W}px;height:${H}px`; const co = crea('cosa_'); co.append(som, m.n, luzN); d.append(co); n.append(d); if (tx.children.length) n.append(tx); let ws = []
    return {
      n, d: tx, texto: tx.children.length > 0, fondo: true, espera: m.espera,
      listo() {
        const an = hor ? W * 0.44 : W * (e.ancho_foto ?? 0.8), al = hor ? H * 0.74 : H * (e.titulo ? 0.44 : 0.58), a = Math.min(an, (al * m.w) / m.h), b = (a * m.h) / m.w, cx = hor ? W * 0.72 : W / 2, cy = hor ? H * 0.5 : e.titulo ? R.y + H * 0.3 + b * 0.18 : H * 0.44
        co.style.cssText = `left:${cx - a / 2}px;top:${cy - b / 2}px;width:${a}px;height:${b}px`; som.style.cssText = `left:4%;top:${b * 0.94}px;width:${a * 0.92}px;height:${a * 0.13}px`; if (!m.clip) { luzN.style.maskImage = luzN.style.webkitMaskImage = `url("${e.imagen}")` } else luzN.remove()
        if (tx.children.length) { tx.style.cssText = hor ? `left:${R.x}px;width:${W * 0.44 - R.x}px;top:0;height:${H}px;justify-content:center;text-align:left;align-items:flex-start;font-size:44px` : `left:${R.x}px;width:${R.w}px;top:${R.y}px;font-size:44px;text-align:center;align-items:center`; const cu = tx.querySelector('.cuerpo'); if (cu) { cu.style.width = '100%'; ajusta(cu, hor ? W * 0.44 - R.x : R.w, H * 0.22, e.tam ?? (hor ? 120 : 132), 44); ws = parte(cu) } }
      },
      pinta(t) {
        const f = ctx.fin(t, { ...e, queda: e.enPlano || e.queda }), k = e.ya ? 1 : ctx.entra(t, 0, 0.75), z = 1 + 0.05 * lim(t / e.dura), y = Math.sin(t * 1.5) * 9 * (e.flota === false ? 0 : 1), b = curva.suave(rampa(t, 0.45, 1.5))
        co.style.transform = `translateY(${pon((1 - k) * 170 + y, 1)}px) scale(${pon((0.86 + 0.14 * k) * z, 4)}) rotate(${pon((e.giro ?? 0) + (1 - k) * 6, 2)}deg)`; co.style.opacity = Math.min(f, lim(k * 2.4)); som.style.transform = `translateY(${pon(-y, 1)}px) scaleX(${pon(1 - y / 130, 3)})`; som.style.opacity = pon(0.85 - y / 60)
        luzN.style.backgroundPosition = `${pon(150 - b * 200, 1)}% 0`; tx.style.opacity = f; const r = ws.length ? revela(ws, t, ctx, { retraso: 0.15, ya: e.ya }) : ''; for (const x of tx.querySelectorAll('.antetitulo, .sub_')) x.style.opacity = rampa(t, 0.4, 0.75)
        return pon(k, 3) + pon(y, 1) + pon(z, 4) + pon(b, 3) + pon(f) + r + m.pinta(t, e.en)
      },
    }
  },
  /** Las ventajas en una rejilla de tarjetas, como en una presentación. */
  async bento(e, ctx) {
    const { n, d, w, h } = ctx.caja(e, 'bento', { pos: 'centro' }), cs = e.celdas, col = e.columnas ?? (ctx.movil ? 2 : 4), esp = [], vivos = []; d.style.gridTemplateColumns = `repeat(${col}, 1fr)`; d.style.gridAutoRows = pon(Math.min((h - 60) / Math.max(2, Math.ceil(cs.reduce((s, x) => s + (x.w ?? 1) * (x.h ?? 1), 0) / col)), w / col * 1.12) - 20, 0) + 'px'
    for (const [i, x] of cs.entries()) {
      const q = crea('celda tj' + (x.tono ? ' tono tono-' + x.tono : '') + (x.imagen || x.clip ? ' conf' : '')); q.style.gridColumn = `span ${Math.min(col, x.w ?? 1)}`; q.style.gridRow = `span ${x.h ?? 1}`
      if (x.imagen || x.clip) { const m = ctx.medio(x, { entero: x.entera }); esp.push(m.espera); q.append(m.n); vivos.push([m, i]) }
      const p = crea('cu_'); if (x.icono) p.append(await ctx.icono(x.icono)); if (x.dato !== undefined) p.append(crea('dat tt tx', rico(x.dato))); if (x.t) p.append(crea('t_ tx', rico(x.t))); if (x.sub) p.append(crea('s_ tx', rico(x.sub))); if (p.children.length) q.append(p); d.append(q)
    }
    const en = (i) => cs[i].en ?? 0.05 + i * (e.paso ?? Math.min(0.16, (e.dura * 0.4) / cs.length))
    return { n, d, texto: true, espera: Promise.all(esp), listo() { for (const q of d.querySelectorAll('.dat')) { const a = q.parentNode.clientWidth; if (q.scrollWidth > a) q.style.fontSize = pon((a / q.scrollWidth) * parseFloat(getComputedStyle(q).fontSize) * 0.97, 1) + 'px' } for (const q of d.children) { const c = q.querySelector('.cu_'); if (!c) continue; c.style.justifyContent = 'flex-start'; for (let i = 0; i < 9 && c.scrollHeight > c.clientHeight + 4; i++) c.style.fontSize = pon(0.9 ** (i + 1), 3) + 'em'; c.style.justifyContent = '' } }, pinta(t) { const f = ctx.fin(t, e), z = 1 + 0.025 * lim(t / e.dura); d.style.opacity = f; d.style.transform = `scale(${pon(z, 4)})`; return pon(f) + pon(z, 4) + [...d.children].map((q, i) => { const k = e.ya ? 1 : ctx.entra(t - en(i)); q.style.transform = `translateY(${pon((1 - k) * 90, 1)}px) scale(${pon(0.86 + 0.14 * k, 3)})`; q.style.opacity = lim(k * 2.4); return pon(k, 3) }).join() + vivos.map(([m]) => m.pinta(t, e.en)).join() } }
  },
  /** Partes señaladas sobre una foto o un clip: x, y de 0 a 1. */
  detalle(e, ctx) {
    const { n, d, w, h } = ctx.caja(e, 'detalle', { pos: 'centro' }), m = ctx.medio(e, { entero: !!(e.recorta || e.entera) }), ps = e.puntos; d.append(m.n); const qs = ps.map((p) => { const q = lapa(p, ctx); d.append(q.n); return q }); let an, al
    const en = (i) => ps[i].en ?? 0.45 + i * (e.paso ?? Math.min(0.9, (e.dura * 0.6) / ps.length))
    return {
      n, d, fondo: true, espera: m.espera,
      listo() { an = Math.min(w, (h * 0.96 * m.w) / m.h); al = (an * m.h) / m.w; d.style.cssText = `position:relative;width:${an}px;height:${al}px`; m.n.style.cssText = `position:absolute;inset:0;border-radius:${e.recorta || e.entera ? 0 : 'var(--pz-r)'}` },
      pinta(t) { const f = ctx.aparece(d, e, t, { desde: 0.92, sube: 50 }); return f + m.pinta(t, e.en) + qs.map((q, i) => { const k = ctx.entra(t - en(i)); q.en(ps[i].x * an, ps[i].y * al, an, al, k, lim(k * 2), (w - an) / 2); return pon(k, 3) }).join() } }
  },
  /** Un precio: el de antes tachado y el de ahora de golpe. */
  precio(e, ctx) {
    let desde = 1.9 // cae desde más grande, pero sin salirse de la pantalla
    const { n, d, w } = ctx.caja(e, 'precio', { pos: 'centro' }), a = e.antes !== undefined ? crea('antes_ tt', `<span class="tx">${moneda(e.antes, e, ctx)}</span><i></i>`) : null, b = crea('ahora_ tt cifra', moneda(e.ahora ?? e.valor, e, ctx)), en = a ? 0.55 : 0.05
    if (e.texto) d.append(crea('que', rico(e.texto))); if (a) d.append(a); d.append(b); if (e.nota) d.append(crea('nota_ tx', rico(e.nota)))
    return { n, d, texto: true, listo() { b.style.fontSize = '100px'; b.style.fontSize = Math.floor(Math.min(e.tam ?? 360, (w * 92) / b.offsetWidth)) + 'px'; desde = lim((ctx.W * 0.96) / Math.max(1, b.offsetWidth), 1.12, 1.9) }, pinta(t) { const f = ctx.fin(t, e), k = ctx.entra(t - en), r = a ? curva.suave(rampa(t, 0.28, 0.5)) : 0; d.style.opacity = f; if (a) { a.style.opacity = ctx.entra(t) > 0 ? 1 - 0.45 * r : 0; a.style.transform = `scale(${pon(1 - 0.12 * r, 3)})`; a.lastChild.style.transform = `rotate(-7deg) scaleX(${pon(r, 3)})` } b.style.transform = `scale(${pon(mezcla(desde, 1, lim(k, 0, 1.2)), 3)})`; b.style.opacity = lim(k * 3); const no = d.querySelector('.nota_'); if (no) no.style.opacity = rampa(t, en + 0.3, en + 0.55); return pon(f) + pon(k, 3) + pon(r, 3) + (no?.style.opacity ?? '') } }
  },
  /** Antes y después con una cortina que corre (o uno al lado del otro). */
  antes_despues(e, ctx) {
    const { n, d, w, h } = ctx.caja(e, 'ad', { pos: 'centro' }), en = ctx.idioma === 'en', a = ctx.medio(e.antes), b = ctx.medio(e.despues), ra = crea('et_ a_ tx', limpio(e.texto_antes ?? (en ? 'Before' : 'Antes'))), rb = crea('et_ b_ tx', limpio(e.texto_despues ?? (en ? 'After' : 'Después'))), mano = crea('mano_', '<i></i><b>‹ ›</b>'), lado = e.modo === 'lado', pasos = e.pasos || [{ en: 0, x: 1 }, { en: 0.5, x: 0.12, mueve: 1.1 }, { en: 1.8, x: 0.5, mueve: 0.8 }]
    d.append(a.n, b.n, ra, rb); if (!lado) d.append(mano)
    return {
      n, d, fondo: true, espera: Promise.all([a.espera, b.espera]),
      listo() { const an = w, al = Math.min(h * 0.94, e.alto ?? (an * a.h) / a.w); d.style.cssText = `position:relative;width:${an}px;height:${al}px;border-radius:var(--pz-r);overflow:hidden`; for (const m of [a, b]) m.n.style.cssText = `position:absolute;inset:0;${lado ? (ctx.movil && al > an ? 'height:50%' : 'width:50%') : ''}`; if (lado) { if (ctx.movil && al > an) { b.n.style.top = '50%'; rb.style.top = 'calc(50% + .8em)'; rb.style.right = 'auto'; rb.style.left = '.8em' } else b.n.style.left = '50%' } },
      pinta(t) { const f = ctx.aparece(d, e, t, { desde: 0.92, sube: 40 }); let r = ''; if (!lado) { const x = parada(pasos.map((p) => ({ mueve: 0.9, ...p })), t, ['x']).x; b.n.style.clipPath = `inset(0 0 0 ${pon(x * 100, 2)}%)`; mano.style.left = pon(x * 100, 2) + '%'; ra.style.opacity = lim((x - 0.12) * 8); rb.style.opacity = lim((0.88 - x) * 8); r = pon(x, 4) } else { const k = ctx.entra(t - 0.25); b.n.style.opacity = rb.style.opacity = lim(k * 2); r = pon(k) } return f + r + a.pinta(t, e.en) + b.pinta(t, e.en) },
    }
  },
  /** El mismo producto en varios colores o versiones, uno detrás de otro. */
  variantes(e, ctx) {
    const { n, d, w, h } = ctx.caja(e, 'varian', { pos: 'centro' }), xs = e.opciones, ms = xs.map((x) => ctx.medio(x, { entero: x.entera ?? true })), z = crea('zona_'), p = crea('fila pts'), t_ = crea('nom_ tt'); for (const m of ms) z.append(m.n); xs.forEach((x) => { const q = crea('pt_'); if (x.color) q.style.background = x.color; p.append(q) }); d.append(z, t_, p); const cada = e.paso ?? e.dura / xs.length; let ult = -1
    return { n, d, texto: true, espera: Promise.all(ms.map((m) => m.espera)), listo() { const al = Math.min(h * 0.72, w * 1.05); z.style.cssText = `position:relative;width:${w}px;height:${al}px`; for (const m of ms) m.n.style.cssText = 'position:absolute;inset:0;overflow:visible' }, pinta(t) { const f = ctx.aparece(d, e, t, { desde: 0.95 }), i = Math.min(xs.length - 1, Math.floor(t / cada)), l = t - i * cada, k = i ? ctx.entra(l) : 1; ms.forEach((m, j) => { const v = j === i ? 1 : j === i - 1 ? 1 - lim(l / 0.16) : 0; m.n.style.opacity = j === i ? lim(k * 2.5) : v; m.n.style.transform = j === i ? `translateX(${pon((1 - k) * 34, 1)}%) scale(${pon(0.9 + 0.1 * k + 0.03 * lim(l / cada), 4)})` : `translateX(${pon(-(1 - v) * 34, 1)}%)` }); if (ult !== i) { ult = i; t_.innerHTML = `<span class="tx">${rico(xs[i].t || '')}</span>`; [...p.children].forEach((q, j) => q.classList.toggle('si', j === i)) } return f + i + pon(k, 3) + pon(l) + ms.map((m) => m.pinta(t, e.en)).join() } }
  },
  /** Ficha técnica: cada línea, un dato grande. */
  especificaciones(e, ctx) {
    const { n, d } = ctx.caja(e, 'espec', { pos: 'centro', alinea: ctx.movil ? 'centro' : 'izq', ancho: ctx.movil ? 860 : 1200 }); d.innerHTML = (e.titulo ? `<div class="titulo_">${rico(e.titulo)}</div>` : '') + e.filas.map(([k, v]) => `<div class="f_"><span class="k tx">${rico(k)}</span><b class="v tx">${rico(v)}</b><i></i></div>`).join(''); const fs = [...d.querySelectorAll('.f_')], en = (i) => 0.12 + i * (e.paso ?? Math.min(0.3, (e.dura * 0.5) / fs.length))
    return { n, d, texto: true, pinta(t) { const f = ctx.fin(t, e); d.style.opacity = f; return pon(f) + fs.map((q, i) => { const k = ctx.entra(t - en(i)), r = curva.sale5((t - en(i)) / 0.6); q.lastChild.style.transform = `scaleX(${pon(r, 3)})`; q.children[0].style.opacity = q.children[1].style.opacity = lim(k * 2); q.children[1].style.transform = `translateX(${pon((1 - k) * 60, 1)}px)`; return pon(k, 3) + pon(r) }).join() } }
  },
}
void llano; void svg
