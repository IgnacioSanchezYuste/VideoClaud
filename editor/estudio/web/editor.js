// La línea de tiempo. montaje.json es la verdad: lo que se toca aquí se escribe ahí, y lo que escribe la IA ahí sale aquí al momento.
import { $, T, L, h, icono, boton, pide, sube, avisa, intenta, estado, seg, n1, dura, elige, campo, galeria, ventana, estiloDe, trabaja } from '/web/comun.js'
import { catalogo, oye, sinIA } from '/web/asistente.js'
import { eligePieza, eligeClip, eligeFigura, eligeSonido, eligeIcono, sube1 } from '/web/elegir.js'

const FPS = 30, YO = Math.random().toString(36).slice(2)
const copia = (x) => structuredClone(x), igual = (a, b) => JSON.stringify(a) === JSON.stringify(b)
const limpia = (t) => String(t ?? '').replace(/[*_\n]+/g, ' ').trim()
const llana = (t) => String(t).toLowerCase().normalize('NFD').replace(/n\u0303/g, 'ñ').replace(/[^\p{L}\p{N}]/gu, '') // como `plana` en Python: para comparar palabras
let CAT = null
const nombrePieza = (tipo) => L(CAT?.piezas?.[tipo]?.nombre) || limpia(tipo).replace(/_/g, ' ')
const PASOS = { fundido: ['Fundido', 'Dissolve'], negro: ['Por negro', 'Through black'], blanco: ['Por blanco', 'Through white'], desenfoque: ['Desenfoque', 'Blur'], latigo: ['Látigo', 'Whip pan'], zoom: ['Zoom', 'Zoom'], golpe: ['Golpe', 'Punch'], empuja: ['Empuja', 'Push'], lamina: ['Lámina', 'Slide'], papel: ['Papel rasgado', 'Torn paper'], brocha: ['Brocha', 'Brush'], tinta: ['Tinta', 'Ink'], circulo: ['Círculo', 'Circle'], bloques: ['Bloques', 'Blocks'], persiana: ['Persiana', 'Blinds'], diagonal: ['Diagonal', 'Diagonal'], glitch: ['Interferencia', 'Glitch'], luz: ['Fuga de luz', 'Light leak'], parpadeo: ['Parpadeo', 'Blink'], carrusel: ['Carrusel', 'Carousel'] }
const nombrePaso = (k) => (PASOS[k] ? T(...PASOS[k]) : nombrePieza(k))

export class Editor {
  constructor(d) {
    Object.assign(this, { id: d.id, d, m: copia(d.montaje), version: d.version, sel: null, px: 52, atras: [], alante: [], vista: null, luz: new Map(), vivo: true, t: 0, anda: false, vel: 1, solapa: 'detalles', notas: copia(d.notas || []), silencio: 0.35 })
    this.hace()
    this.oido = (e) => this.previa(e); addEventListener('message', this.oido)
    this.tecla = (e) => this.teclas(e); addEventListener('keydown', this.tecla)
    catalogo().then((c) => { this.cat = CAT = c; this.trae(); this.pintaLado() })
  }
  cierra() { this.vivo = false; removeEventListener('keydown', this.tecla); removeEventListener('message', this.oido); this.ojo?.disconnect(); this.flota?.remove() }

  // ------------------------------------------------------------ la pantalla
  hace() {
    this.marco = h('iframe', { src: `http://localhost:${estado.puerto}/editor/capa/capa.html#previa`, title: T('Vista previa', 'Preview'), allow: 'autoplay', tabIndex: -1 })
    this.pantalla = h('div.pantalla', this.marco)
    this.escena = h('div.escenario', this.pantalla, (this.pega = h('div.pega', { hidden: true })))
    this.ojo = new ResizeObserver(() => this.encaja()); this.ojo.observe(this.escena)
    this.reloj = h('span.reloj', '0:00,0')
    this.bplay = boton('', () => this.dale(), { ic: 'play', titulo: T('Reproducir (espacio)', 'Play (space)'), clase: 'principal redondo' })
    this.bat = boton('', () => this.deshaz(), { ic: 'deshacer', titulo: T('Deshacer (Ctrl+Z)', 'Undo (Ctrl+Z)'), clase: 'suave' })
    this.bal = boton('', () => this.rehaz(), { ic: 'rehacer', titulo: T('Rehacer (Ctrl+Y)', 'Redo (Ctrl+Y)'), clase: 'suave' })
    this.lupa = h('input', { type: 'range', min: 12, max: 260, value: this.px, title: T('Acercar', 'Zoom'), 'aria-label': T('Acercar la línea de tiempo', 'Zoom the timeline'), oninput: (e) => { this.px = +e.target.value; this.pinta(); this.alaVista(this.t) } })
    this.tubo = h('div.pistas', { onpointerdown: (e) => this.pincha(e), ondblclick: (e) => { const b = e.target.closest('[data-pista]'); if (b?.dataset.pista === 'piezas') this.aTexto() } })
    this.cinta = h('div.cinta', { onwheel: (e) => { if (!e.ctrlKey && !e.metaKey) return; e.preventDefault(); const t = this.enCinta(e); this.lupa.value = this.px = Math.min(260, Math.max(12, this.px * (e.deltaY < 0 ? 1.15 : 0.87))); this.pinta(); this.cinta.scrollLeft = t * this.px - (e.clientX - this.cinta.getBoundingClientRect().left) } }, this.tubo)
    this.nombres = h('div.nombres'); this.info = h('span.info')
    this.solapas = h('div.solapas'); this.dentro = h('div.dentro')
    let zonas = false
    this.nodo = h('div.editor',
      h('div.arriba', h('div.centro', this.escena, h('div.mandos', boton('', () => this.ir(0), { ic: 'inicio', titulo: T('Al principio', 'To start'), clase: 'suave redondo' }), this.bplay, this.reloj, h('span.hueco'),
        h('select', { title: T('Velocidad', 'Speed'), onchange: (e) => this.di('vel', { v: +e.target.value }) }, [0.5, 1, 1.5, 2].map((v) => h('option', { value: v, selected: v === 1 }, `${n1(v)}×`))),
        boton('', () => this.di('zonas', { ve: (zonas = !zonas) }), { ic: 'zona', titulo: T('Ver qué tapan los botones de las redes', 'Show what the app buttons cover'), clase: 'suave' }),
        boton('', () => (document.fullscreenElement ? document.exitFullscreen() : this.escena.requestFullscreen()), { ic: 'maximize', titulo: T('Pantalla completa', 'Full screen'), clase: 'suave' }))),
      h('div.lado', this.solapas, this.dentro)),
      h('div.linea', h('div.barra-linea',
        boton(T('Gráfico', 'Graphic'), () => this.masPieza(), { ic: 'mas', titulo: T('Textos, datos, mapas, pantallas…', 'Text, data, maps, screens…') }), boton(T('Clip', 'Clip'), () => this.masClip(), { ic: 'cine' }), boton(T('Voz', 'Voice'), () => this.masVoz(), { ic: 'micro' }), boton(T('Sonido', 'Sound'), () => this.masSonido(), { ic: 'sonido' }), boton(T('Nota', 'Note'), () => this.masNota(), { ic: 'nota', titulo: T('Déjale una nota a la IA en este punto (N)', 'Leave the AI a note right here (N)') }),
        h('span', { style: { width: '10px' } }), boton('', () => this.corta(), { ic: 'tijeras', titulo: T('Partir por el cursor (S)', 'Split at the cursor (S)') }), boton('', () => this.quita(), { ic: 'basura', titulo: T('Quitar lo marcado (Supr)', 'Delete selection (Del)') }), this.bat, this.bal, h('span.hueco'), this.info, this.lupa),
      h('div.cuerpo-l', this.nombres, this.cinta)))
    this.nodo.ed = this
    this.pintaLado()
  }
  encaja() {
    if (!this.vista) return
    const r = this.escena.getBoundingClientRect(), { W, H } = this.vista.capa, k = Math.min(r.width / W, r.height / H)
    Object.assign(this.pantalla.style, { width: W * k + 'px', height: H * k + 'px' })
  }

  // ------------------------------------------------------------ hablar con la vista previa
  di(que, d = {}) { this.marco.contentWindow?.postMessage({ previa: 1, que, ...d }, '*') }
  previa(e) {
    if (e.source !== this.marco.contentWindow || !e.data?.previa) return
    const m = e.data
    if (m.que === 'lista') { this.puesta = true; this.manda_() }
    else if (m.que === 'preparada') this.cargando(false)
    else if (m.que === 't') this.va(m.t, m.anda)
    else if (m.que === 'mal') { this.cargando(false); avisa(m.error, { mal: true }) }
    else if (m.que === 'tecla') this.teclas({ key: m.key, shiftKey: m.shift, ctrlKey: m.ctrl, target: document.body, preventDefault() {} })
    else if (m.que === 'toca') {
      if (m.i === null) { this.dale(); return }
      if (String(m.i).startsWith('p')) return this.elige({ pista: 'planos', i: +String(m.i).slice(1) })
      const x = this.vista.elementos[+m.i]
      x?.o ? this.elige({ pista: 'piezas', o: x.o }) : avisa(T('Esto lo pone el estilo', 'The style adds this one'))
    } else if (m.que === 'edita') this.aTexto()
    else if (m.que === 'mueve') {
      const x = this.vista.elementos[m.i]
      if (!x?.o) { avisa(T('Esto lo pone el estilo', 'The style adds this one')); return this.manda_() }
      this.sel = { pista: 'piezas', o: x.o }
      this.toca([{ que: 'cambia', ruta: this.ruta(x.o), cambios: { pos: m.pos, ancho: m.ancho, alinea: m.alinea } }], { sel: this.sel })
    }
  }
  /** Un mapa o un 3D tardan un momento en dibujarse: que no parezca que se ha roto */
  cargando(si) { clearTimeout(this.tCarga); if (si) this.tCarga = setTimeout(() => this.pantalla.classList.add('cargando'), 450); else this.pantalla.classList.remove('cargando') }
  /** Le pasa lo que tiene que enseñar */
  manda_() {
    if (!this.puesta || !this.vista) return
    this.cargando(true)
    const c = this.vista.capa, k = Math.min(1, 640 / Math.min(c.W, c.H))
    this.di('prepara', { datos: { ...c, ancho: Math.round(c.W * k), alto: Math.round(c.H * k) }, archivo: this.vista.archivo, t: this.t, anda: false })
    this.di('elige', { i: this.nElegido() })
  }
  ir(t) { this.t = Math.max(0, Math.min((this.vista?.total || 0) - 0.03, t)); this.di('ir', { t: this.t }); this.va(this.t, this.anda) }
  dale() { if (this.anda) return this.di('pausa'); if (this.t >= (this.vista?.total || 0) - 0.12) this.di('ir', { t: 0 }); this.di('play') }
  va(t, anda) {
    this.t = t
    if (anda !== this.anda) { this.anda = anda; this.bplay.replaceChildren(icono(anda ? 'pausa' : 'play')) }
    this.reloj.textContent = `${seg(t)} / ${seg(this.vista?.total || 0)}`
    if (this.aguja) this.aguja.style.transform = `translateX(${t * this.px}px)`
    if (anda) this.alaVista(t)
    if (this.solapa === 'texto') this.marcaPalabra()
  }
  alaVista(t) { const x = t * this.px, c = this.cinta; if (x < c.scrollLeft + 20 || x > c.scrollLeft + c.clientWidth - 60) c.scrollLeft = x - c.clientWidth * 0.3 }

