// Las preguntas: la primera vez, para conocer el canal; y antes de cada vídeo, para saber qué se quiere. Una por pantalla, y siempre se puede decir «elige tú».
import { $, T, L, h, icono, boton, pide, sube, estado, avisa, intenta, elige, campo, galeria, suelta, soloDeImagen, estiloDe, REDES, ventana, pesa, desdeElMovil } from '/web/comun.js'

/** lista: [{id, titulo, ayuda, hace(d, sigue), vale(d), si(d), corto(d)}] */
function pasos(hoja, lista, d, { acabar, salir, final, salta }) {
  let i = 0, repasando = false
  const visibles = () => lista.filter((p) => !p.si || p.si(d))
  const caja = h('div.entrevista')
  const ve = (k) => { i = Math.max(0, Math.min(visibles().length - 1, k)); pinta() }
  const sigue = async () => {
    const l = visibles(), p = l[i]
    if (p.vale && !p.vale(d)) { avisa(p.falta || T('Falta esto para poder seguir', 'I need this to go on')); return }
    if (p.sale) { const r = await intenta(() => p.sale(d), $('footer .principal', caja)); if (r === undefined || r === false) return }
    if (repasando) return ve(visibles().length - 1)
    if (i === visibles().length - 1) return intenta(() => acabar(d), $('footer .principal', caja))
    ve(i + 1)
  }
  const pinta = () => {
    const l = visibles(), p = l[i], ultimo = i === l.length - 1
    if (ultimo) repasando = false
    caja.replaceChildren(
      h('header', (i || salir) && boton('', () => (i ? ve(i - 1) : salir()), { ic: i ? 'atras' : 'mal', titulo: i ? T('Atrás', 'Back') : T('Cerrar', 'Close'), clase: 'redondo suave' }), h('div.hecho', h('i', { style: { width: ((i + 1) / l.length) * 100 + '%' } }))),
      h('section.paso', h('h1', L(p.titulo)), p.ayuda && h('p', L(p.ayuda)), p.hace(d, sigue, () => pinta(), (id) => { repasando = true; ve(visibles().findIndex((x) => x.id === id)) })),
      h('footer', !ultimo && salta && !repasando && i > l.findIndex((q) => q.id === salta) && boton(T('Lo demás, luego', 'Skip the rest for now'), () => ve(visibles().length - 1), { clase: 'suave' }), !ultimo && final && i > 0 && !repasando && boton(T('Decide tú el resto', 'You decide the rest'), () => ve(visibles().length - 1), { clase: 'suave', ic: 'ia' }), h('div.hueco'), !p.sinBoton && boton(ultimo ? final || T('Terminar', 'Finish') : repasando ? T('Hecho', 'Done') : T('Seguir', 'Next'), sigue, { clase: 'principal grande', ic: ultimo ? 'ia' : undefined })))
    const foco = caja.querySelector('textarea,input:not([type=file]):not([type=range]):not([type=checkbox])'); if (foco && !p.sinFoco) setTimeout(() => foco.focus(), 60)
    hoja.scrollTop = 0
  }
  caja.addEventListener('keydown', (e) => { if (e.key === 'Enter' && !e.shiftKey && (e.target.tagName !== 'TEXTAREA' || e.ctrlKey || e.metaKey) && e.target.tagName !== 'BUTTON') { e.preventDefault(); sigue() } })
  hoja.replaceChildren(caja); pinta()
}
const area = (d, k, marca, { grande = true, filas = 3 } = {}) => h('textarea' + (grande ? '.enorme' : ''), { rows: filas, placeholder: L(marca), value: d[k] || '', oninput: (e) => (d[k] = e.target.value) })
const linea = (d, k, marca, grande = true) => h('input' + (grande ? '.enorme' : ''), { placeholder: L(marca), value: d[k] || '', oninput: (e) => (d[k] = e.target.value) })
const chispas = (ops, pon) => h('div.fichitas', ops.map((o) => h('button', { type: 'button', style: { borderRadius: '99px', padding: '6px 13px', fontSize: '14px' }, onclick: () => pon(L(o)) }, L(o))))

