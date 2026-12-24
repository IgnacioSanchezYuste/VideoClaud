// Grabarse aquí mismo: la cámara o la pantalla, con el guion pasando por delante de los ojos
import { T, h, icono, boton, sube, avisa, intenta, estado, elige } from '/web/comun.js'

/** texto: lo que hay que decir. alAcabar(clip) */
export async function graba({ video, plano, texto = '', modo = 'camara' }, alAcabar) {
  if (!navigator.mediaDevices?.getUserMedia) return avisa(T('Este navegador no deja grabar', "This browser can't record"), { mal: true })
  let flujo, grab, trozos = [], anda = false, vel = +(localStorage.vel || 2.6), pos = 0, antes = 0, vivo = true, audio
  const v = h('video', { muted: true, autoplay: true, playsInline: true }), dentro = h('div'), lee = h('div.lee', { hidden: !texto }, dentro), cuenta = h('div.cuenta', { hidden: true }), nivel = h('i')
  const palabras = (texto || '').split(/\s+/).filter(Boolean)
  dentro.append(...palabras.flatMap((w) => [h('span', w), ' ']))
  const cams = h('select', { 'aria-label': T('Cámara', 'Camera'), onchange: () => abre() }), mics = h('select', { 'aria-label': T('Micrófono', 'Microphone'), onchange: () => abre() })
  const rojo = h('button.boton-rojo', { type: 'button', title: T('Grabar', 'Record'), onclick: () => (anda ? para() : empieza()) }), reloj = h('b', '0:00')
  const cierra = () => { vivo = false; anda = false; flujo?.getTracks().forEach((t) => t.stop()); audio?.close(); removeEventListener('keydown', tecla); removeEventListener('resize', recuadra); caja.remove() }
  const pie = h('footer'), corte = h('div.corte-v', { title: T('Lo que se va a ver', 'What will be seen') }), caja = h('div.graba', v, corte, lee, cuenta, pie)
  const recuadra = () => { // con la cámara tumbada y un vídeo vertical, qué parte se aprovecha
    const [a, b] = (estado.perfil?.formato || '9:16').split(':').map(Number), alto = v.videoHeight / v.videoWidth
    corte.hidden = modo !== 'camara' || !v.videoWidth || alto > (b / a) * 0.95
    if (!corte.hidden) { const r = v.getBoundingClientRect(), k = Math.min(r.width / v.videoWidth, r.height / v.videoHeight), H = v.videoHeight * k; Object.assign(corte.style, { height: H + 'px', width: (H * a) / b + 'px' }) }
  }
  v.onloadedmetadata = v.onresize = recuadra; addEventListener('resize', recuadra)
  const mandos = () => pie.replaceChildren(boton('', cierra, { ic: 'mal', titulo: T('Cerrar', 'Close'), clase: 'redondo' }), modo === 'camara' ? cams : '', mics, h('div.nivel', { title: T('Que se mueva cuando hables', 'It should move when you talk') }, nivel), rojo, reloj, texto && h('label.si-no', { title: T('A qué velocidad pasa el texto', 'How fast the text scrolls') }, icono('texto'), h('input', { type: 'range', min: 1, max: 5, step: 0.1, value: vel, style: { width: '110px' }, oninput: (e) => { vel = +e.target.value; localStorage.vel = vel } })),
    boton(modo === 'camara' ? T('Mi pantalla', 'My screen') : T('Mi cámara', 'My camera'), () => { modo = modo === 'camara' ? 'pantalla' : 'camara'; mandos(); abre() }, { ic: modo === 'camara' ? 'pantalla' : 'camara' }))
  const tecla = (e) => { if (e.key === 'Escape') cierra(); if (e.key === ' ' && e.target.tagName !== 'SELECT') { e.preventDefault(); anda ? para() : empieza() } }
  const vertical = () => (estado.perfil?.formato || '9:16') !== '16:9'
  async function abre() {
    flujo?.getTracks().forEach((t) => t.stop())
    const mic = { echoCancellation: false, noiseSuppression: false, autoGainControl: false, sampleRate: 48000, ...(mics.value ? { deviceId: { exact: mics.value } } : {}) }
    try {
      if (modo === 'pantalla') {
        flujo = await navigator.mediaDevices.getDisplayMedia({ video: { frameRate: 30 }, audio: true })
        const m = await navigator.mediaDevices.getUserMedia({ audio: mic }).catch(() => null); if (m) { flujo.getAudioTracks().forEach((t) => { t.stop(); flujo.removeTrack(t) }); flujo.addTrack(m.getAudioTracks()[0]) }
      } else flujo = await navigator.mediaDevices.getUserMedia({ audio: mic, video: { width: { ideal: 1920 }, height: { ideal: 1080 }, frameRate: { ideal: 30 }, ...(vertical() ? { aspectRatio: { ideal: 9 / 16 } } : {}), ...(cams.value ? { deviceId: { exact: cams.value } } : { facingMode: 'user' }) } })
    } catch (e) { avisa(e.name === 'NotAllowedError' ? T('Dale permiso a la cámara y al micrófono en el navegador', 'Allow the camera and microphone in the browser') : T('No encuentro la cámara o el micrófono', "Can't find a camera or microphone"), { mal: true }); if (!v.srcObject) cierra(); return }
    v.srcObject = flujo; v.classList.toggle('espejo', modo === 'camara')
    if (!cams.options.length) { const l = await navigator.mediaDevices.enumerateDevices(); for (const [n, k] of [[cams, 'videoinput'], [mics, 'audioinput']]) n.replaceChildren(...l.filter((x) => x.kind === k).map((x, i) => h('option', { value: x.deviceId }, x.label || `${i + 1}`))) }
    audio?.close(); const a = flujo.getAudioTracks()[0]; if (!a) return
    audio = new AudioContext(); const an = audio.createAnalyser(), b = new Float32Array(1024); an.fftSize = 1024; audio.createMediaStreamSource(new MediaStream([a])).connect(an)
    const mide = () => { if (!vivo || audio.state === 'closed') return; an.getFloatTimeDomainData(b); const p = Math.max(...b.map(Math.abs)); nivel.style.width = Math.min(100, p * 130) + '%'; nivel.style.background = p > 0.97 ? 'var(--mal)' : ''; requestAnimationFrame(mide) }; mide()
  }
  async function empieza() {
    if (!flujo || !cuenta.hidden) return
    cuenta.hidden = false
    for (const n of [3, 2, 1]) { cuenta.textContent = n; await new Promise((r) => setTimeout(r, 800)); if (!vivo) return }
    cuenta.hidden = true; trozos = []
    const tipo = ['video/mp4;codecs=avc1.640028,mp4a.40.2', 'video/webm;codecs=vp9,opus', 'video/webm'].find((t) => MediaRecorder.isTypeSupported(t))
    grab = new MediaRecorder(flujo, { mimeType: tipo, videoBitsPerSecond: 12e6, audioBitsPerSecond: 192e3 }); grab.ondataavailable = (e) => e.data.size && trozos.push(e.data); grab.onstop = acaba; grab.start(1000)
    anda = true; rojo.classList.add('va'); antes = performance.now(); pos = 0; const ini = antes
    const pasa = (ahora) => {
      if (!anda) return
      pos += ((ahora - antes) / 1000) * vel; antes = ahora // vel = palabras por segundo
      reloj.textContent = `${Math.floor((ahora - ini) / 60000)}:${String(Math.floor((ahora - ini) / 1000) % 60).padStart(2, '0')}`
      const s = dentro.children, k = Math.min(s.length - 1, Math.floor(pos)); for (let i = 0; i < s.length; i++) s[i].classList.toggle('ya', i === k)
      if (s[k]) dentro.style.transform = `translateY(${-(s[k].offsetTop - lee.clientHeight * 0.34)}px)`
      requestAnimationFrame(pasa)
    }; requestAnimationFrame(pasa)
  }
  function para() { anda = false; rojo.classList.remove('va'); grab?.state === 'recording' && grab.stop() }
  function acaba() {
    if (!vivo) return
    const b = new Blob(trozos, { type: trozos[0]?.type || 'video/webm' }), u = URL.createObjectURL(b), va = h('video', { src: u, controls: true, autoplay: true, playsInline: true, style: { background: '#000', height: 'calc(100% - 104px)' } })
    caja.insertBefore(va, pie); lee.hidden = corte.hidden = v.hidden = true
    const otra = () => { va.remove(); URL.revokeObjectURL(u); lee.hidden = !texto; v.hidden = false; recuadra(); dentro.style.transform = ''; mandos() }
    pie.replaceChildren(boton(T('Repetir', 'Again'), otra, { ic: 'otra' }), boton(T('Me quedo con esta', 'Keep this one'), (e) => intenta(async () => { va.pause(); const r = await sube({ video, nombre: `${modo === 'pantalla' ? 'pantalla' : 'toma'}.${b.type.includes('mp4') ? 'mp4' : 'webm'}`, grabado: 1, ...(plano ? { plano } : {}) }, b, (x) => (e.target.textContent = Math.round(x * 100) + ' %')); cierra(); alAcabar(r) }, e.currentTarget), { clase: 'principal grande', ic: 'bien' }))
  }
  document.body.append(caja); addEventListener('keydown', tecla); mandos(); await abre()
}
