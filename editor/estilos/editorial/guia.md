# Editorial

Una revista que se mueve. Letra con serifa, mucho margen, color apagado y una cámara que respira. Para quien habla despacio y quiere que le escuchen: entrevistas, opinión, marca personal, moda, arquitectura.

```json montaje
{
  "estilo": {"id": "editorial", "paleta": "lino"},
  "planos": [
    {"clip": "puente.mp4", "de": 0.86, "a": 2.62, "encuadre": {"sigue": "cara", "zoom": [1.15, 1.22]}, "marco": {"tipo": "tarjeta", "y": 700, "h": 900}, "motivo": "portada de revista",
     "piezas": [{"tipo": "titular", "sobre": "Conversaciones · 04", "texto": "Solo quiero\n*molar*", "en": 0, "pos": 215}]},
    {"clip": "puente.mp4", "de": 2.62, "a": 4.1, "encuadre": {"sigue": "cara", "zoom": [1.5, 1.6]}},
    {"escena": {"tipo": "foto", "clip": "despegue.mp4", "marco_foto": "limpia", "pie": "Delft, primer lanzamiento", "alto": 900, "zoom": [1.0, 1.1]}, "dura": 1.5, "entra": "normal"},
    {"clip": "puente.mp4", "de": 4.16, "a": 5.9, "entra": "suave", "encuadre": {"x": 0.68, "y": 0.2, "zoom": [1.25, 1.32]},
     "piezas": [{"tipo": "nombre", "nombre": "Celia", "cargo": "Ingeniera", "en": 0.35, "pos": "abajo"}]},
    {"escena": {"tipo": "cita", "texto": "¿Por qué no admites que *te da miedo?*", "autor": "Celia"}, "dura": 1.9, "entra": "normal"}
  ],
  "musica": {"partes": [{"en": 0, "pasa": "suave"}, {"plano": 3, "pasa": "media"}, {"plano": 5, "pasa": "suave"}]},
  "subtitulos": {"resaltar": ["molar"], "traduce": {
    "You have your robotics and I just want to be awesome in space.": "Tú tienes tus robots y yo solo quiero molar en el espacio.",
    "Why don't you just admit that you're": "¿Por qué no admites que te da"}},
  "portada": {"en": 0.8}
}
```

## Haz
- **Aire.** El margen es parte del diseño: tarjeta con el vídeo abajo y el título arriba, en dos líneas, con una palabra en cursiva.
- Planos de 3 a 5 segundos. La cámara avanza un 5 % por plano y nunca da golpes.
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
