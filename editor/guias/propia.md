# Una animación hecha para este vídeo

Cuando la idea no está en `vc piezas`, se dibuja. Es una página web en la que cada fotograma se calcula con el segundo `t`. Se guarda en `videos/V001 …/escenas/nombre.js` (solo para ese vídeo) o en `marca/piezas/nombre.js` (para todo el canal), y se usa como cualquier otra pieza.

```js escenas/vaso.js
// Un vaso que se llena hasta un porcentaje
export default {
  vaso(e, ctx) {
    const { n, d, w } = ctx.caja(e, 'vaso', { pos: 'centro' }), A = Math.min(w * 0.6, 520), H = A * 1.35
    const s = ctx.svg(`<path d="M20 10 L${A - 20} 10 L${A - 70} ${H - 10} L70 ${H - 10} Z" fill="none" stroke="var(--tinta)" stroke-width="14" stroke-linejoin="round"/><path class="agua" fill="var(--acento)"/>`, { width: A, height: H })
    const agua = s.querySelector('.agua'), num = ctx.crea('tt', '', 'div'); num.style.cssText = 'font-size:3.4em;margin-top:.2em'
    d.append(s, num)
    return { n, d, texto: true, pinta(t) {
      const k = ctx.curva.suave(ctx.rampa(t, 0.3, 1.9)) * (e.lleno ?? 0.7), y = H - 17 - (H - 60) * k, x = (v) => 20 + (50 * (v - 10)) / (H - 20)
      let ola = `M${x(y) + 8} ${y}`
      for (let i = 0; i <= 20; i++) { const X = x(y) + 8 + ((A - 2 * x(y) - 16) * i) / 20; ola += `L${X} ${y + Math.sin(i * 0.7 + t * 5) * 7 * (1 - k * 0.6)}` }
      agua.setAttribute('d', ola + `L${A - 77} ${H - 17}L77 ${H - 17}Z`)
      num.textContent = Math.round(k * 100) + ' %'
      return ctx.aparece(d, e, t) + ctx.pon(k, 3) + '#' + Math.round(t * 30)
    } }
  },
}
```

```json planos
[{"escena": {"tipo": "vaso", "lleno": 0.71}, "dura": 3}]
```

## Las reglas
- `export default { tipo(e, ctx) { … return { n, d, pinta(t) } } }`. `e` son los campos que escribes en el montaje; `t`, los segundos desde que sale.
- `pinta(t)` tiene que dar siempre lo mismo para el mismo `t`: nada de relojes, `setTimeout`, animaciones de CSS ni `Math.random()`. Para el azar, `ctx.r()` al construir o `ctx.ruido(semilla)`.
- Devuelve un texto que cambie cuando cambie el dibujo. Si dos fotogramas dan el mismo, se reutiliza.
- Colores, siempre los del estilo: `var(--fondo) var(--tinta) var(--acento) var(--acento2) var(--papel) var(--tenue)`. Letras: la clase `tt` es la de los títulos; `var(--texto)`, `var(--mano)`, `var(--mono)`, las otras.
- Medidas en píxeles del lienzo (`ctx.W` × `ctx.H`), o en `em` para que se adapten.
- Si carga algo, devuelve también `espera: promesa`.

## Lo que hay en `ctx`
`W H zona fps idioma marca` · `crea(clase, html, etiqueta)` · `svg(html, {width, height})` · `lienzo(w, h)` para un canvas · `caja(e, clase, {pos, alinea, ancho})` da `{n, d, w, h}` ya colocada · `aparece(d, e, t)` entrada y salida del estilo · `entra(t, i)` de 0 a 1 con el carácter del estilo, para el elemento `i` de una serie · `fin(t, e)` de 1 a 0 al acabar · `rampa(t, a, b)` · `curva.suave sale expo rebote vaiven` · `muelle(t, f, z)` · `mezcla(a, b, k)` · `lim(x)` · `pon(x, decimales)` · `medio({imagen | clip, mira})` una foto o un clip dentro · `icono('rocket')` · `ajusta(nodo, ancho, alto)` la letra más grande que cabe · `rico(texto)` para los `*asteriscos*` · `parte(nodo, 'palabra' | 'letra')` · `trazo(puntos, grosor, semilla)` línea a mano · `rasgado(…)` y `papel({…})` · `cifra(n, decimales, idioma)`.

Pruébala con `vc foto V001 0.1 0.8 1.5 2.5`: si hay un fallo, te dice en qué línea.
