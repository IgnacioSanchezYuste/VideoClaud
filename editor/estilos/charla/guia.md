# Charla

Dos personas y una buena conversación. Cada voz tiene su color, se ve a quien escucha y no solo a quien habla, y el corte llega un poco antes de lo que esperas. Para pódcast, entrevistas, debates y preguntas de la calle.

```json montaje
{
  "estilo": {"id": "charla", "paleta": "tarde"},
  "planos": [
    {"clip": "puente.mp4", "de": 0.86, "a": 2.95, "quien": 1, "encuadre": {"x": 0.13, "y": 0.1, "zoom": [1.0, 1.06]}, "abajo": {"clip": "puente.mp4", "de": 0.86, "encuadre": {"x": 0.86, "y": 0.1, "zoom": 1.0}}, "motivo": "los dos a la vez",
     "piezas": [{"tipo": "gancho", "texto": "¿Robots o *espacio*?", "en": 0}]},
    {"clip": "puente.mp4", "de": 2.95, "a": 4.1, "quien": 1, "encuadre": {"sigue": "cara", "zoom": 1.45},
     "piezas": [{"tipo": "nombre", "nombre": "Thom", "cargo": "Quiere ser astronauta", "en": 0.1, "pos": "abajo"}]},
    {"clip": "puente.mp4", "de": 4.16, "a": 6.0, "quien": 2, "antes": 0.15, "encuadre": {"x": 0.68, "y": 0.1, "zoom": [1.3, 1.36]},
     "piezas": [{"tipo": "nombre", "nombre": "Celia", "cargo": "Hace robots", "en": 0.3, "pos": "abajo"}]},
    {"clip": "puente.mp4", "de": 6.0, "a": 7.05, "quien": 2, "encuadre": {"sigue": "cara", "zoom": 1.6}, "motivo": "se ve la cara de quien escucha"},
    {"clip": "puente.mp4", "de": 7.05, "a": 8.15, "quien": 2, "encuadre": {"x": 0.53, "y": 0, "zoom": [1.5, 1.62], "movimiento": "golpe"}}
  ],
  "musica": {"partes": [{"en": 0, "pasa": "suave"}, {"plano": 3, "pasa": "media"}]},
  "subtitulos": {"resaltar": ["espacio", "robots", "robot"], "traduce": {
    "You have your robotics and I just want to be awesome in space.": "Tú tienes tus robots y yo solo quiero molar en el espacio.",
    "Why don't you just admit that you're freaked out by my robot hand?": "¿Por qué no admites que te da miedo mi mano robot?"}},
  "portada": {"en": 0.6}
}
```

## Haz
- **Empieza por la frase más fuerte**, aunque se dijera en el minuto 40. Luego, el contexto justo.
- Enseña al que escucha. Una ceja levantada en el momento bueno vale por dos frases.
- `quien` en cada plano: el color del subtítulo dice quién habla sin que nadie lo explique. `vc material` te dice qué voz es de quién, y `vc borrador` ya lo deja puesto.
- Engancha los cortes con `antes`: se oye la respuesta una pizca antes de ver a quien responde.
- Dos cámaras a la vez (`abajo`) para el pique; una sola para la confesión.
- Termina con una pregunta abierta, no con un resumen.

## No hagas
- Limpiar todos los silencios. El que va antes de contestar es oro.
- Cortar una respuesta de forma que diga otra cosa. Nunca.
- Música que se note por encima de una voz.
- Nombre y cargo cada vez que sale alguien: con una vez basta.

## Sus trucos
`pregunta` en grande con `gancho` y la respuesta debajo · `cita` con la frase del episodio · `barra` arriba si hay varias partes · vídeo largo → varios cortos con `vc guia cortos`.

Paletas: `tarde` es la suya; `menta` para salud y ciencia, `coral` para relaciones y humor, `claro` para empresa.