// ---------------------------------------------------------------- opciones que salen en más de un sitio
export const OBJETIVOS = () => [['seguidores', T('Que me sigan', 'Get followers'), 'users', T('Llegar a gente nueva', 'Reach new people')], ['ventas', T('Vender', 'Sell'), 'shopping-bag', T('Un producto o un curso', 'A product or a course')], ['clientes', T('Conseguir clientes', 'Get clients'), 'handshake', T('Que me escriban', 'Have them reach out')], ['comunidad', T('Conversación', 'Conversation'), 'nota', T('Comentarios y comunidad', 'Comments and community')], ['marca', T('Que me conozcan', 'Be known'), 'estrella', T('Imagen y prestigio', 'Image and prestige')], ['ensenar', T('Enseñar', 'Teach'), 'libro', T('Que aprendan y lo guarden', 'So they learn and save it')]]
const FORMATOS = () => [['9:16', T('Vertical', 'Vertical'), 'smartphone', 'TikTok, Reels, Shorts'], ['16:9', T('Horizontal', 'Horizontal'), 'monitor', T('YouTube, web', 'YouTube, web')], ['4:5', T('Casi cuadrado', 'Portrait feed'), 'rectangle-vertical', T('Muro de Instagram', 'Instagram feed')], ['1:1', T('Cuadrado', 'Square'), 'square', T('LinkedIn, anuncios', 'LinkedIn, ads')]]
const TIEMPOS = () => [[15, T('Un chispazo', 'A spark'), null, '≈ 15 s'], [30, T('Corto', 'Short'), null, '≈ 30 s'], [45, T('Lo normal', 'Regular'), null, '≈ 45 s'], [75, T('Con calma', 'Unhurried'), null, '≈ 75 s'], [150, T('Largo', 'Long'), null, '2–3 min']]
const SALE = () => [['cara', T('Mi cara', 'My face'), 'persona', T('Hablo a cámara', 'I talk to camera')], ['voz', T('Solo mi voz', 'Just my voice'), 'micro', T('Encima de imágenes', 'Over footage')], ['manos', T('Mis manos', 'My hands'), 'manos', T('O mi pantalla, sin cara', 'Or my screen, no face')], ['nada', T('Nada', 'Nothing'), 'prohibido', T('Voz de IA y gráficos', 'AI voice and graphics')]]
export const RITMOS = () => ({ tranquilo: T('Tranquilo', 'Calm'), vivo: T('Vivo', 'Lively'), frenetico: T('Frenético', 'Frantic') })
const paso = {
  estilo: (de) => ({ id: 'estilo', titulo: ['¿Con qué estilo?', 'Which style?'], ayuda: ['Cada uno cambia la letra, los colores, el ritmo, las transiciones, la música y los sonidos. Pasa por encima para verlo.', 'Each one changes type, colours, pace, transitions, music and sound. Hover to see it move.'], hace: (d) => comoUnoSuyo(d), corto: (d) => (d.serie ? T(`Como «${suyo(d.serie)?.titulo || d.serie}»`, `Like “${suyo(d.serie)?.titulo || d.serie}”`) : d.estilo && d.estilo !== 'auto' ? L(estiloDe(d.estilo)?.nombre) : T('Lo elige la IA', 'AI chooses')), nombre: ['Estilo', 'Style'], ...de }),
  formato: () => ({ id: 'formato', titulo: ['¿Dónde va a salir y cuánto dura?', 'Where will it go, and how long is it?'], hace: (d) => [elige(FORMATOS(), d.formato, (v) => (d.formato = v), { clase: 'tarjetas' }), elige(TIEMPOS(), d.duracion, (v) => (d.duracion = v), { clase: 'tarjetas' })], corto: (d) => `${d.formato} · ≈ ${d.duracion} s`, nombre: ['Formato', 'Format'] }),
  detalles: () => ({ id: 'detalles', titulo: ['¿Algún detalle?', 'Any details?'], ayuda: ['Nada de esto hace falta. Lo que dejes en blanco lo decido yo.', "None of this is needed. I'll decide whatever you leave blank."], sinFoco: true, nombre: ['Detalles', 'Details'],
    corto: (d) => [RITMOS()[d.ritmo], d.cta, d.incluye, d.evita].filter(Boolean).join(' · ').slice(0, 80) || T('Los que diga la IA', 'Up to the AI'),
    hace: (d) => h('div.dos',
      campo(T('Ritmo', 'Pace'), elige([['', T('Elige tú', 'You choose')], ...Object.entries(RITMOS())], d.ritmo || '', (v) => (d.ritmo = v))),
      campo(T('Música', 'Music'), elige([['', T('Elige tú', 'You choose')], ['suave', T('De fondo, suave', 'Soft background')], ['protagonista', T('Que se note', 'Make it stand out')], ['ninguna', T('Sin música', 'No music')]], d.musica || '', (v) => (d.musica = v))),
      campo(T('Subtítulos', 'Subtitles'), elige([['', T('Elige tú', 'You choose')], ['palabra a palabra', T('Palabra a palabra', 'Word by word')], ['limpios', T('Discretos', 'Discreet')], ['frases', T('Frases enteras, en una franja', 'Full sentences, on a strip')], ['sin', T('Sin subtítulos', 'None')]], d.subtitulos || '', (v) => (d.subtitulos = v))),
      campo(T('¿Qué se pide al final?', 'What do we ask at the end?'), linea(d, 'cta', estado.perfil?.cta || ['Sígueme, comenta, entra en la web…', 'Follow me, comment, visit the site…'], false)),
      campo(T('Tiene que salir sí o sí', 'It must include'), area(d, 'incluye', ['Un dato, una frase, un plano…', 'A fact, a line, a shot…'], { grande: false, filas: 2 })),
      campo(T('Que no salga', 'It must not include'), area(d, 'evita', ['Lo que quieras evitar', 'Anything to avoid'], { grande: false, filas: 2 }))) }),
  forma: () => ({ id: 'forma', titulo: ['¿Cómo lo contamos?', 'How do we tell it?'], ayuda: ['El orden en el que pasan las cosas es lo que hace que alguien se quede. Si no lo tienes claro, lo decido yo.', "The order things happen in is what makes people stay. If you're not sure, I'll decide."], nombre: ['Forma', 'Shape'], corto: (d) => cat?.formas[d.forma] ? L(cat.formas[d.forma].nombre) : T('La elige la IA', 'AI chooses'), hace: (d) => formas(d) }),
  objetivo: () => ({ id: 'objetivo', titulo: ['¿Qué quieres conseguir con él?', 'What should it achieve?'], hace: (d, sigue) => elige(OBJETIVOS(), d.objetivo, (v) => { d.objetivo = v; setTimeout(sigue, 180) }, { clase: 'tarjetas' }), corto: (d) => OBJETIVOS().find((o) => o[0] === d.objetivo)?.[1], nombre: ['Para qué', 'Goal'] }),
  voz: () => ({ id: 'voz', titulo: ['¿Quién lo cuenta?', 'Who tells it?'], ayuda: ['Voces hechas en tu ordenador, sin pagar ni mandar nada fuera. Dale al play para oírlas.', 'Voices made on your computer: nothing to pay, nothing sent out. Press play to hear them.'], nombre: ['Voz', 'Voice'], corto: (d) => (d.voz ? d.voz[0].toUpperCase() + d.voz.slice(1) : T('La elige la IA', 'AI chooses')), hace: (d) => voces(d) }),
}
const suyo = (id) => estado.tablero.find((v) => v.id === id)
/** La galería de estilos y, si ya tiene vídeos montados, hacer otro con el mismo formato que uno de ellos. */
function comoUnoSuyo(d) {
  const hay = estado.tablero.filter((v) => v.montaje && v.id !== d.video && !v.version_de), van = [...hay.filter((v) => v.final), ...hay.filter((v) => !v.final)].slice(0, 12)
  let pinta = () => {}
  const g = galeria(d.serie ? 'serie' : d.estilo || 'auto', (v) => { d.estilo = v; d.serie = ''; pinta() }, { auto: true, prefiere: estado.perfil?.estilos || [] })
  if (!van.length) return g
  const fila = h('div.suyos'); pinta = () => fila.replaceChildren(...van.map((v) => h('button' + (d.serie === v.id ? '.si' : ''), { type: 'button', title: v.titulo, 'aria-pressed': String(d.serie === v.id), onclick: () => { d.serie = d.serie === v.id ? '' : v.id; d.estilo = 'auto'; g.pon(d.serie ? 'serie' : 'auto'); pinta() } }, v.portada || v.mini ? h('img', { src: v.portada || v.mini, alt: '', loading: 'lazy' }) : h('div.nada', icono('montar', 22)), h('small', v.titulo))))
  pinta()
  return h('div.seccion', h('div', h('b', T('Como uno tuyo', 'Like one of yours')), h('p.suave-t', T('Mismo estilo, arranque, música y cierre, con otra historia: así se hace una serie.', 'Same style, opening, music and ending with a new story: that is how you build a series.'))), fila, h('b', T('O con un estilo', 'Or pick a style')), g)
}
/** Las formas de contar un vídeo. Al elegir una, se ve por dónde va a pasar. */
function formas(d) {
  const n = h('div.formas'); let todas = false
  const pinta = async () => {
    const f = (await catalogo()).formas, g = d.estilo && d.estilo !== 'auto' ? estiloDe(d.estilo) : null, ids = Object.keys(f)
    const van = (x) => (g ? (x.estilos.includes(g.id) ? 2 : 0) + (x.grupos.includes(g.grupo) ? 1 : 0) : 0) + (Math.abs(Math.log((d.duracion || 45) / Math.sqrt(x.dura[0] * x.dura[1]))) < 0.75 ? 0.5 : 0)
    ids.sort((a, b) => van(f[b]) - van(f[a])); let l = todas ? ids : ids.slice(0, 7); if (d.forma && f[d.forma] && !l.includes(d.forma)) l = [d.forma, ...l.slice(0, 6)]
    const x = f[d.forma]; let de = 0
    n.replaceChildren(...[
      elige([['', T('Que lo decida la IA', 'Let the AI decide'), 'ia', T('Según lo que cuentes y tus clips', 'Based on your story and clips')], ...l.map((k) => [k, L(f[k].nombre), f[k].icono, L(f[k].lema)])], f[d.forma] ? d.forma : '', (v) => { d.forma = v; pinta() }, { clase: 'tarjetas' }),
      !todas && ids.length > l.length && boton(T(`Ver las ${ids.length}`, `See all ${ids.length}`), () => { todas = true; pinta() }, { clase: 'suave', ic: 'mas' }),
      x && h('div.camino', x.pasos.map((p, i) => { const w = p.hasta - de; de = p.hasta; return h('div', { style: { flex: `${w} 1 0` }, title: p.que }, h('i'), h('b', p[T('es', 'en')]), h('small', `${Math.max(1, Math.round((w * (d.duracion || 45)) / 100))} s`)) }))].filter(Boolean))
  }
  pinta(); return n
}
let sonando
function voces(d) {
  const n = h('div.rejilla', { style: { gridTemplateColumns: 'repeat(auto-fill,minmax(230px,1fr))' } })
  const pinta = async () => {
    const cat = await catalogo()
    n.replaceChildren(...[['', [T('Elige tú', 'You choose'), T('La que mejor le vaya', 'Whichever fits best')]], ...Object.entries(cat.voces)].map(([k, v]) => h('div.tarea', { style: { cursor: 'pointer', borderColor: (d.voz || '') === k ? 'var(--acento)' : '' }, onclick: () => { d.voz = k; pinta() } },
      k ? boton('', (e) => { e.stopPropagation(); oye(`/api/voz?voz=${k}&idioma=${estado.perfil?.idioma || 'es'}`, e.currentTarget) }, { ic: 'play', clase: 'redondo', titulo: T('Oír', 'Listen') }) : icono('ia', 24), h('div', h('b', k ? k[0].toUpperCase() + k.slice(1) : v[0]), h('p', k ? T(v[0], v[1]) : v[1])))))
  }
  pinta()
  return n
}
export function oye(url, b) {
  if (sonando) { sonando.pause(); const igual = sonando.b === b; sonando.b?.replaceChildren(icono('play')); sonando = null; if (igual) return }
  const a = new Audio(url); a.b = b; sonando = a; b.classList.add('pensando')
  a.oncanplay = () => { b.classList.remove('pensando'); b.replaceChildren(icono('parar')) }
  a.onended = () => { b.replaceChildren(icono('play')); sonando = null }; a.onerror = () => { b.classList.remove('pensando'); avisa(T('Todavía no se puede oír', "Can't play it yet"), { mal: true }) }
  a.play().catch(() => {})
}
let cat; export const catalogo = async () => (cat ??= await pide('catalogo'))

