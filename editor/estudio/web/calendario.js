import { T, h, icono, boton, pide, estado, avisa, intenta, ventana, loc } from '/web/comun.js'

const DIAS = ['lunes', 'martes', 'miercoles', 'jueves', 'viernes', 'sabado', 'domingo']
export const clave = (f) => `${f.getFullYear()}-${String(f.getMonth() + 1).padStart(2, '0')}-${String(f.getDate()).padStart(2, '0')}`
export const deClave = (k) => new Date(k + 'T12:00')
const mas = (f, n) => { const x = new Date(f); x.setDate(x.getDate() + n); return x }
const lunes = (f) => mas(f, -((f.getDay() + 6) % 7))
export const elDia = (f, o = { weekday: 'long', day: 'numeric', month: 'long' }) => f.toLocaleDateString(loc(), o)

/** Cuándo sale un vídeo: lo programado o publicado manda sobre el día que se le puso */
export function sale(v) {
  const r = Object.values(v.redes || {}).filter((x) => x.cuando && ['programado', 'publicado'].includes(x.estado)).sort((a, b) => (a.cuando < b.cuando ? -1 : 1))[0]
  return r ? { dia: clave(new Date(r.cuando)), hora: new Date(r.cuando).toLocaleTimeString(loc(), { hour: '2-digit', minute: '2-digit' }), fijo: true } : v.dia ? { dia: v.dia } : null
}
export const publica = (f) => (estado.perfil.dias || []).includes(DIAS[(f.getDay() + 6) % 7])

let desde = null
/** Cinco semanas: lo que ya salió, lo que está en camino y los días que faltan por llenar */
export function calendario(repinta) {
  const hoy = clave(new Date()), dias = estado.perfil.dias || []
  desde ||= mas(lunes(new Date()), -7)
  const vivos = estado.tablero.filter((v) => v.estado !== 'descartado' && (v.tipo !== 'largo' || v.montaje)), por = {}, sueltos = []
  for (const v of vivos) { const s = sale(v); s ? (por[s.dia] ||= []).push([v, s]) : sueltos.push(v) }
  const mueve = (id, dia) => intenta(async () => {
    if (dia && dia < hoy) return avisa(T('Ese día ya ha pasado', 'That day has already gone by'))
    await pide('ficha/' + id, { dia }); const v = estado.tablero.find((x) => x.id === id); if (v) v.dia = dia; repinta()
  })
  const cae = (dia) => ({ ondragover: (e) => { e.preventDefault(); e.currentTarget.classList.add('encima') }, ondragleave: (e) => e.currentTarget.classList.remove('encima'), ondrop: (e) => { e.preventDefault(); e.stopPropagation(); e.currentTarget.classList.remove('encima'); const id = e.dataTransfer.getData('text/plain'); if (estado.tablero.some((v) => v.id === id)) mueve(id, dia) } })
  const cita = (v, s) => h('a.cita.' + v.estado, { href: '#/video/' + v.id, draggable: !s?.fijo, title: v.titulo, ondragstart: (e) => e.dataTransfer.setData('text/plain', v.id) }, v.portada || v.mini ? h('img', { src: v.portada || v.mini, alt: '', draggable: false, loading: 'lazy' }) : icono('montar', 16), h('span', v.titulo), s?.hora && h('small', s.hora))
  const llena = (f) => {
    const d = ventana(T(`¿Qué sale el ${elDia(f)}?`, `What goes out on ${elDia(f)}?`), h('div.seccion', sueltos.length > 0 && h('div.citas', sueltos.map((v) => { const n = cita(v); n.onclick = (e) => { e.preventDefault(); d.cierra(); mueve(v.id, clave(f)) }; return n })), sueltos.length ? '' : h('p.suave-t', T('Todos tus vídeos tienen ya su día.', 'All your videos already have a day.')), h('div.botones', boton(T('Hacer uno nuevo', 'Make a new one'), () => { d.cierra(); location.hash = '#/inicio' }, { ic: 'mas', clase: 'suave' }))))
  }
  const elegidos = (k) => intenta(async () => { estado.perfil = await pide('perfil', { dias: dias.includes(k) ? dias.filter((x) => x !== k) : [...dias, k] }); repinta() })
  const celdas = Array.from({ length: 35 }, (_, i) => {
    const f = mas(desde, i), k = clave(f), hay = por[k] || [], libre = !hay.length && k >= hoy
    return h('div.dia' + (k < hoy ? '.pasado' : '') + (k === hoy ? '.hoy' : '') + (libre && publica(f) ? '.falta' : ''), cae(k), h('header', h('b', f.getDate() === 1 || !i ? elDia(f, { day: 'numeric', month: 'short' }) : f.getDate())), hay.map(([v, s]) => cita(v, s)),
      libre && h('button.pon', { type: 'button', title: T('Poner un vídeo este día', 'Put a video on this day'), onclick: () => llena(f) }, icono('mas', 16), h('span', publica(f) ? T('Falta uno', 'One missing') : '')))
  })
  const anda = (n) => { desde = n ? mas(desde, n * 7) : null; repinta() }
  return h('div.seccion', h('div.botones', boton('', () => anda(-4), { ic: 'atras', clase: 'suave', titulo: T('Antes', 'Earlier') }), h('b', { style: { minWidth: '190px', textAlign: 'center' } }, `${elDia(mas(desde, 7), { month: 'long', year: 'numeric' })}`), boton('', () => anda(4), { ic: 'sigue', clase: 'suave', titulo: T('Después', 'Later') }), boton(T('Hoy', 'Today'), () => anda(0), { clase: 'suave' }), h('small', dias.length ? '' : T('Marca arriba los días en los que publicas y te enseño los que faltan por llenar.', 'Tick the days you post on and I will show you which ones are still empty.'))),
    h('div.calendario', DIAS.map((k, i) => h('button.semana' + (dias.includes(k) ? '.si' : ''), { type: 'button', role: 'checkbox', 'aria-checked': String(dias.includes(k)), title: T('Suelo publicar este día', 'I usually post on this day'), onclick: () => elegidos(k) }, elDia(mas(desde, i), { weekday: 'short' }))), celdas),
    sueltos.length > 0 && h('div.seccion.sueltos', cae(null), h('div', h('h3', T('Sin día puesto', 'No day yet')), h('small', T('Arrástralos al día en el que quieres que salgan', 'Drag them to the day you want them out'))), h('div.citas', sueltos.map((v) => cita(v)))))
}