  // ------------------------------------------------------------ traer, guardar, deshacer
  async trae(fina) {
    const turno = (this.turno = (this.turno || 0) + 1)
    clearTimeout(this.luego)
    if (fina) return this.afina(turno)
    this.nodo.classList.add('pensando')
    if (!this.vista) { this.pega.hidden = false; this.pega.replaceChildren(h('div', h('i.latido.anda'), h('p', T('Preparando la vista previa. La primera vez tarda un poco.', 'Getting the preview ready. The first time takes a moment.')))) }
    try {
      const v = await pide(`vista/${this.id}?ya=1`)
      if (turno !== this.turno || !this.vivo) return
      if (v.provisional) this.luego = setTimeout(() => this.trae(true), 1500)  // la música y la silueta de esta versión llegan después, sin parar a nadie
      const cambia = !this.vista || !igual(this.vista.capa, v.capa) || this.vista.archivo !== v.archivo
      this.vista = v; this.pega.hidden = true
      if (this.tira?.de !== v.tira) { const f = new Image(); f.de = v.tira; f.onload = () => this.vivo && this.pinta(); f.src = v.tira; this.tira = f }
      if (!this.ajustado) { this.ajustado = true; this.px = Math.max(14, Math.min(110, ((this.cinta.clientWidth || 900) - 40) / v.total)); this.lupa.value = this.px }
      this.encaja(); if (cambia) this.manda_()
      this.pinta(); if (!this.dentro.contains(document.activeElement) || !/INPUT|TEXTAREA/.test(document.activeElement.tagName)) this.pintaLado()
      this.alTraer?.(v); this.dibuja(turno, true)
    } catch (e) {
      if (turno !== this.turno || !this.vivo) return
      this.pega.hidden = false
      this.pega.replaceChildren(h('div', icono('aviso', 34), h('p', e.message), this.d.versiones.length > 1 && boton(T('Volver a la versión anterior', 'Go back to the previous version'), () => intenta(() => pide('version/' + this.id, { n: this.d.versiones.at(-2).n })), { clase: 'principal' })))
    } finally { if (turno === this.turno && !this.pend) this.nodo.classList.remove('pensando') }
  }
  /** Los planos dibujados asoman en la línea de tiempo. Lo que no está hecho se pinta cuando el ordenador queda libre. */
  async dibuja(turno, ya) {
    clearTimeout(this.pinceles)
    if (!this.vista?.planos.some((p) => p.escena)) return
    if (!ya && (this.anda || document.hidden)) { this.pinceles = setTimeout(() => this.dibuja(turno), 2000); return }
    const r = await pide(`dibujos/${this.id}${ya ? '?ya=1' : ''}`).catch(() => null)
    if (!r || !this.vivo || turno !== this.turno) return
    this.fotos ||= new Map()
    const una = (u) => { if (!this.fotos.has(u)) { const i = new Image(); i.onload = () => { clearTimeout(this.repinta_); this.repinta_ = setTimeout(() => this.vivo && this.pinta(), 60) }; i.src = u; this.fotos.set(u, i) } return this.fotos.get(u) }
    this.dib = Object.fromEntries(Object.entries(r.planos).map(([n, l]) => [n, l.map(([t, u]) => [t, una(u)])]))
    if (r.faltan) this.pinceles = setTimeout(() => this.dibuja(turno), ya ? 2500 : 300)
  }
  async afina(turno) {
    try {
      const v = await pide('vista/' + this.id)
      while (this.anda && this.vivo && turno === this.turno) await new Promise((r) => setTimeout(r, 200))
      if (turno !== this.turno || !this.vivo) return
      this.vista = v; this.manda_(); this.pinta()
    } catch { /* se queda la que hay */ }
  }
  /** Una cosa detrás de otra, aunque el ordenador vaya lento: tres Ctrl+Z seguidos son tres pasos atrás. La última de la cola trae la vista. */
  enCola(f, ir) {
    this.pend = (this.pend || 0) + 1; this.nodo.classList.add('pensando')
    const va = (this.cola = (this.cola || Promise.resolve()).then(f).then(() => { if (this.sel && !this.lee()) this.sel = null; this.flechas(); return true }, (e) => { avisa(e.message, { mal: true }); this.manda_(); return false }))
    return va.then(async (bien) => {
      try { if (this.cola === va && this.vivo) { await this.trae(); this.pintaLado(); if (bien && ir !== undefined) this.ir(ir) } } finally { if (!--this.pend) this.nodo.classList.remove('pensando') }
      return bien
    })
  }
  /** Operaciones de la línea de tiempo: las hace el programa, igual que cuando las pide la IA */
  toca(ops, { sel, ir } = {}) {
    return this.enCola(async () => {
      const antes = copia(this.m), r = await pide('toque/' + this.id, { ops, base: this.version, desde: YO })
      this.m = r.montaje; this.version = r.version
      if (!igual(antes, this.m)) { this.atras.push(antes); this.alante = [] }
      this.sel = sel !== undefined ? sel : r.marca?.pista ? { pista: r.marca.pista, ...(r.marca.o ? { o: r.marca.o } : { i: r.marca.i }) } : r.marca === null ? null : this.sel
    }, ir)
  }
  async pone(m) { const r = await pide('montaje/' + this.id, { montaje: m, base: this.version, desde: YO }); this.m = r.montaje; this.version = r.version }
  guarda(m) { return this.enCola(async () => { const antes = copia(this.m); await this.pone(m); if (!igual(antes, this.m)) { this.atras.push(antes); this.alante = [] } }) }
  vuelve(de, a) {
    if (!this[de].length && !this.pend) return
    return this.enCola(async () => {
      const m = this[de].pop(), era = copia(this.m)
      if (!m) return
      try { await this.pone(m) } catch (e) { this[de].push(m); throw e }
      this[a].push(era)
    })
  }
  flechas() { this.bat.disabled = !this.atras.length; this.bal.disabled = !this.alante.length }
  deshaz() { return this.vuelve('atras', 'alante') }
  rehaz() { return this.vuelve('alante', 'atras') }
  /** La IA (u otra ventana) ha guardado el montaje */
  async llega({ version, quien, cambios, desde }) {
    if (desde === YO || version === this.version) return
    let nuevo = false
    await this.enCola(async () => {
      const d = await pide('video/' + this.id)
      if (!d.montaje) return
      if ((nuevo = !igual(this.m, d.montaje))) { this.atras.push(copia(this.m)); this.alante = [] }
      this.m = copia(d.montaje); this.version = d.version; this.d = d
    })
    if (!nuevo || !this.vivo) return
    const k = (c) => c.pista + (c.o ? c.o.join('.') : c.i), hasta = Date.now() + 2600
    for (const c of cambios) this.luz.set(k(c), hasta)
    this.pinta(); setTimeout(() => this.vivo && this.pinta(), 2700)
    const uno = cambios.find((c) => c.que !== 'quita' && (c.o || c.i !== undefined && c.i !== null)), x = uno && this.tiempo(uno)
    if (x && quien === 'ia' && !this.anda) { this.ir(x.en + 0.4); this.alaVista(x.en) }
  }

  // ------------------------------------------------------------ qué hay marcado
  ruta(o) { return o[0] < 0 ? ['elementos', o[1]] : ['planos', o[0], 'piezas', o[1]] }
  lee(s = this.sel) { return !s ? null : s.pista === 'musica' ? this.m.musica || {} : s.pista === 'piezas' ? (s.o[0] < 0 ? this.m.elementos?.[s.o[1]] : this.m.planos[s.o[0]]?.piezas?.[s.o[1]]) : this.m[s.pista]?.[s.i] }
  tiempo(s = this.sel) {
    const v = this.vista; if (!s || !v) return null
    if (s.pista === 'piezas') { const e = s.o && v.elementos.find((x) => x.o && x.o[0] === s.o[0] && x.o[1] === s.o[1]); return e && { en: e.en, fin: e.en + e.dura } }
    if (s.pista === 'planos') return v.planos[s.i]
    if (s.pista === 'sonidos') { const x = v.sonidos.find((y) => y.n === s.i); return x && { en: x.en, fin: x.en + 0.4 } }
    if (s.pista === 'voces') { const x = v.voces.find((y) => y.n === s.i); return x && { en: x.en, fin: x.en + x.a - x.de } }
    const x = v.dichos?.find((y) => y.pista === s.pista && y.n === s.i); return x ? { en: x.en, fin: x.en + x.dura } : null
  }
  nElegido() { const s = this.sel; if (!s || !this.vista) return null; if (s.pista === 'planos') return this.m.planos[s.i]?.escena ? 'p' + s.i : null; if (s.pista !== 'piezas') return null; const k = this.vista.elementos.findIndex((x) => x.o && x.o[0] === s.o[0] && x.o[1] === s.o[1]); return k < 0 ? null : String(k) }
  elige(s) { this.sel = s; this.pinta(); if (s) this.solapa = 'detalles'; this.pintaLado(); this.di('elige', { i: this.nElegido() }) }
  /** Lo que tiene delante la persona, dicho para la IA */
  donde() {
    const x = this.lee(), s = this.sel, que = x && (s.pista === 'planos' ? `el plano ${s.i + 1} (${limpia(x.motivo || x.narra?.texto || x.narra || x.clip || x.imagen || x.escena?.tipo)})` : s.pista === 'piezas' ? `la pieza ${x.tipo} «${limpia(x.texto || x.titulo || '')}» (${JSON.stringify(this.ruta(s.o))})` : s.pista === 'musica' ? 'la música' : `${s.pista} ${s.i + 1}`)
    return `Tiene el cursor en el segundo ${this.t.toFixed(1)}${que ? ` y ha marcado ${que}: si dice «esto», es eso` : ''}`
  }