// ---------------------------------------------------------------- la primera vez
export function bienvenida(hoja, listo) {
  const p = estado.perfil || {}, d = { formato: '9:16', duracion: 45, ...p, redes: { ...(p.redes || {}) }, estilos: [...(p.estilos || [])], tono: [...(p.tono || [])] }
  const lista = [
    { id: 'idioma', titulo: ['Hola · Hello', 'Hola · Hello'], ayuda: ['¿En qué idioma hablamos? · Which language shall we use?', '¿En qué idioma hablamos? · Which language shall we use?'], sinBoton: true, si: () => !estado.idioma, hace: () => elige([['es', 'Español', 'mundo', 'La app y la IA, en español'], ['en', 'English', 'mundo', 'The app and the AI, in English']], null, (v) => intenta(async () => { await pide('ordenador', { idioma: v }); estado.idioma = v; d.idioma = v; bienvenida(hoja, listo) }), { clase: 'tarjetas' }) },
    { id: 'nombre', titulo: ['¿Cómo se llama tu canal?', "What's your channel called?"], ayuda: ['O tu marca, o tu nombre. Unas preguntas rápidas y lo dejo todo a tu gusto: solo se hace una vez.', "Or your brand, or your name. A few quick questions and everything will be set up your way. You'll only do this once."], vale: (x) => x.nombre?.trim(),
      hace: (x) => [linea(x, 'nombre', ['Cocina sin prisa', 'Slow Kitchen']), campo(T('¿Tienes web? Saco de ahí tu logo y tus colores', "Got a website? I'll take your logo and colours from it"), linea(x, 'web', 'https://', false))],
      sale: async (x) => { if (!estado.canal) { await pide('canal', { nombre: x.nombre, nuevo: true }); estado.canal = 'si' } await pide('perfil', { nombre: x.nombre, web: x.web || '', idioma: x.idioma || estado.idioma }); if (x.web && x.web.length > 8 && x.webvista !== x.web) { x.webvista = x.web; try { x.vista = await pide('marcaweb', { url: x.web }) } catch (e) { x.vista = null; avisa(e.message, { mal: true }) } } return true } },
    { id: 'marca', titulo: ['Tu marca', 'Your brand'], ayuda: ['Los colores se usan en los estilos que lo piden. Si no tienes, sáltatelo.', 'Colours are used in the styles that call for them. Skip it if you have none.'], sinFoco: true, hace: (x, _, repinta) => marcaDe(x, repinta), sale: async (x) => { if (x.color) await pide('marca', { nombre: x.nombre, color: x.color, color2: x.color2 || '', web: x.web || '' }); return true } },
    { id: 'que', titulo: ['¿De qué hablas?', 'What do you talk about?'], ayuda: ['Como se lo contarías a un amigo. Cuanto más concreto, mejor me salen las ideas.', 'The way you would tell a friend. The more specific, the better my ideas.'], vale: (x) => x.que?.trim(), hace: (x, _, r) => [area(x, 'que', ['Enseño a cocinar rico con cuatro cosas de la nevera a gente que llega cansada a casa', 'I teach tired people to cook something great with whatever is in the fridge']), chispas([['Cocina', 'Cooking'], ['Fitness', 'Fitness'], ['Finanzas', 'Finance'], ['Tecnología', 'Tech'], ['Historia', 'History'], ['Moda', 'Fashion'], ['Mi negocio', 'My business'], ['Viajes', 'Travel'], ['Coches', 'Cars'], ['Videojuegos', 'Gaming'], ['Psicología', 'Psychology']], (t) => { x.nicho = t; x.que = x.que?.trim() ? x.que : t + ': '; r() })] },
    { id: 'publico', titulo: ['¿Para quién?', 'Who is it for?'], ayuda: ['Imagina a una sola persona viéndolo.', 'Picture one single person watching.'], vale: (x) => x.publico?.trim(), hace: (x) => area(x, 'publico', ['Gente de 25 a 40 que trabaja mucho y cree que no sabe cocinar', "People aged 25 to 40 who work a lot and think they can't cook"], { filas: 2 }) },
    { id: 'objetivo', titulo: ['¿Qué buscas con tus vídeos?', 'What do you want from your videos?'], hace: (x, sigue) => elige(OBJETIVOS(), x.objetivo, (v) => { x.objetivo = v; setTimeout(sigue, 180) }, { clase: 'tarjetas' }) },
    { id: 'tono', titulo: ['¿Cómo hablas?', 'How do you sound?'], ayuda: ['Elige los que quieras.', 'Pick as many as you like.'], hace: (x) => elige([['cercano', T('Cercano', 'Warm')], ['experto', T('Experto', 'Expert')], ['divertido', T('Divertido', 'Funny')], ['elegante', T('Elegante', 'Elegant')], ['directo', T('Directo', 'Direct')], ['emotivo', T('Emotivo', 'Emotional')], ['provocador', T('Provocador', 'Provocative')], ['tranquilo', T('Tranquilo', 'Calm')]], x.tono, (v) => (x.tono = v), { varios: true }) },
    { id: 'sale', titulo: ['¿Qué se ve de ti?', 'What do we see of you?'], hace: (x, sigue) => elige(SALE(), x.sale, (v) => { x.sale = v; setTimeout(sigue, 180) }, { clase: 'tarjetas' }) },
    { id: 'redes', titulo: ['¿Dónde publicas?', 'Where do you post?'], ayuda: ['Solo el nombre de usuario. No hace falta ninguna contraseña.', 'Just the username. No passwords needed.'], hace: (x) => h('div.dos', Object.entries(REDES).slice(0, 8).map(([k, n]) => campo(n, h('input', { placeholder: '@', value: x.redes[k] || '', oninput: (e) => (x.redes[k] = e.target.value) })))) },
    { id: 'formato', titulo: ['¿Cómo son tus vídeos casi siempre?', 'What are your videos usually like?'], ayuda: ['Luego se puede cambiar en cada uno.', 'You can change it for each one.'], hace: (x) => [elige(FORMATOS(), x.formato, (v) => (x.formato = v), { clase: 'tarjetas' }), elige(TIEMPOS(), x.duracion, (v) => (x.duracion = v), { clase: 'tarjetas' })] },
    { id: 'estilos', titulo: ['¿Cuáles te gustan?', 'Which ones do you like?'], ayuda: ['Marca los que te peguen. Serán los primeros que te proponga.', "Pick the ones that feel like you. I'll suggest those first."], hace: (x) => variosEstilos(x) },
    { id: 'nunca', titulo: ['¿Algo que no pueda salir nunca?', 'Anything that must never appear?'], ayuda: ['Se tiene en cuenta en todos los vídeos. Si no hay nada, sigue.', "It applies to every video. If there's nothing, move on."], hace: (x) => [area(x, 'nunca', ['La cara de mis hijos, la dirección de casa, palabrotas…', "My kids' faces, my home address, swearing…"], { filas: 2 }), campo(T('¿Qué pides al final de tus vídeos?', 'What do you ask at the end of your videos?'), linea(x, 'cta', ['Sígueme para más', 'Follow for more'], false))] },
    { id: 'solo', titulo: ['¿Qué hago yo por mi cuenta?', 'What should I do on my own?'], ayuda: ['Mientras la app esté abierta. Publicar, nunca: eso siempre lo decides tú.', "While the app is open. I'll never publish: that's always your call."], sinFoco: true, hace: (x) => h('div.caja', [['auto.ideas', T('Traerte ideas nuevas cada lunes', 'Bring you fresh ideas every Monday')], ['auto.montar', T('Ponerme a montar en cuanto un vídeo tenga todos sus clips', 'Start editing as soon as a video has all its clips')], ['auto.numeros', T('Recoger tus estadísticas, cuando conectes las redes', 'Collect your stats once you connect your accounts')]].map(([k, t]) => h('label.si-no', h('input', { type: 'checkbox', checked: x[k] ?? k === 'auto.ideas', onchange: (e) => (x[k] = e.target.checked) }), t))) },
    { id: 'ordenador', titulo: ['Por último, tu ordenador', 'Last thing: your computer'], ayuda: ['Todo se hace aquí dentro: tus vídeos no se suben a ningún sitio.', 'Everything happens in here: your videos are not uploaded anywhere.'], sinFoco: true, hace: () => ordenador() },
  ]
  pasos(hoja, lista, d, { salta: 'publico', salir: estado.canal && estado.perfil?.que ? () => (location.hash = '#/marca') : null, acabar: async (x) => {
    const claves = ['nombre', 'web', 'que', 'nicho', 'publico', 'objetivo', 'tono', 'sale', 'redes', 'formato', 'duracion', 'estilos', 'nunca', 'cta', 'auto.ideas', 'auto.montar', 'auto.numeros']
    x['auto.ideas'] ??= true
    await pide('perfil', Object.fromEntries(claves.filter((k) => x[k] !== undefined && x[k] !== null).map((k) => [k, x[k]])))
    await pide('ordenador', { listo: true })
    const s = await pide('sistema'), hayIdeas = (await pide('ideas')).length
    if (s.find((y) => y.id === 'claude')?.ok && !hayIdeas) await pide('pide', { tipo: 'nicho', extra: '' })
    await listo()
  } })
}
function variosEstilos(x) {
  const n = h('div.con-filtros'), pinta = () => {
    const g = galeria(null, (id) => { x.estilos = x.estilos.includes(id) ? x.estilos.filter((k) => k !== id) : [...x.estilos, id]; marca() })
    n.replaceChildren(g)
    const marca = () => { const ids = estado.estilos; g.querySelectorAll('.estilo').forEach((b) => { const e = ids.find((y) => L(y.nombre) === b.querySelector(':scope > b').textContent); b.classList.toggle('si', x.estilos.includes(e?.id)) }) }
    new MutationObserver(marca).observe(g.querySelector('.galeria'), { childList: true }); marca()
  }
  pinta(); return n
}
/** Logo y colores: de la web, de un archivo o a mano */
export function marcaDe(x, repinta) {
  const cols = [...new Set([...(x.vista?.colores || []), ...(x.colores || [])])].slice(0, 10)
  const usa = (m) => { x.logo = m.logo; x.colores = m.colores; x.color ||= m.colores?.[0]; x.color2 ||= m.colores?.[1]; repinta() }
  const color = (k, t) => campo(t, h('div.botones', h('input', { type: 'color', value: x[k] || '#d9ff2b', style: { width: '58px', height: '44px', padding: '4px' }, onchange: (e) => { x[k] = e.target.value; repinta() } }), h('div.muestras-color', cols.map((c) => h('button' + (x[k] === c ? '.si' : ''), { type: 'button', title: c, onclick: () => { x[k] = c; repinta() } }, h('i', { style: { background: c, borderRadius: '6px', width: '26px' } }))))))
  const logos = x.vista?.logos?.length ? h('div.botones', x.vista.logos.slice(0, 5).map((l) => h('button', { type: 'button', style: { padding: '8px', background: '#8a8a8a' }, onclick: () => intenta(async () => usa(await pide('usalogo', { ruta: l }))) }, h('img', { src: l, alt: 'logo', style: { height: '44px', maxWidth: '130px' } })))) : ''
  return h('div.dos', h('div.caja', h('h3', 'Logo'), x.logo && h('img', { src: x.logo, alt: '', style: { maxHeight: '90px', maxWidth: '100%', justifySelf: 'center', background: '#888', padding: '10px', borderRadius: '10px' } }),
    logos, suelta(T('Pon aquí tu logo', 'Drop your logo here'), (fs) => fs[0] && intenta(async () => usa(await sube({ nombre: fs[0].name, para: 'logo' }, fs[0]))), { varios: false, acepta: 'image/*', ic: 'portada', sub: T('Mejor con fondo transparente', 'Transparent background is best') })),
    h('div.caja', h('h3', T('Colores', 'Colours')), color('color', T('El principal', 'Main')), color('color2', T('El segundo', 'Second'))))
}
export function ordenador() {
  const n = h('div.seccion', h('p.suave-t', T('Mirando…', 'Checking…')))
  const mira = async () => {
    const l = await intenta(() => pide('sistema')); if (!l) return
    n.replaceChildren(...l.map((s) => h('div.tarea', icono(s.ok ? 'bien' : 'aviso', 22), h('div', h('b', s.nombre), h('p', s.para)), !s.ok && boton(s.boton || T('Cómo se arregla', 'How to fix it'), (e) => intenta(async () => { avisa((await pide('instalar', { que: s.id })).que); setTimeout(mira, 6000) }, e.currentTarget), { clase: 'principal' }))), boton(T('Mirar otra vez', 'Check again'), mira, { clase: 'suave', ic: 'otra' }))
  }
  mira(); return n
}

