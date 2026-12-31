// Mapas: un globo de verdad con relieve, fronteras, rutas que se dibujan y una cámara que vuela de un sitio a otro.
// Datos: Natural Earth (dominio público). De cerca parece un mapa plano; de lejos se ve la Tierra.
import { geoArea, geoBounds, geoCentroid, geoDistance, geoGraticule10, geoInterpolate, geoMercator, geoOrthographic, geoPath } from 'd3-geo'
import { feature, mesh } from 'topojson-client'
import { crea, curva, foto, lienzo, lim, llano, mezcla, papel, pon, rampa, rico } from '../nucleo.js'
import { mezclaHex, luz } from './fondos.js'

const RAD = Math.PI / 180, memoria = {}
const una = (k, f) => (memoria[k] ??= f())
const json = (u) => una(u, () => fetch(u).then((r) => r.json()))
const llana = (s) => String(s).normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().trim()

/** Los países partidos en islas, cada una con su centro y su tamaño: así solo se dibuja lo que se ve. */
const mundo = (fino) => una('mundo' + fino, async () => {
  const w = await json(`/node_modules/world-atlas/countries-${fino}.json`), fs = feature(w, w.objects.countries).features
  const trozo = (g, id) => { if (g.type === 'Polygon' && geoArea(g) > 6.3) g = { ...g, coordinates: g.coordinates.map((a) => [...a].reverse()) } // del revés sería el mundo menos esa isla
    const c = geoCentroid(g); let r = 0; for (const p of g.type === 'Polygon' ? g.coordinates[0] : g.coordinates) r = Math.max(r, geoDistance(c, p)); return { g, id, c, r } }
  return {
    paises: new Map(fs.map((f) => [+f.id, f])),
    tierras: fs.flatMap((f) => (f.geometry.type === 'Polygon' ? [f.geometry.coordinates] : f.geometry.coordinates).map((c) => trozo({ type: 'Polygon', coordinates: c }, +f.id))),
    bordes: mesh(w, w.objects.countries, (a, b) => a !== b).coordinates.map((c) => trozo({ type: 'LineString', coordinates: c })),
  }
})
/** El relieve proyectado: un sombreador que deshace la proyección en cada píxel. */
class Relieve {
  constructor(w, h, imagen, color) {
    this.n = lienzo(w, h)
    const g = (this.g = this.n.getContext('webgl2', { premultipliedAlpha: false, preserveDrawingBuffer: true, antialias: false })), pr = (this.pr = g.createProgram())
    for (const [t, s] of [[g.VERTEX_SHADER, '#version 300 es\nin vec2 p;void main(){gl_Position=vec4(p,0.,1.);}'], [g.FRAGMENT_SHADER, `#version 300 es
precision highp float;uniform sampler2D tex;uniform vec2 res,cen,rot;uniform float esc,plana;uniform float color;out vec4 o;const float PI=3.14159265;
void main(){vec2 q=vec2(gl_FragCoord.x-cen.x,(gl_FragCoord.y-(res.y-cen.y)))/esc;float lon,lat;
if(plana>.5){lon=rot.x+q.x;lat=2.*atan(exp(q.y))-PI/2.;}
else{float r2=dot(q,q);if(r2>=1.){o=vec4(0.);return;}float c=sqrt(1.-r2);lat=asin(clamp(c*sin(rot.y)+q.y*cos(rot.y),-1.,1.));lon=rot.x+atan(q.x,c*cos(rot.y)-q.y*sin(rot.y));}
vec2 uv=vec2(fract(lon/(2.*PI)+.5),.5-lat/PI);float lod=log2(max(1.,${color ? '6144' : '8192'}./(2.*PI*esc)));vec4 t=textureLod(tex,uv,lod);o=color>.5?vec4(t.rgb,1.):vec4(vec3(t.r),1.);}`]]) {
      const x = g.createShader(t); g.shaderSource(x, s); g.compileShader(x); if (!g.getShaderParameter(x, g.COMPILE_STATUS)) throw Error(g.getShaderInfoLog(x)); g.attachShader(pr, x)
    }
    g.linkProgram(pr); g.useProgram(pr); g.bindBuffer(g.ARRAY_BUFFER, g.createBuffer()); g.bufferData(g.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), g.STATIC_DRAW)
    const l = g.getAttribLocation(pr, 'p'); g.enableVertexAttribArray(l); g.vertexAttribPointer(l, 2, g.FLOAT, false, 0, 0)
    g.bindTexture(g.TEXTURE_2D, g.createTexture()); g.pixelStorei(g.UNPACK_ALIGNMENT, 1)
    color ? g.texImage2D(g.TEXTURE_2D, 0, g.RGB8, g.RGB, g.UNSIGNED_BYTE, imagen) : g.texImage2D(g.TEXTURE_2D, 0, g.R8, g.RED, g.UNSIGNED_BYTE, imagen)
    g.generateMipmap(g.TEXTURE_2D); for (const [a, b] of [[g.TEXTURE_MIN_FILTER, g.LINEAR_MIPMAP_LINEAR], [g.TEXTURE_MAG_FILTER, g.LINEAR], [g.TEXTURE_WRAP_S, g.REPEAT], [g.TEXTURE_WRAP_T, g.CLAMP_TO_EDGE]]) g.texParameteri(g.TEXTURE_2D, a, b)
    this.u = Object.fromEntries(['res', 'cen', 'rot', 'esc', 'plana', 'color'].map((k) => [k, g.getUniformLocation(pr, k)])); this.color = color
  }
  pinta(lon, lat, esc, cx, cy, k, plana) {
    const { g, u, n } = this; g.viewport(0, 0, n.width, n.height); g.uniform2f(u.res, n.width, n.height); g.uniform2f(u.cen, cx * k, cy * k); g.uniform2f(u.rot, lon * RAD, lat * RAD); g.uniform1f(u.esc, esc * k); g.uniform1f(u.plana, plana ? 1 : 0); g.uniform1f(u.color, this.color ? 1 : 0)
    g.drawArrays(g.TRIANGLES, 0, 3); return n
  }
}