  // ------------------------------------------------------------ dibujar la línea de tiempo
  enCinta(e) { return (e.clientX - this.tubo.getBoundingClientRect().left) / this.px }
  pinta() {
    const v = this.vista
    if (!v || this.cogido) return
    const px = this.px, ancho = Math.max(v.total * px + 90, this.cinta.clientWidth || 0), filas = [], nombres = []
    const s = this.sel, es = (k) => (s && k === s.pista + (s.o ? s.o.join('.') : s.i ?? '') ? '.sel' : ''), luz = (k) => (this.luz.get(k) > Date.now() ? '.luz' : '')
    const bloque = (k, datos, en, fin, clase, dentro, { titulo, bordes = true, arriba = 0 } = {}) => h('div.bloque.' + clase + es(k) + luz(k), { title: titulo, 'data-pista': datos.pista, 'data-i': datos.i ?? undefined, 'data-o': datos.o ? datos.o.join('.') : undefined, style: { left: en * px + 'px', width: Math.max(7, (fin - en) * px - 1.5) + 'px', top: arriba + 'px' } }, dentro, bordes && [h('i.borde.izq'), h('i.borde.der')])
    const pista = (nombre, alto, ...x) => { nombres.push(h('div', { style: { height: alto + 3 + 'px' } }, nombre)); filas.push(h('div.pista', { style: { height: alto + 'px', width: ancho + 'px' } }, x)) }
    // regla y notas
    const paso = [0.5, 1, 2, 5, 10, 15, 30, 60].find((k) => k * px >= 58) || 60
    nombres.push(h('div', { style: { height: '24px' } }))
    filas.push(h('div.regla', { style: { width: ancho + 'px' } }, Array.from({ length: Math.floor(v.total / paso) + 1 }, (_, k) => h('span', { style: { left: k * paso * px + 'px' } }, k * paso >= 60 ? seg(k * paso).split(/[.,]/)[0] : n1(k * paso))),
      this.notas.map((n, k) => !n.hecha && h('button.nota-m', { type: 'button', title: n.texto, style: { left: n.t * px - 2 + 'px' }, onpointerdown: (e) => { e.stopPropagation(); this.ir(n.t); this.a('notas') } }, String(k + 1)))))
    // planos
    const al = 62, cv = h('canvas', { width: Math.min(16000, Math.ceil(v.total * px)), height: al }), g = cv.getContext('2d'), listo = this.tira?.complete && this.tira.naturalWidth
    for (const p of v.planos) {
      const x0 = p.en * px, x1 = p.fin * px
      g.save(); g.beginPath(); g.rect(x0, 0, x1 - x0 - 1.5, al); g.clip()
      if (p.clase === 'escena' || p.escena) { g.fillStyle = v.capa.estilo?.vars?.['--fondo'] || '#26262c'; g.fillRect(x0, 0, x1 - x0, al) }
      const ds = p.escena ? (this.dib?.[p.n] || []).filter(([, im]) => im.complete && im.naturalWidth) : []
      ds.forEach(([t, im], k) => { const w = al * im.width / im.height, a = k ? (ds[k - 1][0] + t) / 2 * px : x0, b = k < ds.length - 1 ? (t + ds[k + 1][0]) / 2 * px : x1; g.save(); g.beginPath(); g.rect(a, 0, b - a, al); g.clip(); for (let x = a; x < b; x += w) g.drawImage(im, x, 0, w, al); g.restore() })
      if (listo && !p.escena) for (let x = x0; x < x1; x += v.tira_w) { const n = Math.min(v.tira_n - 1, Math.floor((x / px) * 2 + 0.3)); g.drawImage(this.tira, (n % 100) * v.tira_w, Math.floor(n / 100) * 64, v.tira_w, 64, x, 0, v.tira_w, al) }
      g.restore()
    }
    const de = (p) => limpia(p.motivo || p.narra?.texto || p.narra || p.clip || p.imagen || (p.escena && (p.escena.texto || p.escena.titulo || nombrePieza(p.escena.tipo))) || '')
    pista(T('Planos', 'Shots'), al, cv, v.planos.map((p, i) => bloque('planos' + i, { pista: 'planos', i }, p.en, p.fin, 'plano', h('span', de(p)), { titulo: `${T('Plano', 'Shot')} ${i + 1} · ${dura(p.fin - p.en)} · ${de(p)}` })),
      v.planos.slice(1).map((p, k) => { const e = this.m.planos[k + 1]?.entra; return (p.fin - p.en) * px > 24 && h('button.corte' + (e ? '.si' : ''), { type: 'button', title: e ? `${T('Transición', 'Transition')}: ${e.tipo || e}` : T('Poner una transición', 'Add a transition'), style: { left: p.en * px + 'px' }, onpointerdown: (x) => { x.stopPropagation(); this.sel = { pista: 'planos', i: k + 1 }; this.ir(p.en - 0.25); this.transicion(k + 1) } }, icono(e ? 'capas' : 'mas', 12)) }))
    // piezas, en los carriles que hagan falta
    const fin = [], pz = v.elementos.map((e) => { let c = fin.findIndex((f) => f <= e.en + 0.01); if (c < 0) c = fin.length; fin[c] = e.en + e.dura; return { e, c } }), carriles = Math.max(1, Math.min(4, fin.length))
    pista(T('Gráficos', 'Graphics'), carriles * 24, pz.map(({ e, c }) => bloque(e.o ? 'piezas' + e.o.join('.') : 'x', e.o ? { pista: 'piezas', o: e.o } : { pista: 'estilo' }, e.en, e.en + e.dura, 'pieza' + (e.detras ? '.detras' : '') + (e.o ? '' : '.fija'), h('span', limpia(e.texto || e.titulo || e.nombre || (typeof e.valor === 'number' ? n1(e.valor) : '')) || nombrePieza(e.tipo)), { titulo: nombrePieza(e.tipo) + (e.o ? '' : ' · ' + T('lo pone el estilo', 'added by the style')), bordes: !!e.o, arriba: Math.min(c, 3) * 24 })))
    // palabras
    if (v.dicho.length) pista(T('Se dice', 'Speech'), 20, v.dicho.map((w) => (w.fin - w.en) * px > 9 && h('span.pal', { style: { left: w.en * px + 'px', width: (w.fin - w.en) * px + 'px' } }, w.t)))
    const voces = v.voces.filter((x) => x.n !== undefined || x.ia)
    for (const [k, l] of Object.entries(Object.groupBy?.(v.dichos || [], (x) => x.pista || '') || {})) if (k) pista(l[0].nombre || T('Voz', 'Voice'), 22, l.map((x) => bloque(k + x.n, { pista: k, i: x.n }, x.en, x.en + x.dura, 'voz', h('span', limpia(x.texto || '')), { bordes: false })))
    if (voces.length) pista(T('Voz', 'Voice'), 22, voces.map((x) => bloque(x.n !== undefined ? 'voces' + x.n : 'x', x.n !== undefined ? { pista: 'voces', i: x.n } : { pista: 'narra', i: v.planos.findIndex((p) => p.en <= x.en + 0.01 && p.fin > x.en) }, x.en, x.en + x.a - x.de, 'voz', h('span', x.quien || ''), { bordes: false })))
    pista(T('Sonidos', 'Effects'), 22, v.sonidos.map((x) => bloque(x.n !== undefined ? 'sonidos' + x.n : 'x', x.n !== undefined ? { pista: 'sonidos', i: x.n } : { pista: 'auto' }, x.en, x.en + Math.max(0.3, 60 / px), 'son' + (x.n !== undefined ? '' : '.auto'), h('span', (x.sonido || x.archivo || '').replaceAll('-', ' ')), { titulo: (x.sonido || x.archivo) + (x.n !== undefined ? '' : ' · ' + T('automático', 'automatic')), bordes: false })))
    const o = h('canvas', { width: Math.min(16000, Math.ceil(v.total * px)), height: 38 }), c = o.getContext('2d')
    c.fillStyle = '#54545f'
    for (let x = 0; x < o.width; x += 3) { const k = Math.floor((x / px) * 30), y = Math.max(1.5, Math.max(0, ...v.onda.slice(k, k + Math.max(1, Math.ceil(90 / px)))) * 36); c.fillRect(x, 19 - y / 2, 2, y) }
    const mu = v.musica
    pista(T('Música', 'Music'), 38, o, h('button.musica-b' + (s?.pista === 'musica' ? '.sel' : ''), { type: 'button', 'data-pista': 'musica' }, icono('musica', 13), h('span', mu ? L(this.cat?.generos?.[mu.genero]) || limpia(mu.archivo || mu.genero) : T('Sin música', 'No music'))))
    this.aguja = h('div.aguja', { style: { transform: `translateX(${this.t * px}px)` } }); this.guia = h('div.guia', { hidden: true })
    this.nombres.replaceChildren(...nombres); this.tubo.replaceChildren(...filas, this.aguja, this.guia); this.tubo.style.width = ancho + 'px'
    const pideS = this.d.encargo?.duracion
    this.info.textContent = `${dura(v.total)} · ${v.planos.length} ${T('planos', 'shots')}${pideS && Math.abs(v.total - pideS) > pideS * 0.3 ? ` · ${T('querías', 'you wanted')} ≈ ${pideS} s` : ''}`
    this.flechas()
  }

  // ------------------------------------------------------------ tocar la línea de tiempo
  pincha(e) {
    if (e.button || !this.vista) return
    const b = e.target.closest('[data-pista]'), x0 = e.clientX
    if (!b || ['estilo', 'auto'].includes(b.dataset.pista)) { this.ir(this.enCinta(e)); if (!e.target.closest('.regla') && !b) this.elige(null); return this.arrastra(e, (ev) => this.ir(this.enCinta(ev))) }
    const pista = b.dataset.pista
    if (pista === 'musica') return this.elige({ pista: 'musica' })
    if (pista === 'narra') return this.elige({ pista: 'planos', i: +b.dataset.i })
    const s = b.dataset.o ? { pista, o: b.dataset.o.split('.').map(Number) } : { pista, i: +b.dataset.i }, x = this.tiempo(s)
    if (!x) return
    const borde = e.target.classList.contains('borde') ? (e.target.classList.contains('izq') ? 'izq' : 'der') : null, imanes = [this.t, 0, this.vista.total, ...this.vista.planos.map((q) => q.en), ...this.vista.dicho.map((w) => w.en)]
    const pega = (t) => { if (e.altKey) return t; const m = imanes.reduce((a, k) => (Math.abs(k - t) < Math.abs(a - t) ? k : a), Infinity); return Math.abs(m - t) * this.px < 7 ? m : t }
    const izq0 = parseFloat(b.style.left), an0 = parseFloat(b.style.width), largo = x.fin - x.en
    let movido = false, d = 0
    this.arrastra(e, (ev) => {
      if (!movido && Math.abs(ev.clientX - x0) < 4) return
      movido = true; b.classList.add('moviendo'); d = (ev.clientX - x0) / this.px
      if (borde === 'izq') { if (pista !== 'planos') d = Math.max(-x.en, pega(x.en + d) - x.en); d = Math.min(d, largo - 0.1); b.style.left = izq0 + (pista === 'planos' ? 0 : d * this.px) + 'px'; b.style.width = an0 - d * this.px + 'px' }
      else if (borde) { if (pista !== 'planos') d = pega(x.fin + d) - x.fin; d = Math.max(d, 0.1 - largo); b.style.width = an0 + d * this.px + 'px' }
      else if (pista === 'planos') { b.style.transform = `translateX(${d * this.px}px)`; const k = this.hueco(this.enCinta(ev)); this.guia.hidden = false; this.guia.style.left = (this.vista.planos[k]?.en ?? this.vista.total) * this.px - 2 + 'px' }
      else { d = Math.max(-x.en, pega(x.en + d) - x.en); b.style.left = izq0 + d * this.px + 'px' }
      if (borde) this.reloj.textContent = dura(largo + (borde === 'der' ? d : -d)); else if (pista !== 'planos') this.reloj.textContent = seg(x.en + d)
    }, (ev) => {
      this.guia.hidden = true
      if (!movido) { this.elige(s); const t = this.enCinta(ev); if (pista === 'planos' && !borde) this.ir(Math.min(x.fin - 0.05, Math.max(x.en, t))); else if (this.t < x.en || this.t >= x.fin) this.ir(x.en + Math.min(0.6, largo / 2)); return }
      if (pista === 'planos') {
        if (!borde) return this.toca([{ que: 'mueve', i: s.i, a: this.hueco(this.enCinta(ev)) }])
        const p = this.vista.planos[s.i], q = this.m.planos[s.i], v = (p.oye || p).velocidad || 1
        if (q.clip && !q.narra && !q.congela) return this.toca([borde === 'izq' ? { que: 'recorta', i: s.i, de: (p.oye || p).de + d * v } : { que: 'recorta', i: s.i, a: (p.oye || p).a + d * v }], { sel: s })
        return this.toca([{ que: 'recorta', i: s.i, dura: largo + (borde === 'der' ? d : -d) }], { sel: s })
      }
      if (pista === 'piezas') return this.toca([{ que: 'lleva', o: s.o, en: x.en + (borde === 'der' ? 0 : d), ...(borde ? { dura: largo + (borde === 'der' ? d : -d) } : {}) }])
      this.toca([{ que: 'coloca', donde: pista, i: s.i, en: x.en + d }], { sel: s })
    })
  }
  arrastra(e, mueve, suelta) {
    e.preventDefault(); document.activeElement?.blur(); this.cogido = true; this.pantalla.style.pointerEvents = 'none'
    const arriba = (ev) => { this.cogido = false; this.pantalla.style.pointerEvents = ''; removeEventListener('pointermove', mueve); removeEventListener('pointerup', arriba); removeEventListener('pointercancel', arriba); suelta?.(ev); this.pinta() }
    addEventListener('pointermove', mueve); addEventListener('pointerup', arriba); addEventListener('pointercancel', arriba)
  }
  hueco(t) { const l = this.vista.planos, k = l.findIndex((p) => t < (p.en + p.fin) / 2); return k < 0 ? l.length : k }
  teclas(e) {
    if (e.target.closest?.('input:not([type=range]):not([type=checkbox]),textarea,select,[contenteditable],dialog') || !this.nodo.isConnected || $('dialog[open]')) return
    const k = e.key.toLowerCase(), c = e.ctrlKey || e.metaKey
    const f = c && k === 'z' ? (e.shiftKey ? () => this.rehaz() : () => this.deshaz()) : c && k === 'y' ? () => this.rehaz() : c && k === 'd' ? () => this.copia() : c ? null
      : { ' ': () => this.dale(), k: () => this.dale(), s: () => this.corta(), n: () => this.masNota(), delete: () => this.quita(), backspace: () => this.quita(), arrowleft: () => this.ir(this.t - (e.shiftKey ? 1 : 1 / FPS)), arrowright: () => this.ir(this.t + (e.shiftKey ? 1 : 1 / FPS)), home: () => this.ir(0), end: () => this.ir(1e9), escape: () => this.elige(null), '+': () => { this.lupa.value = this.px = Math.min(260, this.px * 1.3); this.pinta() }, '-': () => { this.lupa.value = this.px = Math.max(12, this.px / 1.3); this.pinta() } }[k]
    if (f && !(k === ' ' && e.target.closest?.('button') && e.target !== this.bplay)) { e.preventDefault(); f() }
  }
  corta() { this.toca([{ que: 'corta', t: this.t }]) }
  copia() { if (this.sel?.pista === 'planos') this.toca([{ que: 'copia', i: this.sel.i }]); else if (this.sel?.pista === 'piezas') this.toca([{ que: 'pieza', t: Math.min(this.vista.total - 0.5, this.tiempo().fin), pieza: (({ al_decir, hasta_decir, hasta_plano, adelanta, en, plano, ...x }) => x)(copia(this.lee())) }]) }
  quita() {
    const s = this.sel
    if (!s) return avisa(T('Marca antes algo en la línea de tiempo', 'Select something on the timeline first'))
    if (s.pista === 'musica') return this.toca([{ que: 'cambia', ruta: [], cambios: { musica: false } }], { sel: null })
    this.toca([s.pista === 'planos' ? { que: 'fuera', planos: [s.i] } : s.pista === 'piezas' ? { que: 'sin_pieza', o: s.o } : { que: 'lista', donde: s.pista, i: s.i }], { sel: null })
  }