// ---------------------------------------------------------------- antes de cada vídeo
const TIPOS = () => ({
  clips: [T('Cuéntame qué has grabado', 'Tell me what you filmed'), T('He grabado', "I've filmed")], idea: [T('¿Qué idea tienes?', "What's the idea?"), T('Tengo una idea', 'I have an idea')], ia: [T('¿De qué lo hago?', 'What should it be about?'), T('Hazlo tú', 'You make it')],
  largo: [T('Suelta aquí el vídeo largo', 'Drop the long video here'), T('Vídeo largo', 'Long video')], copia: [T('Suelta un vídeo que te guste', 'Drop a video you like'), T('Copiar un estilo', 'Copy a style')],
})
export function entrevista(hoja, tipo) {
  const semilla = Object.fromEntries(Object.entries(estado.semilla || {}).filter(([, v]) => v !== undefined && v !== null && v !== '')); estado.semilla = null
  const p = estado.perfil, d = { tipo, estilo: 'auto', formato: p.formato, duracion: p.duracion, objetivo: p.objetivo, subidos: [], sale: p.sale === 'nada' ? 'voz' : p.sale, cuantos: 5, ...semilla }
  let creando
  const corta = (t, n) => (t.length <= n ? t : t.slice(0, n).replace(/\s+\S*$/, '') + '…'), suya = () => d.cuenta?.trim().split(/[.\n:]/)[0].trim() // un nombre a medias se nota que lo es
  const asegura = () => (creando ??= pide('nuevo', { titulo: corta(suya() || T('Vídeo nuevo', 'New video'), 60), tipo: tipo === 'copia' ? 'clips' : tipo }).then((r) => (d.video = r.id)))
  const lista_ = h('div.subiendo')
  const mete = async (fs, para) => {
    const l = soloDeImagen(fs); if (!l.length) return avisa(T('Eso no es un vídeo, una foto, un audio ni un modelo 3D', "That isn't a video, a photo, audio or a 3D model"), { mal: true })
    const v = para ? null : await intenta(asegura); if (!para && !v) return
    await Promise.all(l.map(async (f) => {
      const barra = h('i'), fila = h('div.subida', h('span', f.name), h('small', pesa(f.size)), barra); lista_.append(fila); d.pendientes = (d.pendientes || 0) + 1
      try { const r = await sube(para ? { nombre: f.name, para } : { video: v, nombre: f.name }, f, (x) => (barra.style.width = x * 100 + '%')); barra.style.width = '100%'; fila.lastChild.previousSibling.replaceChildren(icono('bien', 15)); d.subidos.push(r); if (para) d.referencia = r } catch (e) { fila.remove(); avisa(`${f.name}: ${e.message}`, { mal: true }) } finally { d.pendientes-- }
    }))
  }
  /** Los clips que entran solos en este vídeo, desde el móvil, mientras se responde */
  const cuantos = h('p'), llegan = async () => {
    if (!hoja.contains(caja_())) return removeEventListener('vc:tablero', llegan)
    if (!d.video || d.pendientes) return
    const n = await pide('video/' + d.video).catch(() => null)
    for (const x of [...(n?.clips || []), ...(n?.figuras || [])]) if (!d.subidos.some((y) => y.nombre === x.nombre)) { d.subidos.push(x); lista_.append(h('div.subida', h('span', x.nombre), h('small', icono('bien', 15)), h('i', { style: { width: '100%' } }))) }
    if (d.subidos.length) cuantos.replaceChildren(h('b', T(`Tengo ${d.subidos.length}. ¿Alguno más?`, `Got ${d.subidos.length}. Any more?`)))
  }
  const caja_ = () => $('.entrevista', hoja), movil = async () => { const v = await intenta(asegura); if (!v) return; const w = await intenta(() => desdeElMovil(v, T('Eliges los clips y llegan solos aquí.', 'Pick your clips and they land here.'), cuantos, h('div.botones', boton(T('Ya están todos', "That's all of them"), () => w.cierra(), { clase: 'principal' })))) }
  if (tipo !== 'copia') {
    addEventListener('vc:tablero', llegan)
    // Si se va sin haber dado ni un clip, no queda un vídeo vacío en la lista
    addEventListener('hashchange', () => { if (d.video && !d.hecho && !semilla.video && !d.subidos.length && !d.pendientes) pide('borra/' + d.video, {}).catch(() => {}) }, { once: true })
  }
  const subida = (que, sub, para, opcional) => ({ id: 'subir', titulo: que, ayuda: sub, vale: opcional ? undefined : () => d.subidos.length || d.pendientes, falta: T('Suelta antes algún archivo', 'Drop a file first'), nombre: opcional ? ['Material tuyo', 'Your material'] : ['Clips', 'Clips'], corto: () => (opcional && !d.subidos.length ? T('Nada: lo dibujo yo', "None: I'll draw it") : d.subidos.length === 1 ? T('1 archivo', '1 file') : T(`${d.subidos.length} archivos`, `${d.subidos.length} files`)), hace: () => [suelta(T('Suelta aquí los archivos', 'Drop your files here'), (fs) => mete(fs, para), { ...(para ? { acepta: 'video/*,.mov,.mkv', varios: false } : tipo === 'largo' ? { acepta: 'video/*,audio/*,.mov,.mkv' } : {}), sub: para ? T('O pulsa para buscarlo. Vale una grabación de pantalla del móvil.', 'Or click to browse. A screen recording from your phone will do.') : tipo === 'largo' ? T('O pulsa para buscarlo. Si grabaste con varias cámaras o un micro aparte, suéltalo todo: lo cuadro yo.', "Or click to browse. If you filmed with several cameras or a separate mic, drop it all: I'll sync it.") : opcional ? T('Fotos, vídeos, una canción, un modelo 3D de tu producto (.glb, .stl)…', 'Photos, videos, a song, a 3D model of your product (.glb, .stl)…') : T('O pulsa para buscarlos. Vídeos, fotos, audios y modelos 3D.', 'Or click to browse. Videos, photos, audio and 3D models.') }), !para && h('div.botones', boton(T('Los tengo en el móvil', "They're on my phone"), movil, { ic: 'movil' })), lista_] })
  const cuenta = (titulo, ayuda, marca, vale = true) => ({ id: 'cuenta', titulo, ayuda, vale: vale ? () => d.cuenta?.trim() : undefined, hace: () => area(d, 'cuenta', marca, { filas: 4 }), corto: () => (d.cuenta || '—').slice(0, 90), nombre: ['De qué va', 'About'] })
  const arranca = { id: 'arranca', titulo: ['Así lo voy a hacer', "Here's the plan"], ayuda: ['Toca lo que quieras cambiar.', 'Tap anything to change it.'], sinFoco: true, hace: (x, _, repinta, ir) => {
    return [h('div.resumen', lista.filter((q) => q.corto).map((q) => h('button', { type: 'button', onclick: () => ir(q.id) }, h('span', h('small', L(q.nombre)), h('b', String(q.corto(d) || '—')))))), tipo !== 'copia' && tipo !== 'largo' && tipo !== 'idea' && elige([['antes', T('Enséñame antes tres maneras de contarlo', 'Show me three ways to tell it first'), 'lista', T('Eliges una y la monto. Es lo que mejor sale.', 'Pick one and I edit it. This gives the best results.')], ['ya', T('Móntalo directamente', 'Just edit it'), 'rayo', T('Lo decido yo todo.', "I'll decide everything.")]], d.modo || (estado.perfil['auto.preguntar'] ? 'antes' : 'ya'), (v) => (d.modo = v), { clase: 'tarjetas' })]
  } }
  const lista = {
    clips: () => [subida(['Suelta tus clips', 'Drop your clips'], ['Todos los que tengas, sin ordenar ni cortar. Yo los miro, los escucho y me quedo con lo bueno.', "All of them, no need to sort or trim. I'll watch them, listen, and keep the good parts."]), cuenta(['¿De qué va y qué quieres que pase?', 'What is it about, and what should happen?'], ['Dos frases bastan. Si lo dejas en blanco, lo saco de los clips.', "Two sentences are enough. Leave it blank and I'll work it out from the clips."], ['Pruebo el patinete más barato de Amazon y se rompe a los diez minutos. Que dé risa.', 'I test the cheapest scooter on Amazon and it breaks in ten minutes. Make it funny.'], false), paso.objetivo(), paso.estilo(), paso.formato(), paso.forma(), paso.detalles(), arranca],
    idea: () => [cuenta(['¿Qué quieres contar?', 'What do you want to tell?'], ['Suéltalo como te salga. Yo lo convierto en un guion con los planos que tienes que grabar.', "Just say it as it comes. I'll turn it into a script with the shots you need."], ['Por qué dejé mi trabajo fijo para hacer pan', 'Why I left a steady job to bake bread']), paso.objetivo(), { id: 'sale', titulo: ['¿Qué puedes grabar?', 'What can you film?'], hace: (x, sigue) => elige(SALE().slice(0, 3), d.sale, (v) => { d.sale = v; setTimeout(sigue, 180) }, { clase: 'tarjetas' }), corto: () => SALE().find((s) => s[0] === d.sale)?.[1], nombre: ['Se ve', 'On screen'] }, paso.estilo(), paso.formato(), paso.forma(), paso.detalles(), arranca],
    ia: () => [cuenta(['¿De qué lo hago?', 'What should I make it about?'], ['Un tema, una noticia, un texto pegado o un enlace. Lo hago entero: guion, voz, dibujos, mapas, datos y música.', 'A topic, a story, some pasted text or a link. I do it all: script, voice, drawings, maps, data and music.'], ['La primera vuelta al mundo: salieron 239 y volvieron 18', 'The first trip around the world: 239 left, 18 came back']), subida(['¿Tienes algo que deba salir?', 'Anything that should be in it?'], ['Tu producto, tu logo, una foto antigua… Si no tienes nada, sigue: lo dibujo todo yo.', "Your product, your logo, an old photo… If you have nothing, just go on: I'll draw it all."], null, true), paso.objetivo(), paso.estilo(), paso.voz(), paso.formato(), paso.forma(), paso.detalles(), arranca],
    largo: () => [subida(['Suelta el vídeo largo', 'Drop the long video'], ['Un directo, un pódcast, una charla, un vídeo de YouTube tuyo. Saco los trozos que funcionan solos.', "A stream, a podcast, a talk, a YouTube video of yours. I'll pull out the parts that stand on their own."]), { id: 'cuantos', titulo: ['¿Cuántos cortos saco?', 'How many shorts?'], hace: () => [elige([[3, '3'], [5, '5'], [8, '8'], [12, '12'], [0, T('Todos los que valgan', 'As many as are good')]], d.cuantos, (v) => (d.cuantos = v)), campo(T('¿Buscas algo en concreto?', 'Looking for something specific?'), area(d, 'cuenta', ['Los momentos en que hablamos de dinero', 'The moments where we talk about money'], { grande: false, filas: 2 }))], corto: () => d.cuantos || T('Los que valgan', 'As many as are good'), nombre: ['Cuántos', 'How many'] }, paso.estilo(), paso.formato(), arranca],
    copia: () => [subida(['Suelta un vídeo que te guste', 'Drop a video you like'], ['Lo estudio (ritmo, letras, colores, cortes, sonido) y te hago un estilo parecido, tuyo. No copio lo que dice ni sus imágenes.', "I'll study it (pace, type, colours, cuts, sound) and make you a similar style of your own. I don't copy its words or footage."], 'referencia'), { id: 'cuenta', titulo: ['¿Qué es lo que te gusta de él?', 'What do you like about it?'], ayuda: ['Así acierto con lo importante.', 'So I get the important part right.'], hace: () => [area(d, 'cuenta', ['El ritmo y cómo salen las letras', 'The pace and how the words come in']), campo(T('Ponle nombre a tu estilo', 'Name your style'), linea(d, 'nombre_estilo', ['Mi estilo', 'My style'], false))], corto: () => (d.cuenta || T('Todo', 'Everything')).slice(0, 80), nombre: ['Qué copio', 'What to copy'] }, { ...arranca, titulo: ['Me pongo a estudiarlo', "I'll study it"], ayuda: ['Tarda unos minutos. Cuando acabe, tendrás el estilo en la galería.', "It takes a few minutes. When it's done, the style will be in your gallery."] }],
  }[tipo]()
  if (d.video) lista.shift() // ya tiene los clips subidos
  pasos(hoja, lista, d, { final: { clips: T('Empezar', 'Start'), idea: T('Escribe el guion', 'Write the script'), ia: T('Empezar', 'Start'), largo: T('Sacar los cortos', 'Cut the shorts'), copia: T('Estudiarlo', 'Study it') }[tipo], salir: () => { history.length > 1 ? history.back() : (location.hash = '#/inicio') }, acabar: async () => {
    if (d.pendientes) return avisa(T('Espera a que acaben de subir los archivos', 'Wait for the files to finish uploading'))
    const ia = estado.ia?.dentro || (await pide('sistema')).find((y) => y.id === 'claude')?.ok
    if (tipo === 'copia') {
      if (!ia) return sinIA()
      await pide('pide', { tipo: 'referencia', extra: `el vídeo está en \`${d.referencia.ruta.replace('/_t/', '.cache/').replace('/_c/', '')}\`. Lo que le gusta: ${d.cuenta || 'todo'}. Nombre del estilo: «${d.nombre_estilo || 'Mi estilo'}».` })
      avisa(T('Me pongo a ello. Lo ves a la derecha.', "On it. You'll see it on the right.")); location.hash = '#/inicio'; return
    }
    await asegura()
    const e = Object.fromEntries(['cuenta', 'objetivo', 'formato', 'duracion', 'estilo', 'ritmo', 'voz', 'musica', 'subtitulos', 'cta', 'incluye', 'evita', 'cuantos', 'gancho', 'fuente', 'forma', 'serie'].filter((k) => d[k] !== undefined && d[k] !== '' && (k !== 'cuantos' || tipo === 'largo')).map((k) => [k, d[k]]))
    if (tipo === 'idea') e.graba = d.sale
    await pide('ficha/' + d.video, { titulo: corta(d.titulo || suya() || (tipo === 'largo' && d.subidos[0]?.nombre?.replace(/\.\w+$/, '').replace(/[_-]+/g, ' ')) || T('Vídeo nuevo', 'New video'), 70), encargo: e })
    const modo = d.modo || (estado.perfil['auto.preguntar'] ? 'antes' : 'ya')
    if (tipo === 'clips') await pide('borrador/' + d.video, { estilo: d.estilo })
    if (ia) await pide('pide', { tipo: tipo === 'idea' ? 'guion' : tipo === 'largo' ? 'largo' : modo === 'antes' ? 'direcciones' : tipo === 'ia' ? 'ia' : 'editar', video: d.video, extra: '' })
    else if (tipo !== 'clips' && tipo !== 'largo') sinIA() // los trozos de uno largo se pueden elegir sin ella
    d.hecho = true; location.hash = '#/video/' + d.video + (tipo === 'clips' ? '/editar' : '')
  } })
}
export function sinIA() {
  ventana(T('Falta conectar la IA', 'The AI is not connected yet'), h('p', T('Para esto hace falta Claude Code con tu cuenta. El montaje a mano, la limpieza automática y los estilos funcionan sin él.', 'This needs Claude Code with your account. Manual editing, automatic clean-up and styles work without it.')), ordenador())
}
export { TIPOS }
