# Editorial

Una revista que se mueve. Letra con serifa, mucho margen, color apagado y una cámara que no se mueve. Para quien habla despacio y quiere que le escuchen: entrevistas, opinión, marca personal, moda, arquitectura.

```json montaje
{
  "estilo": {"id": "editorial", "paleta": "lino"},
  "planos": [
    {"clip": "puente.mp4", "de": 0.86, "a": 2.62, "encuadre": {"sigue": "cara"}, "marco": {"tipo": "tarjeta", "y": 700, "h": 900}, "motivo": "portada de revista",
     "piezas": [{"tipo": "titular", "sobre": "Conversaciones · 04", "texto": "Solo quiero\n*molar*", "en": 0, "pos": 215}]},
    {"clip": "puente.mp4", "de": 2.62, "a": 4.1, "encuadre": {"sigue": "cara"}},
    {"escena": {"tipo": "foto", "clip": "despegue.mp4", "marco_foto": "limpia", "pie": "El espacio, su sueño", "alto": 900}, "dura": 1.6, "entra": "normal"},
    {"clip": "puente.mp4", "de": 4.12, "a": 6.04, "encuadre": {"x": 0.68, "y": 0.2},
     "piezas": [{"tipo": "nombre", "nombre": "Celia", "cargo": "Ingeniera", "en": 0.25, "pos": "abajo"}]},
    {"clip": "puente.mp4", "de": 6.04, "a": 8.2, "encuadre": {"x": 0.68, "y": 0.2}, "marco": "fuera", "subtitulos": false, "motivo": "su frase, sola",
     "piezas": [{"tipo": "cita", "texto": "Admite que *te da miedo* mi mano robot", "autor": "Celia", "en": 0}]}
  ],
  "musica": {"partes": [{"en": 0, "pasa": "suave"}, {"plano": 3, "pasa": "media"}, {"plano": 5, "pasa": "suave"}]},
  "subtitulos": {"resaltar": ["molar"], "traduce": {
    "You have your robotics and I just want to be awesome in space.": "Tú tienes tus robots y yo solo quiero molar en el espacio.",
    "Why don't you just admit that you're freaked out by my robot hand?": "¿Por qué no admites que te da miedo mi mano robot?"}},
  "portada": {"en": 0.8}
}
```

## Haz
- **Aire.** El margen es parte del diseño: tarjeta con el vídeo abajo y el título arriba, en dos líneas, con una palabra en cursiva.
- Planos de 3 a 5 segundos, quietos. Solo en un plano callado, un avance del 4 % que nadie nota.
- Una sola idea en pantalla. Si habla, no hay texto; si hay texto, casi no habla.
- Saca una frase suya de verdad y ponla entera, sola, como cita. Es lo que la gente captura.
- Detalles entre frase y frase: manos, una taza, una ventana. Un segundo y medio.

## No hagas
- Mayúsculas, emojis, flechas ni destacados de colores.
- Títulos detrás de la persona: aquí el texto y la imagen no se pisan.
- Zoom de golpe, latigazos o temblor.
- Más de dos tamaños de letra a la vez.

## Sus trucos
`capitulo` numerado para cambiar de tema · `cita` con autor · `foto` con pie · `marco` cine en los momentos callados · `persona` con el fondo desenfocado para acercar sin moverse.

Paletas: `lino` es la suya; `noche` para lo íntimo, `salvia` para bienestar y casa, `rosado` para moda y belleza.