  // ------------------------------------------------------------ añadir
  masPieza() {
    const t = this.t
    eligePieza(this.cat.piezas, (tipo, x, aparte) => {
      if (!aparte) return this.toca([{ que: 'pieza', t, pieza: { tipo, ...x } }], { ir: t + 0.8 }).then(() => this.aTexto())
      this.toca([{ que: 'plano', k: this.vista.planos.findIndex((p) => p.fin > t) + 1, plano: { escena: { tipo, ...x }, dura: 3 } }]).then(() => this.aTexto())
    })
  }
  masClip() {
    const t = this.t, i = Math.max(0, this.vista.planos.findLastIndex((p) => p.en <= t + 0.001))
    eligeClip(this, (c, como, de = 0) => {
      if (como === 'tapa') return this.toca([{ que: 'cambia', ruta: ['planos', i], cambios: { tapa: c.foto ? { imagen: c.nombre } : { clip: c.nombre, de } } }], { sel: { pista: 'planos', i } })
      this.toca([{ que: 'plano', k: i + 1, plano: c.foto ? { imagen: c.nombre, dura: 2.5, encuadre: { zoom: [1, 1.05] } } : { clip: c.nombre, de, a: Math.min(c.dura || 3, de + 3) } }])
    }, this.m.planos[i]?.clip || this.m.planos[i]?.narra)
  }
  masVoz() {
    const texto = h('textarea', { rows: 3, placeholder: T('Lo que tiene que decir', 'What it should say') }), i = Math.max(0, this.vista.planos.findLastIndex((p) => p.en <= this.t + 0.001))
    let voz = this.m.narracion?.voz || estado.perfil?.voz || estiloDe(this.vista.estilo)?.voz || 'leo'
    const d = ventana(T('Voz de IA', 'AI voice'), texto, campo(T('Quién', 'Who'), h('div.botones', h('div', { style: { flex: 1 } }, h('select', { onchange: (e) => (voz = e.target.value) }, Object.entries(this.cat.voces).map(([k, v]) => h('option', { value: k, selected: k === voz }, `${k[0].toUpperCase() + k.slice(1)} · ${T(v[0], v[1])}`)))), boton(T('Oír', 'Listen'), (e) => oye(`/api/voz?voz=${voz}&idioma=${this.d.montaje?.idioma || estado.perfil?.idioma || 'es'}&texto=${encodeURIComponent(texto.value)}`, e.currentTarget), { ic: 'play' }))),
      h('small', T('Sale con su propio plano detrás. Luego puedes ponerle un clip, un mapa o lo que quieras.', 'It comes with its own shot behind it. You can then give it a clip, a map or anything else.')),
      h('div.botones', boton(T('Ponerla', 'Add it'), () => { if (!texto.value.trim()) return texto.focus(); d.cierra(); const pal = texto.value.trim().split(/\s+/); this.toca([{ que: 'plano', k: i + 1, plano: { narra: { texto: texto.value.trim(), voz }, escena: { tipo: 'titular', texto: pal.slice(0, 5).join(' ') } } }]) }, { clase: 'principal' })))
  }
  masSonido() { const t = this.t; eligeSonido(this.cat.sonidos, (s) => this.toca([{ que: 'lista', donde: 'sonidos', t, pon: { sonido: s } }])) }
  masNota(texto = '') { this.di('pausa'); this.a('notas'); const c = $('.nueva-nota', this.dentro); if (c) { c.value = texto; c.focus() } }

  // ------------------------------------------------------------ el lado
  a(solapa) { this.solapa = solapa; this.pintaLado() }
  aTexto() { this.a('detalles'); setTimeout(() => { const n = $('textarea,input:not([type=range]):not([type=checkbox])', this.dentro); n?.focus(); n?.select?.() }, 40) }
  pintaLado() {
    const pend = this.notas.filter((n) => !n.hecha).length
    this.solapas.replaceChildren(...[['detalles', T('Detalles', 'Details')], ['texto', T('Texto', 'Text')], ['estilo', T('Estilo', 'Style')], ['limpiar', T('Limpiar', 'Clean')], ['notas', T('Notas', 'Notes')]].map(([k, t]) => h('button' + (this.solapa === k ? '.si' : ''), { type: 'button', onclick: () => this.a(k) }, t, k === 'notas' && pend > 0 && h('sup', String(pend)))))
    this.flota?.remove(); this.dentro.scrollTop = 0
    if (this.cat && this.vista) this['ve_' + this.solapa]()
  }

  // ---- detalles
  ve_detalles() {
    const s = this.sel, x = this.lee()
    if (!s || !x) return this.dentro.replaceChildren(h('h2', T('Toca lo que quieras cambiar', 'Tap anything to change it')), h('p.suave-t', T('En el vídeo o en la línea de tiempo. Los gráficos se arrastran con el ratón, y con doble clic se escriben.', 'On the video or on the timeline. Drag graphics with the mouse; double-click to type.')),
      h('div.teclas', [[T('Espacio', 'Space'), T('Ver y parar', 'Play and pause')], ['S', T('Partir el plano', 'Split the shot')], [T('Supr', 'Del'), T('Quitar lo marcado', 'Delete selection')], ['Ctrl D', T('Duplicar', 'Duplicate')], ['N', T('Nota para la IA', 'Note for the AI')], ['← →', T('Fotograma a fotograma', 'Frame by frame')], ['Ctrl Z', T('Deshacer, también lo de la IA', "Undo, including the AI's changes")]].map(([a, b]) => [h('kbd', a), h('span', b)])), this.versiones())
    const ruta = s.pista === 'piezas' ? this.ruta(s.o) : s.pista === 'musica' ? ['musica'] : [s.pista, s.i]
    const pon = (cambios, dentro = []) => this.toca([{ que: 'cambia', ruta: [...ruta, ...dentro], cambios }], { sel: s })
    const c = s.pista === 'planos' ? this.dePlano(x, s.i, pon) : s.pista === 'piezas' ? this.dePieza(x, pon) : s.pista === 'musica' ? this.deMusica(pon) : this.deSonido(x, s, pon)
    const crudo = h('textarea.crudo', { rows: 9, spellcheck: false, value: JSON.stringify(x, null, 1) })
    const t = this.tiempo()
    this.dentro.replaceChildren(...[h('h2', c.titulo), t && h('small', `${seg(t.en)} → ${seg(t.fin)} · ${dura(t.fin - t.en)}`), ...c.campos, s.pista !== 'musica' && h('div.botones', ['planos', 'piezas'].includes(s.pista) && boton(T('Duplicar', 'Duplicate'), () => this.copia(), { ic: 'copiar', clase: 'suave' }), boton(T('Quitar', 'Delete'), () => this.quita(), { ic: 'basura', clase: 'suave peligro' })),
      h('details', h('summary', T('Para quien quiera hilar fino', 'For fine-tuning')), crudo, boton(T('Guardar', 'Save'), () => { let y; try { y = JSON.parse(crudo.value) } catch { return avisa(T('Hay algo mal escrito', "There's a typo in there"), { mal: true }) } const m = copia(this.m); let q = m; for (const k of ruta.slice(0, -1)) q = q[k]; q[ruta.at(-1)] = y; this.guarda(m) }))].filter(Boolean))
  }
  num(nombre, v, { min, max, step = 0.1, def, un = '' }, pon) { const o = h('output', n1(v ?? def, 2) + un); return campo(nombre, h('div.regla-num', h('input', { type: 'range', min, max, step, value: v ?? def, oninput: (e) => (o.textContent = n1(e.target.value, 2) + un), onchange: (e) => pon(+e.target.value === def ? null : +e.target.value) }), o)) }
  lista(nombre, v, ops, pon, def = '') { const k = v ?? def; if (typeof k !== 'object' && !ops.some(([a]) => String(a) === String(k))) ops = [...ops, [k, String(k)]]; return campo(nombre, h('select', { onchange: (e) => { const o = ops.find(([a]) => String(a) === e.target.value); pon(String(o[0]) === String(def) ? null : o[0]) } }, ops.map(([a, b]) => h('option', { value: String(a), selected: String(a) === String(k) }, b)))) }
  si(nombre, v, pon, ayuda) { return h('label.si-no', h('input', { type: 'checkbox', checked: !!v, onchange: (e) => pon(e.target.checked) }), h('span', nombre, ayuda && h('small', { style: { display: 'block' } }, ayuda))) }

  /** Seguir la cara; y si en ese clip sale más de uno, la de quién */
  aQuien(x, e, pon) {
    const j = this.d.juntos || {}, g = j.gente?.[x.clip]
    if (!g) return this.si(T('Seguir la cara', 'Follow the face'), !!e.sigue, (v) => pon(v ? 'cara' : null))
    const llama = (n) => { const v = (j.voces || []).find((y) => y.clip === x.clip && y.persona === n); return this.d.voces?.[v?.n]?.split(',')[0] || (n === 1 ? T('La de la izquierda', 'The one on the left') : n === g.length ? T('La de la derecha', 'The one on the right') : T(`La ${n}.ª desde la izquierda`, `Number ${n} from the left`)) }
    return this.lista(T('Seguir la cara', 'Follow the face'), e.sigue, [['', 'No'], ['cara', T('La que más se ve', 'The biggest one')], ...g.map((_, k) => [k + 1, llama(k + 1)])], pon)
  }