/** De lo que escriba quien monta («Sevilla», «ES», [lon, lat]) a coordenadas. */
async function sitio(x) {
  if (Array.isArray(x)) return x
  if (x?.lon !== undefined) return [x.lon, x.lat]
  const cs = await json('/editor/banco/mapas/ciudades.json'), k = llana(x), c = cs.find((q) => q.slice(0, 3).some((n) => n && llana(n) === k)) || cs.find((q) => q.slice(0, 3).some((n) => n && llana(n).startsWith(k)))
  if (!c) throw Error(`No sé dónde está «${x}»: pon sus coordenadas, [longitud, latitud]`)
  return [c[4], c[5]]
}
const COLORES = { // [mar, tierra, frontera, país resaltado]
  papel: (V) => [mezclaHex(V['--c-papel'], '#7fa3a6', 0.42), mezclaHex(V['--c-papel'], '#fffaf0', 0.3), '#4a3f33', V['--c-acento']],
  noche: (V) => [mezclaHex(V['--c-negro'], '#000000', 0.25), mezclaHex(V['--c-negro'], V['--c-tinta'], 0.17), mezclaHex(V['--c-negro'], V['--c-tinta'], 0.42), V['--c-acento']],
  claro: () => ['#dfe5ea', '#ffffff', '#b8c2cc', null],
  fisico: () => ['#3f7fb5', '#8aa06a', '#ffffff', null],
  tinta: (V) => [V['--c-papel'], mezclaHex(V['--c-papel'], '#000000', 0.09), '#26211b', V['--c-acento']],
}

