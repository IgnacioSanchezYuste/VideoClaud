# Diario

Lo grabaste tú, hoy, con la mano. Fecha en una esquina, fotos sobre la mesa y letra de quien escribe rápido para que no se le olvide. Para viajes, días normales, procesos largos y todo lo que gana cuando parece de verdad.

```json montaje
{
  "estilo": {"id": "diario", "paleta": "verano"},
  "planos": [
    {"clip": "puente.mp4", "de": 0.3, "a": 2.2, "encuadre": {"x": 0.45, "zoom": [1.0, 1.06], "mano": 1.4}, "subtitulos": false, "audio": -8,
     "piezas": [{"tipo": "titular", "texto": "Un martes\nen *Ámsterdam*", "en": 0.1, "pos": 640}]},
    {"escena": {"tipo": "fotos", "modo": "mesa", "paso": 0.42, "fotos": [{"clip": "puente.mp4", "de": 5.0, "mira": [0.66, 0.35], "pie": "ella"}, {"clip": "noche.mp4", "de": 6.4, "mira": [0.32, 0.3], "pie": "papá, sin dormir"}, {"clip": "despegue.mp4", "de": 0.6, "pie": "20:14, por fin"}]}, "dura": 2.5, "entra": "normal"},
    {"clip": "puente.mp4", "de": 2.5, "a": 3.75, "encuadre": {"sigue": "cara", "zoom": 1.35, "mano": 1.6}},
    {"clip": "despegue.mp4", "de": 0.0, "a": 2.3, "entra": "fuerte", "encuadre": {"x": 0.52, "zoom": [1.0, 1.1], "mano": 1.2}, "audio": false,
     "piezas": [{"tipo": "titular", "texto": "y entonces\n*se fue*", "en": 0.4, "pos": 330}]}
  ],
  "musica": {"partes": [{"en": 0, "pasa": "suave"}, {"plano": 4, "pasa": "media"}]},
  "subtitulos": {"traduce": {"be awesome in space.": "molar en el espacio"}},
  "portada": {"en": 1.0}
}
```

## Haz
- **Deja lo imperfecto**: una risa, un desenfoque, el golpe de coger el móvil. Es lo que hace que te crean.
- Ordena por cómo se vivió, no por lo bonito. Empieza a mitad de algo.
- Frases cortas, en minúscula y en primera persona. Como en una libreta.
- Tres fotos sobre la mesa resumen una mañana en dos segundos.
- Sonido de sitio: pasos, tazas, viento. Baja la música para que se oiga.

## No hagas
- Estabilizarlo todo. Aquí la mano se nota.
- Titulares de anuncio.
- Correr. Un plano de cuatro segundos sin que pase nada puede ser el mejor.
- Fechas o sitios inventados.

## Sus trucos
`fecha` al cambiar de día · `foto` con `polaroid` y pie a mano · `velocidad` 0.5 en una mirada · `look` pelicula o archivo · un plano negro de medio segundo entre dos días.

Paletas: `verano` es la suya; `noche` para lo que se cuenta bajito; `mar` para viajes.