  dePlano(x, i, pon) {
    const c = [], e = x.encuadre || {}, enc = (k) => (v) => pon({ [k]: v }, ['encuadre'])
    if (x.motivo) c.push(h('p.suave-t', x.motivo))
    if (x.narra) { const n = typeof x.narra === 'object' ? x.narra : { texto: x.narra }; c.push(campo(T('Lo que dice la voz', 'What the voice says'), h('textarea', { rows: 3, value: n.texto, onchange: (ev) => pon({ texto: ev.target.value }, ['narra']) })), this.lista(T('Voz', 'Voice'), n.voz, [['', T('La del vídeo', "The video's")], ...Object.entries(this.cat.voces).map(([k, v]) => [k, `${k[0].toUpperCase() + k.slice(1)} · ${T(v[0], v[1])}`])], (v) => pon({ voz: v }, ['narra']))) }
    if (x.escena) {
      const p = this.dePieza(x.escena, (cb, dentro = []) => pon(cb, ['escena', ...dentro]), true)
      return { titulo: `${T('Plano', 'Shot')} ${i + 1} · ${p.titulo}`, campos: [...c, ...p.campos, this.entrada(x, i)] }
    }
    if (x.clip) c.push(boton(T('Buscar otra toma de lo mismo', 'Swap this clip'), () => eligeClip(this, (cl, _, de = 0) => pon(cl.foto ? { imagen: cl.nombre, clip: null, de: null, a: null, dura: this.tiempo().fin - this.tiempo().en } : { clip: cl.nombre, de, a: Math.min(cl.dura || 99, de + this.tiempo().fin - this.tiempo().en) })), { ic: 'repite' }))
    // El tamaño y el movimiento van aparte: lo que se guarda es el zoom de salida y el de llegada
    const parada = !!x.imagen || !!x.congela, dos = Array.isArray(e.zoom), base = dos ? Math.min(...e.zoom) : e.zoom || 1, por = (k) => +(base * k).toFixed(2), tope = this.vista.planos[i]?.tope
    const solo = ['golpe', 'latido', 'temblor'], va = e.puntos ? 'puntos' : solo.includes(e.movimiento) ? e.movimiento : e.mano ? 'mano' : dos && e.zoom[0] !== e.zoom[1] ? (e.zoom[1] > e.zoom[0] ? 'cerca' : 'lejos') : parada && e.zoom !== undefined ? 'no' : ''
    c.push(this.num('Zoom', base, { min: 1, max: Math.max(tope || 2.5, por(1)), step: 0.02, def: 1, un: '×' }, (v) => pon({ zoom: dos ? e.zoom.map((k) => +((k * v) / base).toFixed(3)) : v }, ['encuadre'])),
      ...(tope && base >= tope - 0.021 ? [h('p.suave-t', T('Más cerca, este clip se vería borroso.', 'Any closer and this clip would look blurry.'))] : []),
      this.lista(T('Movimiento de cámara', 'Camera move'), va, [['', parada ? T('El del estilo', "The style's") : T('Quieta', 'Still')], ...(parada ? [['no', T('Quieta', 'Still')]] : []), ['cerca', T('Se acerca un poco', 'Moves in a little')], ['lejos', T('Se aleja un poco', 'Moves out a little')], ['golpe', T('Golpe de zoom', 'Punch in')], ['latido', T('Al ritmo', 'On the beat')],
        ['temblor', T('Sacudida al entrar', 'Shake on entry')], ['mano', T('Cámara en mano', 'Handheld')], ...(e.puntos ? [['puntos', T('A su manera', 'Custom')]] : [])],
      (v) => pon({ zoom: { no: base, cerca: [base, por(1.05)], lejos: [por(1.05), base], golpe: [base, por(1.12)] }[v] ?? (base > 1 && (v || !parada) ? base : null), movimiento: solo.includes(v) ? v : null, mano: v === 'mano' ? 1 : null, puntos: null }, ['encuadre'])),
      ...(parada ? [this.lista(T('Profundidad', 'Depth'), e.relieve === true ? 0.6 : e.relieve === false ? 0 : e.relieve, [['', T('La del estilo', "The style's")], [0, T('Plana', 'Flat')], [0.35, T('Suave', 'Subtle')], [0.6, T('Fuerte', 'Strong')]], enc('relieve'))] : []),
      this.aQuien(x, e, enc('sigue')))
    if (x.clip && !x.marco) c.push(this.lista(T('Si el clip no cabe', "If the clip doesn't fit"), e.modo === 'encajar' ? (e.recorta ? 'casi' : 'entero') : '', [['', T('Llena la pantalla y pierde los lados', 'Fill the screen, lose the sides')], ['casi', T('Casi entero, con fondo borroso', 'Almost all of it, blurred background')], ['entero', T('Entero, con fondo borroso', 'All of it, blurred background')]],
      (v) => pon({ modo: v ? 'encajar' : null, recorta: v === 'casi' ? 0.35 : null }, ['encuadre'])))
    if (!e.sigue) c.push(this.num(T('Izquierda o derecha', 'Left or right'), e.x, { min: 0, max: 1, step: 0.02, def: 0.5 }, enc('x')), this.num(T('Arriba o abajo', 'Up or down'), e.y, { min: 0, max: 1, step: 0.02, def: 0.5 }, enc('y')))
    c.push(this.lista(T('Cómo se coloca', 'Layout'), typeof x.marco === 'object' ? x.marco?.tipo : x.marco, [['', T('A pantalla completa', 'Full screen')], ['tarjeta', T('En una tarjeta', 'On a card')], ['abajo', T('Abajo, con hueco arriba', 'Bottom, room above')], ['arriba', T('Arriba, con hueco abajo', 'Top, room below')], ['lado', T('A un lado', 'To one side')], ['burbuja', T('Burbuja pequeña', 'Small bubble')], ['esquina', T('En la esquina', 'Corner')], ['foto', T('Como una foto', 'As a photo')], ['cine', T('Franja de cine', 'Cinema bars')], ['pantalla', T('Dentro de un móvil', 'Inside a phone')]], (v) => pon({ marco: v })),
      this.lista(T('Fondo', 'Background'), typeof x.persona === 'object' ? x.persona?.fondo || 'silueta' : '', [['', T('El de verdad', 'The real one')], ['gris', T('En blanco y negro', 'Black & white')], ['desenfoque', T('Desenfocado', 'Blurred')], ['oscuro', T('Oscurecido', 'Darkened')], ['color', T('Un color liso', 'Solid colour')], ['fuera', T('Quitarlo del todo', 'Remove it')], ...(x.persona?.borde && !x.persona.fondo ? [['silueta', T('Silueta marcada', 'Outlined')]] : [])], (v) => pon({ persona: v ? { ...(x.persona || {}), fondo: v } : null })),
      this.lista(T('Color', 'Look'), typeof x.look === 'object' ? x.look?.id : x.look, [['', T('El del estilo', "The style's")], ['natural', 'Natural'], ['vivo', T('Vivo', 'Vivid')], ['calido', T('Cálido', 'Warm')], ['frio', T('Frío', 'Cold')], ['pelicula', T('Película', 'Film')], ['cine', T('Cine', 'Cinema')], ['noche', T('Noche', 'Night')], ['limpio', T('Limpio', 'Clean')], ['editorial', 'Editorial'], ['diario', T('Diario', 'Vlog')], ['archivo', T('Archivo', 'Archive')], ['bn', T('Blanco y negro', 'Black & white')], ['neon', T('Neón', 'Neon')], ['pop', 'Pop']], (v) => pon({ look: v })))
    if (x.clip) c.push(this.lista(T('Velocidad', 'Speed'), typeof x.velocidad === 'object' ? 'rampa' : x.velocidad, [[0.25, T('Muy lenta', 'Very slow')], [0.5, T('Lenta', 'Slow')], [1, 'Normal'], [1.15, '×1,15'], [1.5, '×1,5'], [2, '×2'], [4, '×4'], [8, '×8'], [16, '×16'], ['lento', T('Cámara lenta a mitad', 'Slow motion mid-shot')], ['arranca', T('Entra a toda prisa', 'Rushes in')], ['acelera', T('Se dispara al final', 'Speeds off at the end')], ...(typeof x.velocidad === 'object' ? [['rampa', T('A su manera', 'Custom')]] : [])], (v) => {
      const D = this.tiempo().fin - this.tiempo().en, r = { lento: [[0, 1], [D * 0.35, 1], [D * 0.35 + 0.15, 0.25], [D * 0.35 + 1.2, 0.25], [D * 0.35 + 1.4, 1]], arranca: [[0, 5], [0.35, 5], [0.7, 1]], acelera: [[0, 1], [Math.max(0.2, D - 0.6), 1], [Math.max(0.5, D - 0.3), 6]] }[v]
      pon({ velocidad: r ? r.map(([a, b]) => [+a.toFixed(2), b]) : v })
    }, 1), this.si(T('Marcha atrás', 'Play backwards'), x.reves, (v) => pon({ reves: v || null })),
      this.si(T('Con su sonido', 'With its sound'), x.audio !== false, (v) => pon({ audio: v ? null : false })), this.si(T('Limpiar el ruido de fondo', 'Clean up background noise'), x.limpiar, (v) => pon({ limpiar: v || null })), this.si(T('Con subtítulos', 'With subtitles'), x.subtitulos !== false, (v) => pon({ subtitulos: v ? null : false })), this.si(T('Quitar el temblor', 'Stabilise'), x.estabilizar, (v) => pon({ estabilizar: v || null })))
    if (x.tapa) c.push(h('div.tarea', icono('capas', 18), h('div', h('b', T('Encima se ve', 'Covered by')), h('p', x.tapa.clip || x.tapa.imagen)), boton('', () => pon({ tapa: null }), { ic: 'mal', titulo: T('Quitarlo', 'Remove it'), clase: 'redondo suave' })))
    c.push(this.entrada(x, i))
    return { titulo: `${T('Plano', 'Shot')} ${i + 1}`, campos: c }
  }
  entrada(x, i) { const e = typeof x.entra === 'object' ? x.entra?.tipo : x.entra; return i > 0 ? campo(T('Cómo entra', 'Transition in'), boton(e ? nombrePaso(e) : T('Corte seco', 'Hard cut'), () => this.transicion(i), { ic: 'capas' })) : '' }
  transicion(i) {
    const pon = (v) => { d.cierra(); this.toca([{ que: 'cambia', ruta: ['planos', i], cambios: { entra: v } }], { sel: { pista: 'planos', i }, ir: Math.max(0, this.vista.planos[i].en - 0.3) }).then(() => this.di('play')) }
    const ahora = this.m.planos[i].entra, puesta = ahora?.tipo || ahora
    const d = ventana(T('Cómo se pasa de un plano al otro', 'How one shot becomes the next'), h('div.pasos-g', h('button' + (puesta ? '' : '.si'), { type: 'button', onclick: () => pon(null) }, h('div.foto', icono('tijeras', 26)), T('Corte seco', 'Hard cut')),
      Object.keys(this.cat.transiciones).map((k) => h('button' + (puesta === k ? '.si' : ''), { type: 'button', onclick: () => pon(k) }, h('video.foto', { src: `/web/pasos/${k}.mp4`, muted: true, loop: true, autoplay: true, playsInline: true }), nombrePaso(k)))), h('p.suave-t', T('Lo normal es el corte seco. Las transiciones, para cambiar de sitio, de tiempo o de tema.', 'A hard cut is the norm. Use transitions to change place, time or topic.')))
  }