export default {
  async mapa(e, ctx) {
    const { W, H } = ctx, V = ctx.vars(e), tema = e.tema || V['--mapa'] || 'noche', R = e.enPlano ? { x: 0, y: 0, w: W, h: H } : ctx.hueco(e), n = crea('mapa tema-' + tema), c = lienzo(R.w, R.h), g = c.getContext('2d'), capa = crea('capa')
    if (!COLORES[tema]) throw Error(`No existe el tema de mapa «${tema}». Hay: ${Object.keys(COLORES).join(', ')}`)
    n.style.cssText = `left:${R.x}px;top:${R.y}px;width:${R.w}px;height:${R.h}px;overflow:hidden` + (e.enPlano ? '' : ';border-radius:' + 'calc(40px * .75)'); n.append(c, capa)
    let [mar, tierra, borde, sobre] = COLORES[tema](V); mar = V['--mapa-mar'] || mar; tierra = V['--mapa-tierra'] || tierra; borde = V['--mapa-borde'] || borde; sobre ||= V['--acento']
    const iso = await json('/editor/banco/mapas/paises.json'), nombres = new Intl.DisplayNames([ctx.idioma], { type: 'region' })
    const idDe = (x) => { const k = String(x).toUpperCase(); if (iso[k]) return iso[k]; const z = Object.keys(iso).find((q) => ['es', 'en', ctx.idioma].some((l) => llana(new Intl.DisplayNames([l], { type: 'region' }).of(q)) === llana(x))); if (!z) throw Error(`No conozco el país «${x}»: usa su código de dos letras (ES, FR…)`); return iso[z] }
    const nombreDe = (id) => nombres.of(Object.keys(iso).find((k) => iso[k] === id))

    // Qué hay que enseñar
    const paises = (e.paises || []).map((p) => (typeof p === 'object' ? p : { pais: p })).map((p, i) => ({ en: 0.25 + i * 0.18, ...p, id: idDe(p.pais) }))
    const puntos = await Promise.all((e.puntos || []).map(async (p, i) => { const o = typeof p === 'object' && !Array.isArray(p) ? p : { lugar: p, t: Array.isArray(p) ? '' : p }; return { en: 0.5 + i * 0.35, ...o, t: o.t ?? (typeof o.lugar === 'string' ? o.lugar : ''), ll: await sitio(o.lugar ?? o) } }))
    const rutas = await Promise.all((e.rutas || []).map(async (r, i) => {
      const ps = await Promise.all([r.de, ...(r.por || []), r.a].filter((x) => x !== undefined).map(sitio)), pts = []
      // Curva por todos los puntos, sobre la esfera
      const v = ps.map(([a, b]) => [Math.cos(b * RAD) * Math.cos(a * RAD), Math.cos(b * RAD) * Math.sin(a * RAD), Math.sin(b * RAD)])
      if (ps.length === 2) { const q = geoInterpolate(ps[0], ps[1]); for (let k = 0; k <= 90; k++) pts.push(q(k / 90)) }
      else for (let s = 0; s < v.length - 1; s++) for (let k = s ? 1 : 0; k <= 40; k++) {
        const [a, b, d, f] = [v[Math.max(0, s - 1)], v[s], v[s + 1], v[Math.min(v.length - 1, s + 2)]], x = k / 40
        const p = [0, 1, 2].map((j) => 0.5 * (2 * b[j] + (d[j] - a[j]) * x + (2 * a[j] - 5 * b[j] + 4 * d[j] - f[j]) * x * x + (3 * b[j] - a[j] - 3 * d[j] + f[j]) * x ** 3)), l = Math.hypot(...p)
        pts.push([Math.atan2(p[1], p[0]) / RAD, Math.asin(p[2] / l) / RAD])
      }
      const largo = [0]; for (let k = 1; k < pts.length; k++) largo.push(largo[k - 1] + geoDistance(pts[k - 1], pts[k]))
      return { en: 0.5 + i * 0.9, dura: Math.max(0.8, Math.min(3, e.dura * 0.5)), ...r, pts, largo }
    }))
    const base = await mundo('50m')
    // La cámara: cada vista es un centro y cuántos grados se ven a lo ancho
    const encuadra = (geos, aire = 0.72) => {
      const j = { type: 'GeometryCollection', geometries: geos }, ce = geos.length === 1 && geos[0].type === 'Point' ? geos[0].coordinates : geoCentroid({ type: 'MultiPoint', coordinates: geos.flatMap((x) => { const b = geoBounds(x); return b[0][0] <= b[1][0] ? [[b[0][0], b[0][1]], [b[1][0], b[1][1]], [b[0][0], b[1][1]], [b[1][0], b[0][1]]] : [geoCentroid(x)] }) })
      let c = ce, b = [[-9, -9], [9, 9]]
      for (let i = 0; i < 4; i++) { // se va centrando en lo que se ve
        const pr = geoOrthographic().rotate([-c[0], -c[1]]).scale(1000).translate([0, 0]).clipAngle(89), q = geoPath(pr).bounds(j)
        if (!isFinite(q[0][0])) break
        b = q; const m = pr.invert([(b[0][0] + b[1][0]) / 2, (b[0][1] + b[1][1]) / 2]); if (m && isFinite(m[0]) && i < 3) c = m
      }
      const [[x0, y0], [x1, y1]] = b; ce.splice(0, 2, ...c)
      const s = Math.min((R.w * aire) / Math.max(12, x1 - x0), (R.h * aire * 0.72) / Math.max(12, y1 - y0)) * 1000
      return { ce, s: Math.min(s, R.w * 26) }
    }
    const mayor = (id) => { const t = base.tierras.filter((x) => x.id === id).sort((a, b) => b.r - a.r); if (!t.length) throw Error(`El país «${id}» no sale en el mapa`); return t.filter((x) => x.r > t[0].r * 0.22 && geoDistance(x.c, t[0].c) < t[0].r * 2.6).map((x) => x.g) }
    const escalaDe = (gr) => (gr >= 170 ? R.w * 0.42 : R.w / 2 / Math.sin((gr / 2) * RAD))
    const vista = async (x) => {
      if (x === 'mundo') return { ce: [e.gira ?? 10, 22], s: Math.min(R.w, R.h) * 0.44 }
      if (x?.centro) return { ce: await sitio(x.centro), s: escalaDe(x.ancho ?? 20) }
      if (x?.ancho && x.lugar) return { ce: await sitio(x.lugar), s: escalaDe(x.ancho) }
      if (Array.isArray(x) && x.length === 3 && x.every((y) => typeof y === 'number')) return { ce: x.slice(0, 2), s: escalaDe(x[2]) }
      const l = Array.isArray(x) && typeof x[0] !== 'number' ? x : [x], gs = []
      for (const y of l) { let id; if (typeof y === 'string') try { id = idDe(y) } catch {} if (id) gs.push(...mayor(id)); else gs.push({ type: 'Point', coordinates: await sitio(y) }) }
      const v = encuadra(gs); if (gs.every((q) => q.type === 'Point') && gs.length === 1) v.s = escalaDe(12); return v
    }
    const todo = [...paises.flatMap((p) => mayor(p.id)), ...puntos.map((p) => ({ type: 'Point', coordinates: p.ll })), ...rutas.map((r) => ({ type: 'LineString', coordinates: r.pts }))]
    const auto = todo.length ? encuadra(todo) : await vista('mundo'), pasos = []
    if (e.camara) { if (e.vista !== undefined) pasos.push(await vista(e.vista)); for (const x of e.camara) pasos.push({ en: x.en ?? 0, mueve: x.mueve ?? 1.6, ...(await vista(x.vista ?? x)) }) }
    else { const hasta = e.hasta !== undefined ? await vista(e.hasta) : auto; pasos.push(e.vista !== undefined ? await vista(e.vista) : { ce: [hasta.ce[0] - 24, hasta.ce[1] * 0.6], s: Math.min(R.w, R.h) * 0.44 }); pasos.push({ en: e.vuela ?? 0.15, mueve: e.mueve ?? 1.9, ...hasta }) }
    pasos[0].en = -9
    const fino = Math.max(...pasos.map((p) => p.s)) > R.w * 2.4 ? await mundo('10m') : base
    const [im, imC] = await Promise.all([foto('/editor/banco/mapas/relieve.webp'), tema === 'fisico' ? foto('/editor/banco/mapas/color.webp') : null])
    const reK = 0.5, re = new Relieve(R.w * reK, R.h * reK, imC || im, !!imC)
    const fibra = tema === 'papel' || tema === 'tinta' ? await foto(papel({ color: '#ffffff', fibra: 0.9, mancha: 0.9, w: Math.round(R.w / 2), h: Math.round(R.h / 2), semilla: 11 })) : null
    const reticula = geoGraticule10(), fuerza = e.relieve ?? +(V['--mapa-relieve'] ?? { papel: 0.75, noche: 0.5, claro: 0.25, tinta: 0.6, fisico: 1 }[tema]), anillos = tema === 'papel' || tema === 'tinta', conBordes = e.fronteras !== false

    // Letreros y vehículos, en HTML: con las letras del estilo y siempre nítidos
    const letreros = []
    for (const p of paises) if (p.nombre !== false && e.nombres !== false) { const q = crea('lugar pais', `<span class="tx">${rico(p.t || nombreDe(p.id))}</span>`), gs = mayor(p.id); capa.append(q); letreros.push({ q, ll: geoCentroid(gs[0]), en: p.en + 0.15, centro: true, r: base.tierras.find((x) => x.g === gs[0]).r }) }
    for (const p of puntos) { const q = crea('lugar ' + (p.tipo || 'punto'), `<i></i><span class="tx">${rico(p.t)}</span>`); capa.append(q); if (p.icono) q.firstChild.append(await ctx.icono(p.icono)); letreros.push({ q, ll: p.ll, en: p.en, p }) }
    const ICONO = { barco: 'sailboat', avion: 'plane', coche: 'car', tren: 'train-front', pie: 'footprints', camion: 'truck', bici: 'bike', cohete: 'rocket' }
    for (const r of rutas) if (r.medio && r.medio !== 'flecha') { r.v = crea('vehiculo'); r.v.append(await ctx.icono(ICONO[r.medio] || r.medio)); capa.append(r.v) }
    // Si un vehículo llega a un sitio, el letrero va debajo: si no, lo taparía
    for (const l of letreros) if (l.p && !l.p.lado) l.baja = rutas.some((r) => r.v && geoDistance(r.pts.at(-1), l.ll) < 0.02)
    const plana = e.plana, cx = R.w / 2, cy = e.enPlano && H > W ? R.h * 0.44 : R.h * 0.48

    const camara = (t) => {
      let a = pasos[0]
      for (const p of pasos.slice(1)) {
        const k = curva.suave5((t - p.en) / p.mueve); if (k <= 0) break
        const d = geoDistance(a.ce, p.ce), salto = lim(d / Math.max(0.05, (R.w / Math.min(a.s, p.s)) * 1.1) - 0.4, 0, 1.6) // si está lejos, se aleja por el camino
        a = { ce: k >= 1 ? p.ce : geoInterpolate(a.ce, p.ce)(k), s: Math.exp(mezcla(Math.log(a.s), Math.log(p.s), k) - Math.sin(Math.PI * k) * salto * 0.75) }
      }
      const sig = rutas.find((r) => r.sigue && t >= r.en && t < r.en + r.dura + 1.3) // va con el barco y, al llegar, vuelve a su sitio
      if (sig) { const q = cabeza(sig, curva.suave(lim((t - sig.en) / sig.dura))), k = curva.suave(rampa(t, sig.en, sig.en + 0.8)) * (1 - curva.suave(rampa(t, sig.en + sig.dura, sig.en + sig.dura + 1.3))); a = { ...a, ce: geoInterpolate(a.ce, q.ll)(k) } }
      const der = (e.deriva ?? 1) * t; return { ce: [a.ce[0] + (der * 0.8 * R.w * 0.42) / a.s, a.ce[1]], s: a.s * (1 + 0.006 * der) }
    }
    const cabeza = (r, k) => { const l = r.largo.at(-1) * k; let i = r.largo.findIndex((x) => x >= l); if (i < 1) i = 1; const q = (l - r.largo[i - 1]) / (r.largo[i] - r.largo[i - 1] || 1), a = r.pts[i - 1], b = r.pts[i]; return { i, ll: geoInterpolate(a, b)(q) } }
    const plano_ = (cam, ver) => (plana ? geoMercator().rotate([-cam.ce[0], 0]).translate([cx, cy + (geoMercator().scale(cam.s).translate([0, 0])([0, cam.ce[1]])[1]) * -1]) : geoOrthographic().rotate([-cam.ce[0], -cam.ce[1]]).clipAngle(ver).translate([cx, cy])).scale(cam.s)
    // De qué lado del punto va un letrero: donde quepa entero y no lo tape otra pieza. El mapa se mueve, así que se mira el plano entero para
    // que cambie lo menos posible. Mientras no haya sitio, se esconde: medio letrero asomando por debajo de una tarjeta parece un fallo
    const lados = (l) => { // [[desde qué segundo, a la izquierda, escondido], …]
      const q = l.centro ? l.q : l.q.lastChild, an = q.offsetWidth, al = q.offsetHeight, la = l.p?.lado, medio = l.centro || l.p.tipo === 'etiqueta', bajo = l.baja || la === 'abajo' || la === 'arriba', fijo = medio || bajo || la, cosas = ctx.tapan(e), xs = [], r = []
      const caja = (x, y, iz) => (medio ? [x - an / 2, y - al / 2] : bajo ? [x + lim(-an / 2, 24 - x, R.w - 24 - an - x), y + (la === 'arriba' ? -112 : 52)] : [iz ? x - 34 - an : x + 34, y - 30])
      const tapado = ([t, x, y], iz) => { const [a, b] = caja(x, y, iz); return cosas.some(({ e: o, c }) => e.en + t > o.en - 0.05 && e.en + t < o.en + o.dura + 0.05 && R.x + a < c[2] && R.x + a + an > c[0] && R.y + b < c[3] && R.y + b + al > c[1]) }
      const dentro = ([, x], iz) => (fijo ? iz === (la === 'izq') : iz ? x > an + 50 : x < R.w - an - 50)
      for (let t = l.en; t < e.dura + 0.1; t += 0.1) xs.push([t, ...(plano_(camara(t), 90)(l.ll) ?? [cx, cy])])
      for (let i = 0; i < xs.length;) {
        const hasta = (iz) => { let j = i; while (j < xs.length && dentro(xs[j], iz) && !tapado(xs[j], iz)) j++; return j }, a = hasta(false), b = hasta(true), antes = r.at(-1), nada = Math.max(a, b) === i
        const no = nada && [false, true].some((z) => dentro(xs[i], z) && tapado(xs[i], z)), iz = fijo ? la === 'izq' : a !== b ? b > a : no && antes ? antes[1] : xs[i][1] > R.w * 0.6
        if (!antes || antes[1] !== iz || antes[2] !== no) r.push([xs[antes?.[2] ? i : Math.max(0, i - 1)][0], iz, no])
        i = Math.max(a, b, i + 1)
      }
      return r.filter((x, i) => !i || x[2] || !r[i - 1][2] || (r[i + 1]?.[0] ?? e.dura) - x[0] > 0.6) // lo que asoma un instante, ni se enseña
    }

    const pinta = (t) => {
      const cam = camara(t), f = ctx.fin(t, { ...e, queda: e.enPlano || e.queda }), esfera = !plana, s = cam.s, ver = plana ? 180 : Math.min(90, (Math.asin(Math.min(1, Math.hypot(R.w, R.h) * 0.62 / s)) / RAD) * 1.04)
      const pr = plano_(cam, ver < 90 ? ver : 90).precision(s > 3000 ? 0.7 : 0.4).clipExtent([[-60, -60], [R.w + 60, R.h + 60]])
      const ra = ver * RAD, ve = (x) => plana || geoDistance(x.c, cam.ce) < ra + x.r, D = s > R.w * 2.4 ? fino : base
      const via = (xs) => { const p = new Path2D(), q = geoPath(pr, p); for (const x of xs) q(x.g ?? x); return p }
      g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = 1; g.globalCompositeOperation = 'source-over'; g.lineJoin = g.lineCap = 'round'; g.clearRect(0, 0, R.w, R.h)
      const seVe = esfera && s < Math.hypot(Math.max(cx, R.w - cx), Math.max(cy, R.h - cy))
      if (seVe) { // el espacio alrededor
        const fo = V['--fondo'], q = g.createRadialGradient(cx, cy, s * 0.9, cx, cy, s * 1.55); g.fillStyle = fo; g.fillRect(0, 0, R.w, R.h); const cl = luz(fo) > 0.5
        q.addColorStop(0, cl ? 'rgba(60,40,20,.42)' : mezclaHex(mar, sobre, 0.35) + 'cc'); q.addColorStop(0.35, cl ? 'rgba(60,40,20,.12)' : mezclaHex(mar, sobre, 0.3) + '33'); q.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = q; g.fillRect(0, 0, R.w, R.h)
        g.save(); g.beginPath(); g.arc(cx, cy, s, 0, 7); g.clip()
      }
      g.fillStyle = mar; g.fillRect(0, 0, R.w, R.h)
      const ts = D.tierras.filter(ve), T = via(ts), esc = R.w / 1080
      if (imC) { g.drawImage(re.pinta(cam.ce[0], cam.ce[1], s, cx, cy, reK, plana), 0, 0, R.w, R.h) }
      else {
        if (anillos) for (const [w, a] of [[58, 0.10], [40, 0.13], [24, 0.18]]) { g.strokeStyle = `rgba(50,70,75,${a})`; g.lineWidth = w * esc; g.stroke(T); g.strokeStyle = mar; g.lineWidth = (w - 4) * esc; g.stroke(T) }
        g.strokeStyle = tema === 'noche' ? mezclaHex(mar, borde, 0.55) : 'rgba(255,255,255,.12)'; g.lineWidth = 1.2 * esc; g.globalAlpha = 0.35; const G = new Path2D(); geoPath(pr, G)(reticula); g.stroke(G); g.globalAlpha = 1
        g.fillStyle = g.strokeStyle = tierra; g.lineWidth = 1; g.fill(T); g.stroke(T)
      }
      // Países resaltados
      for (const p of paises) {
        const k = curva.suave((t - p.en) / 0.5) * (p.hasta !== undefined ? 1 - curva.suave((t - p.hasta) / 0.4) : 1); if (k <= 0) continue
        const P = via(ts.filter((x) => x.id === p.id)), col = p.color ? ctx.color(p.color) : sobre
        g.globalAlpha = k * (imC ? 0.62 : tema === 'noche' ? 0.88 : 0.9); g.fillStyle = col; if (tema === 'noche') { g.shadowColor = col; g.shadowBlur = 40 * k * esc } g.fill(P); g.shadowBlur = 0; g.globalAlpha = 1; p.P = P; p.k = k; p.col = col
      }
      if (fuerza && !imC) { g.save(); g.clip(T); g.globalCompositeOperation = tema === 'noche' ? 'overlay' : 'multiply'; g.globalAlpha = fuerza; g.filter = tema === 'noche' ? 'contrast(1.5)' : 'contrast(1.5) brightness(1.22)'; g.drawImage(re.pinta(cam.ce[0], cam.ce[1], s, cx, cy, reK, plana), 0, 0, R.w, R.h); g.restore(); g.filter = 'none' }
      if (conBordes) { g.strokeStyle = borde; g.globalAlpha = tema === 'papel' ? 0.42 : 0.6; g.lineWidth = (s > R.w * 1.2 ? 2.4 : 1.3) * esc; g.setLineDash(tema === 'papel' ? [10 * esc, 7 * esc] : []); g.stroke(via(D.bordes.filter(ve))); g.setLineDash([]) }
      if (!imC) { g.strokeStyle = borde; g.globalAlpha = tema === 'noche' ? 0.75 : 0.85; g.lineWidth = (s > R.w * 1.2 ? 3 : 1.6) * esc; g.stroke(T) }
      for (const p of paises) if (p.k > 0 && p.P) { g.globalAlpha = p.k; g.strokeStyle = tema === 'noche' ? mezclaHex(p.col, '#ffffff', 0.5) : mezclaHex(p.col, '#000000', 0.45); g.lineWidth = 4 * esc; g.stroke(p.P) }
      g.globalAlpha = 1
      if (fibra) { g.globalCompositeOperation = 'multiply'; g.globalAlpha = 0.85; g.drawImage(fibra, 0, 0, R.w, R.h); g.globalAlpha = 1; g.globalCompositeOperation = 'source-over' }
      if (seVe) { const q = g.createRadialGradient(cx - s * 0.35, cy - s * 0.4, s * 0.2, cx, cy, s); q.addColorStop(0, 'rgba(255,255,255,.12)'); q.addColorStop(0.6, 'rgba(0,0,0,0)'); q.addColorStop(1, 'rgba(0,0,0,.42)'); g.fillStyle = q; g.fillRect(0, 0, R.w, R.h); g.restore() }
      // Rutas
      for (const r of rutas) {
        const k = curva.suave((t - r.en) / r.dura); if (k <= 0) { if (r.v) r.v.style.opacity = 0; continue }
        const h = cabeza(r, k), xs = [...r.pts.slice(0, h.i), h.ll].map((p) => (geoDistance(p, cam.ce) < Math.PI / 2 || plana ? pr(p) : null)), col = r.color ? ctx.color(r.color) : tema === 'papel' ? V['--c-acento2'] : V['--acento'], g0 = (r.grosor ?? 11) * esc
        g.beginPath(); let pen = false; for (const p of xs) { if (!p) { pen = false; continue } pen ? g.lineTo(...p) : g.moveTo(...p); pen = true }
        if (!r.discontinua) { g.strokeStyle = tema === 'noche' ? 'rgba(0,0,0,.5)' : 'rgba(255,255,255,.75)'; g.lineWidth = g0 + 8 * esc; g.stroke() }
        g.strokeStyle = col; g.lineWidth = g0; if (r.discontinua) g.setLineDash([1, g0 * 2.1]); if (tema === 'noche') { g.shadowColor = col; g.shadowBlur = 22 * esc } g.stroke(); g.setLineDash([]); g.shadowBlur = 0
        const p = xs.at(-1), an = xs.at(-4) || xs.at(-2) || p
        if (p && an) {
          const a = Math.atan2(p[1] - an[1], p[0] - an[0])
          if (r.medio === 'flecha') { g.save(); g.translate(...p); g.rotate(a); g.fillStyle = col; g.beginPath(); g.moveTo(g0 * 2.6, 0); g.lineTo(-g0 * 0.6, g0 * 2); g.lineTo(-g0 * 0.6, -g0 * 2); g.fill(); g.restore() }
          else if (!r.v) { g.fillStyle = col; g.beginPath(); g.arc(...p, g0 * 1.25, 0, 7); g.fill() }
          if (r.v) { r.v.style.opacity = lim((t - r.en) * 8); r.v.style.transform = `translate(${pon(p[0], 1)}px,${pon(p[1], 1)}px) translate(-50%,-50%) ${r.medio === 'avion' ? `rotate(${pon(a / RAD + 45, 1)}deg)` : p[0] < an[0] - 0.01 ? 'scaleX(-1)' : ''} rotate(${r.medio === 'barco' ? pon(Math.sin(t * 5) * 4, 1) : 0}deg)`; r.v.style.color = col }
        } else if (r.v) r.v.style.opacity = 0
      }
      for (const l of letreros) {
        const v = plana || geoDistance(l.ll, cam.ce) < Math.min(ra, Math.PI / 2 - 0.12), p = v ? pr(l.ll) : null, k = l.centro ? curva.sale((t - l.en) / 0.4) : ctx.entra(t - l.en); l.q.style.opacity = p ? lim(k * 3) : 0
        if (!p) continue
        l.lados ??= lados(l); const [, iz, no] = l.lados.findLast((x) => x[0] <= t + 0.01) || l.lados[0], cambia = no ? 0 : Math.min(1, ...l.lados.slice(1).map((x) => Math.abs(t - x[0]) / 0.12)), la = l.p?.lado
        if (l.centro) { l.ancho ??= l.q.offsetWidth; const sitio_ = lim((l.r * 1.5 * s) / l.ancho - 1, 0, 0.25) * 4; l.q.style.opacity = lim(k * 3) * sitio_ * cambia } // si no cabe en el país, no se pone
        if (l.centro) l.q.style.transform = `translate(${pon(p[0], 1)}px,${pon(p[1], 1)}px) translate(-50%,-50%) scale(${pon(0.8 + 0.2 * k, 3)})`
        else if (l.p.tipo === 'etiqueta') { l.q.lastChild.style.opacity = pon(cambia); l.q.style.transform = `translate(${pon(p[0], 1)}px,${pon(p[1], 1)}px)`; l.q.lastChild.style.transform = 'translate(-50%,-50%)' }
        else { l.q.lastChild.style.opacity = pon(cambia); l.q.classList.toggle('izq', iz); if (l.baja || la === 'abajo' || la === 'arriba') { l.q.classList.add(la === 'arriba' ? 'arr' : 'aba'); l.ancho ??= l.q.lastChild.offsetWidth; l.q.lastChild.style.marginLeft = pon(lim(-l.ancho / 2, 24 - p[0], R.w - 24 - l.ancho - p[0]), 1) + 'px' } l.q.style.transform = `translate(${pon(p[0], 1)}px,${pon(p[1], 1)}px)`; l.q.firstChild.style.transform = `scale(${pon(k, 3)})`; l.q.lastChild.style.transform = `translateX(${pon((1 - lim(k)) * (iz ? 24 : -24), 1)}px)` }
      }
      n.style.opacity = f
      return pon(t, 3) + pon(f)
    }
    return { n, d: capa, fondo: true, cubre: true, pinta, luz: { noche: 0.05, fisico: 0.3 }[tema] ?? 0.8 }
  },
}
void llano
