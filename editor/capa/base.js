// El vídeo dentro de la página: de dónde salen los fotogramas y cómo se recorta a la persona.
import { lienzo } from './nucleo.js'
const pad = (i) => String(i).padStart(5, '0')

/** Al renderizar: fotogramas sueltos que ya están sacados del vídeo. */
export class Cuadros {
  mapa = {}
  async trae(i, que) {
    await Promise.all(que.map(async (q) => {
      if (this.mapa[q]?.i === i) return
      let r
      for (let k = 0; k < 6; k++) { // en Windows, el antivirus puede tenerlo cogido un momento
        r = await fetch(`/_f/${q}/${pad(i)}.jpg`)
        if (r.status !== 503) break
        await new Promise((ya) => setTimeout(ya, 50 << k))
      }
      if (!r.ok && q !== 'mascara') throw Error(`Falta el fotograma ${i} (${q})`) // mejor parar que un hueco en el vídeo. Sin silueta sí se puede: es que no hay nadie
      this.mapa[q]?.im?.close()
      this.mapa[q] = r.ok ? { i, im: await createImageBitmap(await r.blob()) } : null
    }))
  }
  dibuja(g, q, x, y, w, h) { const m = this.mapa[q]; if (!m) return false; g.drawImage(m.im, x, y, w, h); return true }
}
/** En la vista previa: un solo vídeo con las capas una debajo de otra, así no se pueden desincronizar. */
export class Pila {
  constructor(video, capas, insertos = []) {
    Object.assign(this, { video, capas, insertos })
    // Los clips que van dentro de una pieza son vídeos aparte que siguen al principal
    this.otros = Object.fromEntries(insertos.map((x) => { const v = document.createElement('video'); Object.assign(v, { src: x.url, muted: true, preload: 'auto', playsInline: true }); v.addEventListener('seeked', () => this.alBuscar?.()); return ['x' + x.k, v] }))
  }
  sincroniza(t, i) {
    for (const x of this.insertos) {
      const v = this.otros['x' + x.k], ve = i >= x.f0 && i < x.f0 + x.nf, l = t - x.f0 / 30
      if (!ve) { if (!v.paused) v.pause(); continue }
      const anda = !this.video.paused
      if (Math.abs(v.currentTime - l) > (anda ? 0.15 : 0.02) && !v.seeking) v.currentTime = Math.max(0, l)
      if (anda && v.paused) v.play().catch(() => {}); else if (!anda && !v.paused) v.pause()
    }
  }
  dibuja(g, q, x, y, w, h) {
    if (this.otros[q]) { const v = this.otros[q]; if (v.readyState < 2) return false; g.drawImage(v, x, y, w, h); return true }
    const k = this.capas.indexOf(q), v = this.video
    if (k < 0 || !v.videoWidth) return false
    const alto = v.videoHeight / this.capas.length
    g.drawImage(v, 0, k * alto, v.videoWidth, alto, x, y, w, h)
    return true
  }
}