  /** Una pieza: sus campos salen del catálogo, así que las nuevas funcionan solas */
  dePieza(x, pon, escena = false) {
    const cat = this.cat.piezas, def = cat[x.tipo], E = cat._etiquetas, c = [], nombre = (k) => L(E[k]) || limpia(k).replace(/_/g, ' ')
    const uno = (k, tipo) => {
      const [, t, ayuda] = /^(\S+?)!?(?:\s+(.*))?$/s.exec(tipo), v = x[k], n = nombre(k), dicho = estado.idioma === 'es' ? ayuda : this.cat.ayudas[ayuda]
      if (t.includes('|')) return this.lista(n, v, [['', T('Lo normal', 'Default')], ...t.split('|').map((o) => [o, L(cat._opciones[o]) || limpia(o).replace(/_/g, ' ')])], (y) => pon({ [k]: y }))
      if (t === 't') return campo(n, h(String(v || '').length > 26 || k === 'texto' ? 'textarea' : 'input', { rows: 2, value: v ?? '', title: dicho, onchange: (e) => pon({ [k]: e.target.value || null }) }), k === 'texto' && /asteriscos/.test(ayuda) && T('Entre *asteriscos*, destacado', 'Between *asterisks*, highlighted'))
      if (t === 'n') return campo(n, h('input', { type: 'number', step: 'any', value: v ?? '', title: dicho, onchange: (e) => pon({ [k]: e.target.value === '' ? null : +e.target.value }) }))
      if (t === 'b') return this.si(n, v ?? /\(sí\)/.test(ayuda), (y) => pon({ [k]: y === /\(sí\)/.test(ayuda) ? null : y }))
      if (t === 'c') return campo(n, h('div.botones', h('input', { type: 'color', value: /^#[0-9a-f]{6}$/i.test(v) ? v : '#ffffff', style: { width: '54px', height: '40px', padding: '3px' }, onchange: (e) => pon({ [k]: e.target.value }) }), v && boton(T('El del estilo', "The style's"), () => pon({ [k]: null }), { clase: 'suave' })))
      if (t === 'i') return campo(n, boton(v ? nombrePieza(v) : T('Elegir icono', 'Pick an icon'), () => eligeIcono((i) => pon({ [k]: i })), { ic: v || 'formas' }))
      if (k === 'modelo') return campo(n, boton(v ? limpia(v) : T('Elegir modelo', 'Pick a model'), () => eligeFigura(this, (x) => pon({ modelo: x.nombre, variante: null })), { ic: 'cubo' }))
      if (t === 'm') return campo(n, boton(v ? limpia(v) : T('Elegir imagen', 'Pick an image'), () => eligeClip(this, (cl) => pon({ [k]: cl.nombre }), null, true), { ic: 'portada' }))
      if (t === 'L') return this.filas(n, v || [], (y) => pon({ [k]: y }), def.ejemplo?.[k])
      return campo(n, h('input', { value: v === undefined ? '' : typeof v === 'string' ? v : JSON.stringify(v), title: dicho, onchange: (e) => { let y = e.target.value; try { y = JSON.parse(y) } catch { /* es texto */ } pon({ [k]: y === '' ? null : y }) } }))
    }
    if (!def) return { titulo: nombrePieza(x.tipo), campos: [] }
    const claves = Object.entries(def.campos), a = claves.filter(([k, t]) => k in x || /^\S+!/.test(t)), b = claves.filter((p) => !a.includes(p))
    c.push(...a.map((p) => uno(...p)))
    const comun = [!escena && this.lista(T('Dónde', 'Where'), Array.isArray(x.pos) ? 'mano' : x.pos, [['', T('Donde siempre', 'Default')], ['arriba', T('Arriba', 'Top')], ['centro', T('En medio', 'Middle')], ['abajo', T('Abajo', 'Bottom')], ...(Array.isArray(x.pos) ? [['mano', T('Donde la has puesto', 'Where you put it')]] : [])], (v) => pon({ pos: v, ...(Array.isArray(x.pos) ? { ancho: null, alinea: null } : {}) })),
      this.num(T('Tamaño', 'Size'), x.escala, { min: 0.4, max: 2, step: 0.05, def: 1, un: '×' }, (v) => pon({ escala: v })), this.lista(T('Tono', 'Tone'), x.tono, [['', T('El normal', 'Default')], ['acento', T('Acento', 'Accent')], ['acento2', T('Segundo acento', 'Second accent')], ['papel', T('Papel', 'Paper')], ['oscuro', T('Oscuro', 'Dark')]], (v) => pon({ tono: v })), !escena && this.si(T('Detrás de la persona', 'Behind the person'), x.detras, (v) => pon({ detras: v || null }))]
    c.push(...comun.filter(Boolean), h('details', h('summary', T('Más opciones', 'More options')), b.map((p) => uno(...p)), campo(T('Sale al decir', 'Appears when I say'), h('input', { value: x.al_decir || '', placeholder: T('una palabra del vídeo', 'a word from the video'), onchange: (e) => pon({ al_decir: e.target.value || null, ...(e.target.value ? { en: null } : { en: 0 }) }) })), !escena && this.si(T('Sin subtítulos mientras se ve', 'Hide subtitles while it shows'), x.sin_subtitulos, (v) => pon({ sin_subtitulos: v || null })), this.si(T('Con su sonido', 'With its sound'), x.sonido !== false, (v) => pon({ sonido: v ? null : false }))))
    if (escena) c.push(this.num(T('Dura', 'Length'), this.tiempo()?.fin - this.tiempo()?.en, { min: 0.5, max: 12, step: 0.1, def: 0, un: ' s' }, (v) => this.toca([{ que: 'recorta', i: this.sel.i, dura: v }], { sel: this.sel })))
    return { titulo: nombrePieza(x.tipo), campos: c }
  }
  /** Una lista de cosas: textos sueltos o fichas con varios campos */
  filas(nombre, l, pon, ejemplo) {
    const E = this.cat.piezas._etiquetas, base = l.at(-1) ?? ejemplo?.[0] ?? '', facil = (v) => ['string', 'number'].includes(typeof v)
    const nuevo = facil(base) ? '' : Object.fromEntries(Object.entries(base).filter(([, v]) => facil(v)).map(([k, v]) => [k, typeof v === 'number' ? v : '']))
    return h('div.campo', h('span', nombre), h('div.seccion', { style: { gap: '7px' } }, l.map((x, i) => h('div.tarea', { style: { padding: '8px 10px', gap: '6px', alignItems: 'flex-start' } }, h('div', { style: { display: 'grid', gap: '5px' } },
      facil(x) ? h('input', { value: x, onchange: (e) => pon(l.map((y, j) => (j === i ? (typeof x === 'number' ? +e.target.value : e.target.value) : y))) })
        : Object.entries(x).map(([k, v]) => facil(v) ? h('input', { value: v, placeholder: L(E[k]) || k, title: L(E[k]) || k, onchange: (e) => pon(l.map((y, j) => (j === i ? { ...y, [k]: typeof v === 'number' ? +e.target.value : e.target.value } : y))) }) : typeof v === 'boolean' ? this.si(L(E[k]) || k, v, (b) => pon(l.map((y, j) => (j === i ? { ...y, [k]: b } : y)))) : null)), boton('', () => pon(l.filter((_, j) => j !== i)), { ic: 'mal', titulo: T('Quitar', 'Remove'), clase: 'suave redondo' }))), boton(T('Añadir', 'Add'), () => pon([...l, nuevo]), { ic: 'mas', clase: 'suave' })))
  }
  deSonido(x, s, pon) {
    const c = s.pista !== 'sonidos' ? [campo(T('Lo que dice', 'What it says'), h('textarea', { rows: 3, value: x.texto || '', onchange: (e) => pon({ texto: e.target.value }) }))] : [boton(x.sonido?.replaceAll('-', ' ') || limpia(x.archivo), () => eligeSonido(this.cat.sonidos, (k) => pon({ sonido: k })), { ic: 'repite' })]
    return { titulo: s.pista !== 'sonidos' ? T('Voz', 'Voice') : T('Efecto de sonido', 'Sound effect'), campos: [...c, this.num(T('Volumen', 'Volume'), x.vol, { min: -30, max: 6, step: 1, def: s.pista !== 'sonidos' ? 0 : -8, un: ' dB' }, (v) => pon({ vol: v }))] }
  }
  deMusica() {
    const mu = this.vista.musica, pon = (c) => this.toca([this.m.musica && typeof this.m.musica === 'object' ? { que: 'cambia', ruta: ['musica'], cambios: c } : { que: 'cambia', ruta: [], cambios: { musica: { ...(mu || {}), ...c } } }], { sel: { pista: 'musica' } })
    return { titulo: T('Música', 'Music'), campos: [h('p.suave-t', T('Compuesta en tu ordenador para este vídeo: sube, baja y corta donde lo pide. Nadie te la puede reclamar.', 'Composed on your computer for this video: it rises, drops and stops where it should. Nobody can claim it.')),
      h('div.seccion', { style: { gap: '6px' } }, Object.entries(this.cat.generos).map(([k, n]) => h('div.tarea', { style: { padding: '7px 10px', cursor: 'pointer', borderColor: mu?.genero === k ? 'var(--acento)' : '' }, onclick: () => pon({ genero: k, archivo: null }) }, boton('', (e) => { e.stopPropagation(); oye('/api/musica?genero=' + k, e.currentTarget) }, { ic: 'play', titulo: T('Oír', 'Listen'), clase: 'redondo suave' }), h('div', h('b', L(n)))))),
      boton(T('Usar una canción mía', 'Use my own track'), () => sube1('audio/*', async (f) => { const r = await sube({ nombre: f.name, para: 'musica' }, f); pon({ archivo: r.nombre || r.ruta, genero: null }) }), { ic: 'sube' }),
      ...(mu ? [this.num(T('Volumen', 'Volume'), mu.vol, { min: -30, max: 0, step: 1, def: -13, un: ' dB' }, (v) => pon({ vol: v })), this.num(T('Cuánto baja cuando hablas', 'How much it ducks when you talk'), mu.agacha, { min: 0, max: 24, step: 1, def: 8, un: ' dB' }, (v) => pon({ agacha: v ?? 8 })), boton(T('Sin música', 'No music'), () => this.toca([{ que: 'cambia', ruta: [], cambios: { musica: false } }], { sel: null }), { clase: 'suave', ic: 'mal' })] : [])] }
  }

  // ---- editar por texto
  ve_texto() {
    const ws = this.vista.dicho
    if (!ws.length) return this.dentro.replaceChildren(h('h2', T('Aquí no habla nadie', 'Nobody talks here')), h('p.suave-t', T('Si en el vídeo se dice algo, aquí sale escrito, y borrando palabras se corta el vídeo.', 'If someone talks in the video, it shows up here in writing, and deleting words cuts the video.')))
    const dudas = this.dudas(), dudan = new Set(dudas), caja = h('div.dichos'), pitan = new Set((this.m.pitar || []).map(llana)), bien = Object.fromEntries(Object.entries(this.m.subtitulos?.corrige || {}).map(([k, v]) => [llana(k), v])); let p = null, antes = null
    ws.forEach((w, i) => {
      const puesta = bien[llana(w.t)], cambiada = puesta && llana(puesta) !== llana(w.t)
      const hueco = antes ? w.en - antes.fin : 0
      if (!p || (/[.!?…]$/.test(antes?.t) && p.childElementCount > 8)) caja.append((p = h('p')))
      if (hueco > 0.32) p.append(h('button.calla', { type: 'button', title: T('Quitar este silencio', 'Remove this silence'), onclick: () => this.toca([{ que: 'tramos', rangos: [[antes.fin + 0.06, w.en - 0.06]] }], { sel: null }) }, icono('escoba', 11), `${n1(hueco)} s`))
      p.append(h('span.w' + (pitan.has(llana(w.t)) ? '.pita' : '') + (dudan.has(w) ? '.duda' : ''), { 'data-w': i, title: dudan.has(w) ? T('No se oye clara: mira si está bien escrita', "It isn't clear: check the spelling") : cambiada ? T(`Se oye «${w.t}»; en los subtítulos sale corregida`, `Heard as “${w.t}”; fixed in the subtitles`) : null, onclick: () => { if (getSelection().isCollapsed) this.ir(w.en + 0.01) } }, puesta ? puesta + (/[.,;:?!…]+$/.exec(w.t)?.[0] || '') : w.t), ' '); antes = w
    })
    this.dentro.replaceChildren(h('h2', T('Edita leyendo', 'Edit by reading')), h('p.suave-t', T('Marca unas palabras con el ratón para quitarlas del vídeo, resaltarlas, corregirlas o taparlas con un pitido. Los silencios se quitan de un toque.', 'Select words with the mouse to cut them from the video, highlight, fix or bleep them. Tap a silence to remove it.')),
      dudas.length > 0 && h('div.tarea', icono('pregunta', 20), h('p', { style: { flex: 1 } }, dudas.length > 1 ? T(`${dudas.length} palabras no se oyen claras`, `${dudas.length} words aren't clear`) : T('Una palabra no se oye clara', "One word isn't clear")), boton(T('Repasar', 'Check'), () => this.repasa(dudas), { clase: 'chico' })), caja)
    caja.onpointerup = () => setTimeout(() => this.haFlota(caja), 10)
    this.marcaPalabra(true)
  }
  /** Palabras de los subtítulos que no se oyen claras y que nadie ha mirado todavía. */
  dudas() {
    const sub = this.m.subtitulos; if (sub === false || sub?.traduce) return []
    const vistas = new Set(Object.keys(sub?.corrige || {}).map(llana)), ya = new Set()
    return this.vista.dicho.filter((w) => { const k = llana(w.t); return w.duda !== undefined && k && !vistas.has(k) && !ya.has(k) && ya.add(k) })
  }
  /** Una a una: se oye el trozo, se ve cómo ha quedado escrita y se corrige o se da por buena. */
  repasa(dudas) {
    const ws = this.vista.dicho, limpio = (t) => t.replace(/^[^\p{L}\p{N}]+|[^\p{L}\p{N}%€$]+$/gu, ''), puestas = {}; let i = 0, d = null
    const oir = (w) => { this.di('pausa'); this.ir(w.en - 0.9); this.di('play'); clearTimeout(this.corta); this.corta = setTimeout(() => this.di('pausa'), (w.fin - w.en + 1.7) * 1000) }
    const guarda = () => { clearTimeout(this.corta); this.di('pausa'); if (Object.keys(puestas).length) this.toca([{ que: 'cambia', ruta: ['subtitulos'], cambios: { corrige: { ...(this.m.subtitulos?.corrige || {}), ...puestas } } }]) }
    const pinta = () => {
      const w = dudas[i], n = ws.indexOf(w), bien = h('input', { value: limpio(w.t) }), sigue = () => { puestas[limpio(w.t)] = bien.value.trim(); ++i < dudas.length ? pinta() : d.cierra() }
      bien.onkeydown = (e) => { if (e.key === 'Enter') sigue() }
      d.querySelector('.una').replaceChildren(h('p.suave-t', `${i + 1} / ${dudas.length}`), h('p', { style: { fontSize: '18px', lineHeight: 1.6 } }, ws.slice(Math.max(0, n - 6), n).map((x) => x.t).join(' '), ' ', h('b', { style: { color: 'var(--acento)' } }, w.t), ' ', ws.slice(n + 1, n + 7).map((x) => x.t).join(' ')),
        h('div.botones', h('div', { style: { flex: 1 } }, bien), boton(T('Oír', 'Listen'), () => oir(w), { ic: 'play' })), h('div.botones', boton(T('Así está bien', "It's right now"), sigue, { clase: 'principal' }), i > 0 && boton(T('Dejarlo aquí', 'Stop here'), () => d.cierra())))
      setTimeout(() => bien.select(), 50); oir(w)
    }
    d = ventana(T('¿Están bien escritas?', 'Are they spelled right?'), h('p.suave-t', T('Estas no se oyen claras. Escúchalas y corrige lo que haga falta.', "These aren't clear. Listen and fix whatever's wrong.")), h('div.una.seccion'))
    d.classList.add('chica'); d.addEventListener('close', guarda); pinta()
  }
  haFlota(caja) {
    this.flota?.remove()
    const s = getSelection(); if (s.isCollapsed || !caja.contains(s.anchorNode)) return
    const n = [...caja.querySelectorAll('.w')].filter((x) => s.containsNode(x, true)); if (!n.length) return
    const ws = this.vista.dicho, i = +n[0].dataset.w, j = +n.at(-1).dataset.w, r = s.getRangeAt(0).getBoundingClientRect(), dicho = ws.slice(i, j + 1).map((w) => w.t).join(' '), limpio = (t) => t.replace(/^[^\p{L}\p{N}]+|[^\p{L}\p{N}%€$]+$/gu, '')
    const fin = () => { this.flota.remove(); getSelection().removeAllRanges() }
    const sub = typeof this.m.subtitulos === 'object' ? this.m.subtitulos : {}
    this.flota = h('div.flota', { style: { left: '8px', top: Math.max(60, r.top - 50) + 'px' }, onpointerdown: (e) => e.preventDefault() },
      boton(T('Quitar', 'Cut'), () => { fin(); this.toca([{ que: 'tramos', rangos: [[Math.max(i ? ws[i - 1].fin : 0, ws[i].en - 0.03), Math.min(ws[j + 1]?.en ?? 1e9, ws[j].fin + 0.04)]] }], { sel: null }) }, { ic: 'tijeras' }),
      boton(T('Resaltar', 'Highlight'), () => { fin(); this.toca([{ que: 'cambia', ruta: ['subtitulos'], cambios: { resaltar: [...new Set([...(sub.resaltar || []), ...ws.slice(i, j + 1).map((w) => limpio(w.t))])] } }]) }, { ic: 'estrella' }),
      boton(T('Corregir', 'Fix'), () => { fin(); this.corrige(limpio(dicho)) }, { ic: 'lapiz' }),
      ws[i].de?.[0] === 'v' && this.vista.voces[ws[i].de[1]]?.ia && boton(T('Cómo suena', 'Say it as'), () => { fin(); this.pronuncia(limpio(dicho)) }, { ic: 'micro', titulo: T('Enseñar a la voz de IA a decirlo', 'Teach the AI voice how to say it') }),
      boton(T('Pitido', 'Bleep'), () => { fin(); const w = [...new Set(ws.slice(i, j + 1).map((x) => llana(x.t)).filter(Boolean))], ya = this.m.pitar || [], esta = w.every((x) => ya.some((y) => llana(y) === x)); const son = esta ? ya.filter((y) => !w.includes(llana(y))) : [...ya, ...w.filter((x) => !ya.some((y) => llana(y) === x))]; this.toca([{ que: 'cambia', ruta: [], cambios: { pitar: son.length ? son : null } }]).then(() => { this.pintaLado(); avisa(esta ? T('Vuelve a oírse', 'You can hear it again') : T('Tapado con un pitido siempre que salga', 'Bleeped every time it is said')) }) }, { ic: 'prohibido', titulo: T('Tapar con un pitido, en el sonido y en los subtítulos', 'Cover with a bleep, in the sound and the subtitles') }),
      boton(T('Ponerlo en grande', 'Make it big'), () => { fin(); this.toca([{ que: 'pieza', t: ws[i].en, pieza: { tipo: 'titular', texto: limpio(dicho), dura: Math.max(1.2, ws[j].fin - ws[i].en + 0.5), sin_subtitulos: true } }]).then(() => this.a('detalles')) }, { ic: 'texto' }),
      boton('', () => { fin(); this.ir(ws[i].en); this.masNota(`«${dicho}»: `) }, { ic: 'nota', titulo: T('Nota para la IA', 'Note for the AI') }))
    document.body.append(this.flota); this.flota.style.left = Math.max(8, Math.min(innerWidth - this.flota.offsetWidth - 8, r.left)) + 'px'
    addEventListener('pointerdown', (e) => { if (!this.flota.contains(e.target)) this.flota.remove() }, { once: true })
  }
  corrige(mal) {
    const bien = h('input', { value: mal }), siempre = h('input', { type: 'checkbox', checked: true })
    const d = ventana(T('¿Cómo se escribe?', 'How is it spelled?'), h('p.suave-t', T('Lo que se oye no cambia, solo cómo sale escrito.', "The sound doesn't change, only the writing.")), bien, h('label.si-no', siempre, T('Recordarlo para todos mis vídeos', 'Remember it for all my videos')), h('div.botones', boton(T('Guardar', 'Save'), () => intenta(async () => { d.cierra(); if (siempre.checked && !/\s/.test(mal)) { await pide('palabra', { mal, bien: bien.value }); await this.trae(); this.pintaLado() } else this.toca([{ que: 'cambia', ruta: ['subtitulos'], cambios: { corrige: { ...(this.m.subtitulos?.corrige || {}), [mal]: bien.value } } }]) }), { clase: 'principal' })))
    d.classList.add('chica'); setTimeout(() => bien.select(), 50)
  }
  /** Los nombres que la voz de IA dice mal: se escriben como suenan y en pantalla siguen saliendo bien escritos. */
  async pronuncia(que) {
    const n = typeof this.m.narracion === 'object' ? this.m.narracion : { voz: this.m.narracion }, k = que.toLowerCase(), ya = (n.pronuncia || {})[k] || (await pide('pronuncia').catch(() => ({})))[k]
    const como = h('input', { value: ya || que }), siempre = h('input', { type: 'checkbox', checked: true }), voz = n.voz || estado.perfil?.voz || estiloDe(this.vista.estilo)?.voz || 'leo'
    const d = ventana(T(`¿Cómo suena «${que}»?`, `How does “${que}” sound?`), h('p.suave-t', T('Escríbelo como se pronuncia: «iPhone» es «aifon». En pantalla seguirá saliendo bien escrito.', 'Spell it the way it sounds: “Nguyen” is “win”. On screen it stays spelled properly.')),
      h('div.botones', h('div', { style: { flex: 1 } }, como), boton(T('Oír', 'Listen'), (e) => oye(`/api/voz?voz=${voz}&idioma=${this.d.montaje?.idioma || estado.perfil?.idioma || 'es'}&texto=${encodeURIComponent((como.value.trim() || que) + '.')}`, e.currentTarget), { ic: 'play' })),
      h('label.si-no', siempre, T('Decirlo así en todos mis vídeos', 'Say it this way in all my videos')),
      h('div.botones', boton(T('Guardar', 'Save'), () => intenta(async () => {
        d.cierra(); const v = como.value.trim(), nada = !v || v.toLowerCase() === k
        if (siempre.checked) await pide('pronuncia', { que, suena: nada ? '' : v })
        const p = { ...n.pronuncia }; nada ? delete p[k] : (p[k] = v)
        await this.toca([{ que: 'cambia', ruta: ['narracion'], cambios: { pronuncia: Object.keys(p).length ? p : null } }])
      }), { clase: 'principal' })))
    d.classList.add('chica'); setTimeout(() => como.select(), 50)
  }
  marcaPalabra(ya) {
    const i = this.vista.dicho.findLastIndex((w) => w.en <= this.t + 0.02); if (i === this.iba && !ya) return
    this.iba = i; $('.w.ya', this.dentro)?.classList.remove('ya')
    const n = $(`[data-w="${i}"]`, this.dentro); n?.classList.add('ya'); if (n && this.anda) n.scrollIntoView({ block: 'nearest' })
  }

  // ---- estilo
  ve_estilo() {
    const e = estiloDe(this.vista.estilo) || estado.estilos[0], mio = typeof this.m.estilo === 'object' ? this.m.estilo : { id: this.m.estilo || e.id }, pon = (c) => this.toca([{ que: 'cambia', ruta: ['estilo'], cambios: c }], { sel: null })
    const sub = this.m.subtitulos === false ? 'no' : this.m.subtitulos?.modo || ''
    this.dentro.replaceChildren(h('h2', L(e.nombre)), h('p.suave-t', L(e.lema)),
      h('div.campo', h('span', T('Colores', 'Colours')), h('div.muestras-color', Object.entries(e.paletas).map(([k, p], n) => h('button' + ((mio.paleta || Object.keys(e.paletas)[0]) === k && !mio.color_marca ? '.si' : ''), { type: 'button', title: nombrePieza(k), onclick: () => pon({ paleta: n ? k : null, color_marca: null }) }, ['fondo', 'acento', 'tinta'].map((c) => h('i', { style: { background: p[c] } })))), estado.marca?.color && h('button' + (mio.color_marca ? '.si' : ''), { type: 'button', title: T('Los de mi marca', "My brand's"), onclick: () => pon({ color_marca: mio.color_marca ? null : true }) }, h('i', { style: { background: estado.marca.color, width: '48px', borderRadius: '6px' } })))),
      this.lista(T('Subtítulos', 'Subtitles'), sub, [['', T('Los del estilo', "The style's")], ['palabras', T('Palabra a palabra', 'Word by word')], ['salta', T('Que salten', 'Bouncy')], ['bloque', T('En bloque', 'Block')], ['caja', T('En una caja', 'Boxed')], ['linea', T('Línea discreta', 'Discreet line')], ['franja', T('Frase entera en una franja', 'Full sentence on a strip')], ['maquina', T('A máquina', 'Typewriter')], ['no', T('Sin subtítulos', 'None')]], (v) => this.toca([v === 'no' ? { que: 'cambia', ruta: [], cambios: { subtitulos: false } } : this.m.subtitulos === false ? { que: 'cambia', ruta: [], cambios: { subtitulos: v ? { modo: v } : null } } : { que: 'cambia', ruta: ['subtitulos'], cambios: { modo: v } }])),
      ...(sub === 'no' ? [] : [this.lista(T('Tamaño de los subtítulos', 'Subtitle size'), this.m.subtitulos?.tam ?? 1, [[0.8, T('Pequeños', 'Small')], [1, T('El del estilo', "The style's")], [1.25, T('Grandes', 'Large')], [1.5, T('Muy grandes', 'Extra large')]], (v) => this.toca([{ que: 'cambia', ruta: ['subtitulos'], cambios: { tam: v } }]), 1)]),
      this.lista(T('Formato', 'Format'), this.vista.formato, Object.keys(estado.formatos).map((f) => [f, f]), (v) => this.toca([{ que: 'cambia', ruta: [], cambios: { formato: v } }]), null), boton(T('Música…', 'Music…'), () => this.elige({ pista: 'musica' }), { ic: 'musica' }), h('h3', T('Cambiar de estilo', 'Change style')),
      h('small', T('Se cambian la letra, los colores, el ritmo de las animaciones, los sonidos y la música. Lo que dices no se toca.', "Type, colours, motion, sounds and music change. What you say doesn't.")), galeria(e.id, (id) => { const { paleta, color_marca, ...r } = mio; this.guarda({ ...copia(this.m), estilo: Object.keys(r).length > 1 ? { ...r, id } : id }) }, { chica: true, prefiere: estado.perfil?.estilos || [] }))
  }

  // ---- limpiar
  async ve_limpiar() {
    this.dentro.replaceChildren(h('h2', T('Limpiar lo que sobra', 'Clean up')), h('p.suave-t', T('Escuchando…', 'Listening…')))
    const l = await intenta(() => pide(`limpieza/${this.id}?silencio=${this.silencio}`)); if (!l || this.solapa !== 'limpiar') return
    const N = { silencio: [T('Silencios', 'Silences'), 'reloj'], muletilla: [T('Muletillas (eh, bueno, o sea)', 'Filler words (um, like, you know)'), 'nota'], tartamudeo: [T('Palabras repetidas', 'Repeated words'), 'repite'], repetida: [T('Tomas falsas', 'Retakes'), 'cine'] }, va = new Set(['silencio', 'muletilla', 'repetida'].flatMap((k) => l[k].map((x) => x)))
    const total = () => [...va].reduce((a, x) => a + x.fin - x.en, 0), b = boton('', () => this.toca([{ que: 'tramos', rangos: [...va].map((x) => [x.en, x.fin]) }], { sel: null }).then(() => avisa(T('Limpio. Con Ctrl+Z vuelve todo.', 'Done. Ctrl+Z brings it all back.'))), { clase: 'principal', ic: 'escoba' }), pinta = () => { b.replaceChildren(icono('escoba'), h('span', va.size ? T(`Quitar ${va.size === 1 ? 'un trozo' : va.size + ' trozos'} · ${n1(total())} s`, `Remove ${va.size === 1 ? 'one bit' : va.size + ' bits'} · ${n1(total())} s`) : T('Nada que quitar', 'Nothing to remove'))); b.disabled = !va.size }
    const hay = Object.values(l).flat().length
    this.dentro.replaceChildren(...[h('h2', T('Limpiar lo que sobra', 'Clean up')), h('p.suave-t', hay ? T('Toca cualquiera para oírlo antes de quitarlo.', 'Tap any to hear it before removing it.') : T('Está limpio: no hay silencios largos, muletillas ni tomas falsas.', "It's clean: no long silences, fillers or retakes.")), this.num(T('Silencios de más de', 'Silences longer than'), this.silencio, { min: 0.15, max: 1, step: 0.05, def: 0.35, un: ' s' }, (v) => { this.silencio = v ?? 0.35; this.ve_limpiar() }), hay > 0 && b,
      ...Object.entries(N).filter(([k]) => l[k].length).map(([k, [t, ic]]) => { const todos = h('input', { type: 'checkbox', checked: l[k].every((x) => va.has(x)), onchange: (e) => { l[k].forEach((x) => (e.target.checked ? va.add(x) : va.delete(x))); cajas.forEach((c) => (c.checked = e.target.checked)); pinta() } }); const cajas = []
        return h('div.seccion', { style: { gap: '6px' } }, h('label.si-no', todos, icono(ic, 15), h('b', `${t} · ${l[k].length}`)), l[k].slice(0, 60).map((x) => { const c = h('input', { type: 'checkbox', checked: va.has(x), onchange: (e) => { e.target.checked ? va.add(x) : va.delete(x); pinta() } }); cajas.push(c); return h('div.si-no', { style: { paddingLeft: '4px' } }, c, h('button.suave', { type: 'button', style: { padding: '3px 8px' }, onclick: () => { this.ir(Math.max(0, x.en - 0.8)); this.di('play') } }, h('span', `${seg(x.en)}  ${k === 'silencio' ? `· ${n1(x.fin - x.en)} s` : '«' + x.t + '»'}`))) })) }),
      h('h3', T('La voz', 'The voice')), this.si(T('Quitar el ruido de fondo en todo el vídeo', 'Remove background noise from the whole video'), this.m.planos.filter((p) => p.clip && p.audio !== false).every((p) => p.limpiar) && this.m.planos.some((p) => p.clip), (v) => this.toca(this.m.planos.map((p, i) => p.clip && { que: 'cambia', ruta: ['planos', i], cambios: { limpiar: v || null } }).filter(Boolean)).then(() => this.a('limpiar')), T('Aire, eco, coches. El volumen y el tono ya se igualan solos.', 'Hiss, echo, traffic. Volume and tone are already evened out for you.'))].filter(Boolean))
    pinta()
  }

  // ---- notas
  ve_notas() {
    const guarda = () => intenta(() => pide('notas/' + this.id, { notas: this.notas })), texto = h('textarea.nueva-nota', { rows: 2, placeholder: T('Aquí el logo más grande y más tarde…', 'Bigger logo here, and later…'), onkeydown: (e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); mete() } } })
    const mete = async () => { if (!texto.value.trim()) return; this.notas.push({ t: this.t, texto: texto.value.trim(), hecha: false }); this.notas.sort((a, b) => a.t - b.t); await guarda(); this.pintaLado(); this.pinta(); $('.nueva-nota', this.dentro)?.focus() }
    const pend = this.notas.filter((n) => !n.hecha), anda = trabaja(this.id, 'notas')
    this.dentro.replaceChildren(...[h('h2', T('Notas para la IA', 'Notes for the AI')), h('p.suave-t', T('Ve parando donde veas algo y escríbelo. Cuando acabes, que las haga todas de una vez.', 'Pause wherever you spot something and write it down. When you finish, have them all done at once.')), h('div.seccion', { style: { gap: '8px' } }, texto, h('div.botones', boton(T(`Dejarla en ${seg(this.t)}`, `Leave it at ${seg(this.t)}`), mete, { ic: 'mas' }))),
      pend.length > 0 && boton(anda ? T('Haciéndolas…', 'Doing them…') : T(`Que la IA haga ${pend.length === 1 ? 'la nota' : 'las ' + pend.length + ' notas'}`, `Have the AI do ${pend.length === 1 ? 'the note' : 'all ' + pend.length}`), (e) => (estado.ia?.dentro ? intenta(async () => { await pide('pide', { tipo: 'notas', video: this.id, extra: '' }) }, e.currentTarget) : sinIA()), { clase: 'principal', ic: 'ia', disabled: anda }),
      ...this.notas.map((n) => h('div.nota' + (n.hecha ? '.hecha' : ''), h('button.t', { type: 'button', onclick: () => this.ir(n.t) }, seg(n.t)), h('span', n.texto), boton('', async () => { this.notas = this.notas.filter((x) => x !== n); await guarda(); this.pintaLado(); this.pinta() }, { ic: 'mal', titulo: T('Quitar', 'Remove'), clase: 'suave redondo' })))].filter(Boolean))
  }
  versiones() {
    const l = [...this.d.versiones].reverse().slice(0, 14); if (l.length < 2) return ''
    return h('details', { open: false }, h('summary', T(`Versiones anteriores · ${l.length}`, `Earlier versions · ${l.length}`)), l.map((v, k) => h('div.nota', h('b', { ia: 'IA', tú: T('Tú', 'You'), inicio: T('Al empezar', 'Start') }[v.quien] || v.quien), h('span', new Date(v.cuando * 1000).toLocaleTimeString(undefined, { hour: '2-digit', minute: '2-digit' }), h('small', { style: { display: 'block' } }, v.cambios[0]?.texto || '')), k > 0 && boton(T('Volver', 'Restore'), () => intenta(() => pide('version/' + this.id, { n: v.n })), { clase: 'suave' }))))
  }
}
