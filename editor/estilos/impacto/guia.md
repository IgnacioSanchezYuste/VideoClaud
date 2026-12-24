# Impacto

Letras enormes detrás de la persona, cortes secos y ni un segundo muerto. Es el estilo de quien habla a cámara con algo que decir y prisa por decirlo. No es gritar: es que cada segundo se gane el siguiente.

```json montaje
{
  "estilo": {"id": "impacto", "paleta": "acido"},
  "planos": [
    {"clip": "puente.mp4", "de": 0.86, "a": 2.3, "encuadre": {"sigue": "cara", "zoom": [1.0, 1.08], "movimiento": "empuje"}, "motivo": "título detrás",
     "piezas": [{"tipo": "titular", "texto": "QUIERO\n*MOLAR*", "en": 0, "detras": true}]},
    {"clip": "puente.mp4", "de": 2.3, "a": 3.08, "encuadre": {"sigue": "cara", "zoom": [1.45, 1.6], "movimiento": "golpe"}},
    {"clip": "puente.mp4", "de": 3.08, "a": 4.1, "tapa": {"clip": "cohete.mp4", "de": 1.0, "encuadre": {"zoom": [1.05, 1.3], "movimiento": "temblor"}}, "motivo": "lo que dice, visto"},
    {"clip": "puente.mp4", "de": 4.12, "a": 5.1, "entra": "normal", "encuadre": {"x": 0.653, "y": 0.5, "zoom": [1.0, 1.05], "movimiento": "empuje"}},
    {"clip": "puente.mp4", "de": 5.1, "congela": true, "dura": 1.7, "persona": {"fondo": "fuera", "borde": 16}, "marco": {"tipo": "lleno", "fondo": "rayos", "tono": "acento"}, "encuadre": {"x": 0.64, "zoom": [1.0, 1.07], "movimiento": "golpe"},
     "piezas": [{"tipo": "titular", "texto": "ESA\nMANO", "en": 0, "detras": true}, {"tipo": "marca", "forma": "circulo", "x": 190, "y": 1215, "w": 340, "h": 350, "en": 0.45, "color": "#ff2d55"}]},
    {"clip": "puente.mp4", "de": 7.12, "a": 8.15, "encuadre": {"x": 0.55, "y": 0, "zoom": [1.5, 1.7], "movimiento": "golpe"}, "persona": "gris"}
  ],
  "musica": {"partes": [{"en": 0, "pasa": "media"}, {"plano": 3, "pasa": "fuerte"}, {"plano": 4, "pasa": "media"}, {"plano": 5, "pasa": "calla", "dura": 1.6}, {"plano": 6, "pasa": "fuerte"}]},
  "subtitulos": {"resaltar": ["molar", "espacio", "robot"], "traduce": {
    "You have your robotics and I just want to be awesome in space.": "Tú tienes tus robots y yo solo quiero molar en el espacio.",
    "Why don't you just": "¿Por qué no lo admites?",
    "robot hand?": "¿Mi mano robot?"}},
  "portada": {"en": 0.9}
}
```

## Haz
- **Una frase, un encuadre.** Abierto, cerca, abierto. El golpe de zoom cae en la palabra que duele, no en la primera.
- El título grande va detrás de la persona y dura lo justo para leerlo dos veces. Dos líneas, de 4 a 9 letras; la palabra que importa, en `*color*`.
- Enseña lo que nombra: medio segundo de imagen encima mientras sigue hablando (`tapa`) vale más que un rótulo.
- Deja respirar una vez. Si todo es fuerte, nada lo es: congela, calla la música, o quédate dos segundos en la cara.
- Los números, enormes y solos, en una pantalla dibujada. La cara vuelve para el remate.

## No hagas
- Un golpe de zoom en cada frase. Tres o cuatro en todo el vídeo.
- Un título que repite lo que se está diciendo.
- Más de dos colores. El segundo es para lo malo.
- Dos transiciones seguidas: aquí se corta. El latigazo es para cambiar de tema.

## Sus trucos
`gancho` en el segundo 0 · `palabra` de medio segundo entre dos planos · persona en color y fondo gris · `marco` tarjeta con la cabeza fuera · `linea` que se hunde mientras habla.

Paletas: `acido` es la suya; `bermellon` para lo urgente, `electrico` para tecnología, `crema` para comida y casa.