const VERT = '#version 300 es\nin vec2 p;out vec2 uv;void main(){uv=vec2(p.x*.5+.5,.5-p.y*.5);gl_Position=vec4(p,0.,1.);}'
/** Un lienzo WebGL que pinta un sombreador a pantalla completa con texturas. */
let comun // los fondos comparten un contexto gráfico y copian el resultado: el navegador tira los más viejos a partir de 16
export class Sombra {
  constructor(w, h, frag, { propio = false } = {}) {
    this.n = lienzo(w, h); this.propio = propio
    const ops = { premultipliedAlpha: true, preserveDrawingBuffer: true, antialias: false }
    if (!propio && (!comun || comun.g.isContextLost())) { const c = lienzo(w, h); comun = { c, g: c.getContext('webgl2', ops), hechos: new Map() } }
    const g = (this.g = propio ? this.n.getContext('webgl2', ops) : comun.g)
    this.c = propio ? this.n : comun.c
    const ya = !propio && comun.hechos.get(frag)
    if (ya) { this.pr = ya.pr; this.u = ya.u; this.tex = {}; return }
    const pr = (this.pr = g.createProgram())
    for (const [t, s] of [[g.VERTEX_SHADER, VERT], [g.FRAGMENT_SHADER, '#version 300 es\nprecision highp float;in vec2 uv;out vec4 o;\n' + frag]]) {
      const x = g.createShader(t)
      g.shaderSource(x, s); g.compileShader(x)
      if (!g.getShaderParameter(x, g.COMPILE_STATUS)) throw Error(g.getShaderInfoLog(x))
      g.attachShader(pr, x)
    }
    g.linkProgram(pr); g.useProgram(pr)
    g.bindBuffer(g.ARRAY_BUFFER, g.createBuffer()); g.bufferData(g.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), g.STATIC_DRAW)
    const l = g.getAttribLocation(pr, 'p'); g.enableVertexAttribArray(l); g.vertexAttribPointer(l, 2, g.FLOAT, false, 0, 0)
    this.tex = {}; this.u = {}
    if (!propio) comun.hechos.set(frag, this)
  }
  pinta(texturas, valores = {}) {
    const g = this.g, { width: w, height: h } = this.n
    if (!this.propio) { if (this.c.width !== w || this.c.height !== h) { this.c.width = w; this.c.height = h } g.useProgram(this.pr) }
    g.viewport(0, 0, w, h); g.clearColor(0, 0, 0, 0); g.clear(g.COLOR_BUFFER_BIT)
    let k = 0
    for (const [n, im] of Object.entries(texturas)) {
      g.activeTexture(g.TEXTURE0 + k)
      if (!this.tex[n]) { this.tex[n] = g.createTexture(); g.bindTexture(g.TEXTURE_2D, this.tex[n]); for (const [a, b] of [[g.TEXTURE_MIN_FILTER, g.LINEAR], [g.TEXTURE_MAG_FILTER, g.LINEAR], [g.TEXTURE_WRAP_S, g.CLAMP_TO_EDGE], [g.TEXTURE_WRAP_T, g.CLAMP_TO_EDGE]]) g.texParameteri(g.TEXTURE_2D, a, b) }
      g.bindTexture(g.TEXTURE_2D, this.tex[n]); g.texImage2D(g.TEXTURE_2D, 0, g.RGBA, g.RGBA, g.UNSIGNED_BYTE, im)
      g.uniform1i(this.donde(n), k++)
    }
    for (const [n, v] of Object.entries(valores)) { const d = this.donde(n); Array.isArray(v) ? g[`uniform${v.length}f`](d, ...v) : g.uniform1f(d, v) }
    g.drawArrays(g.TRIANGLES, 0, 3)
    if (!this.propio) { const d = (this.d ??= this.n.getContext('2d')); d.globalCompositeOperation = 'copy'; d.drawImage(this.c, 0, 0) }
  }
  donde(n) { return (this.u[n] ??= this.g.getUniformLocation(this.pr, n)) }
}

// Recorta a la persona. En el borde coge el color de un poco más adentro, para no arrastrar el del fondo.
const RECORTE = `uniform sampler2D base,masc;uniform vec2 paso;uniform float borde;uniform vec3 tinte;
void main(){
  float m=texture(masc,uv).r;
  vec2 e=paso*4.;vec2 g=vec2(texture(masc,uv+vec2(e.x,0.)).r-texture(masc,uv-vec2(e.x,0.)).r,texture(masc,uv+vec2(0.,e.y)).r-texture(masc,uv-vec2(0.,e.y)).r);
  float l=length(g);vec3 c=texture(base,uv).rgb;
  if(l>.02)c=mix(texture(base,uv+g/l*paso*7.*(1.-m)).rgb,c,smoothstep(.6,1.,m));
  float a=smoothstep(.1,.9,m);
  vec4 s=vec4(c*a,a);
  if(borde>0.){float b=0.;for(int i=0;i<28;i++){float t=float(i)*.2244;vec2 d=vec2(cos(t),sin(t));b=max(b,texture(masc,uv+d*paso*borde).r);b=max(b,texture(masc,uv+d*paso*borde*.55).r);}b=smoothstep(.35,.6,b);s+=vec4(tinte*b,b)*(1.-s.a);}
  o=s;}`
export class Persona {
  constructor(w, h) { this.s = new Sombra(w, h, RECORTE, { propio: true }); this.n = this.s.n; this.a = lienzo(w, h); this.b = lienzo(w / 2, h / 2) }
  pinta(F, que = 'base', borde = 0, tinte = [1, 1, 1]) {
    const { a, b, n } = this
    if (!F.dibuja(b.getContext('2d'), 'mascara', 0, 0, b.width, b.height) || !F.dibuja(a.getContext('2d'), que, 0, 0, a.width, a.height)) return false
    this.s.pinta({ base: a, masc: b }, { paso: [1 / n.width, 1 / n.height], borde: borde * (n.width / 1080), tinte })
    return true
  }
}
