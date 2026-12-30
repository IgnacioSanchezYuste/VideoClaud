# Impacto

Letras enormes detrás de la persona, cortes secos y ni un segundo muerto. Es el estilo de quien habla a cámara con algo que decir y prisa por decirlo. No es gritar ni mover la cámara: es que cada segundo se gane el siguiente.

```json montaje
{
  "estilo": {"id": "impacto", "paleta": "acido"},
  "planos": [
    {"clip": "puente.mp4", "de": 0.86, "a": 3.06, "encuadre": {"sigue": "cara"}, "motivo": "quién es y qué quiere",
     "piezas": [{"tipo": "titular", "texto": "QUIERO\n*MOLAR*", "en": 0, "dura": 2, "detras": true}]},
    {"clip": "puente.mp4", "de": 3.06, "a": 4.12, "tapa": {"clip": "despegue.mp4", "de": 0.2, "encuadre": {"x": 0.52}}, "motivo": "el espacio: se ve lo que nombra"},
    {"clip": "puente.mp4", "de": 4.12, "a": 6.04, "encuadre": {"x": 0.653, "y": 0.5}, "motivo": "ella contesta"},
    {"clip": "puente.mp4", "de": 6.04, "a": 8.15, "encuadre": {"x": 0.6, "y": 0.4, "zoom": 1.12}, "motivo": "se acerca al decir «mano»"},
    {"clip": "puente.mp4", "de": 6.6, "congela": true, "dura": 1.7, "persona": {"fondo": "fuera", "borde": 16}, "marco": {"tipo": "lleno", "fondo": "rayos", "tono": "acento"}, "encuadre": {"x": 0.56}, "motivo": "la mano de la que hablan",
     "piezas": [{"tipo": "titular", "texto": "ESA\nMANO", "en": 0, "detras": true}]}
  ],
  "musica": {"partes": [{"en": 0, "pasa": "media"}, {"plano": 2, "pasa": "fuerte"}, {"plano": 3, "pasa": "media"}, {"plano": 5, "pasa": "fuerte"}]},
  "subtitulos": {"resaltar": ["molar", "espacio", "miedo", "robot"], "traduce": {
    "You have your robotics and I just want to be awesome in space.": "Tú tienes tus robots y yo solo quiero molar en el espacio.",
    "Why don't you just admit that you're freaked out by my robot hand?": "¿Por qué no admites que te da miedo mi mano robot?"}},
  "portada": {"en": 0.9}
}
```

## Haz
- **La cara, entera y quieta.** El ritmo lo ponen los cortes y las palabras, no la cámara. Al cambiar de idea, un poco más cerca (`zoom` 1.12) y ya está.
- El título grande va detrás de la persona y dura lo justo para leerlo dos veces. Dos líneas, de 4 a 9 letras; la palabra que importa, en `*color*`.
- Enseña lo que nombra, justo cuando lo nombra: un segundo de imagen encima mientras sigue hablando (`tapa`). Si no tienes nada de eso, quédate en la cara.
- Deja respirar una vez. Si todo es fuerte, nada lo es: calla la música o quédate dos segundos en la cara.
- Los números, enormes y solos, en una pantalla dibujada. La cara vuelve para el remate.

## No hagas
- Zooms de golpe, temblores y fogonazos. Cansan, y quien mira deja de escuchar.
- Un título que repite lo que se está diciendo.
- Más de dos colores. El segundo es para lo malo.
- Dos transiciones seguidas: aquí se corta. El latigazo es para cambiar de tema.

## Sus trucos
Uno o dos por vídeo, no todos: `gancho` en el segundo 0 · `palabra` de medio segundo entre dos planos · persona en color y fondo gris · `marco` tarjeta con la cabeza fuera · `linea` que se hunde mientras habla.

Paletas: `acido` es la suya; `bermellon` para lo urgente, `electrico` para tecnología, `crema` para comida y casa.
