# Diario

Lo grabaste tú, hoy, con la mano. Fecha en una esquina, fotos sobre la mesa y letra de quien escribe rápido para que no se le olvide. Para viajes, días normales, procesos largos y todo lo que gana cuando parece de verdad.

```json montaje
{
  "estilo": {"id": "diario", "paleta": "verano"},
  "planos": [
    {"clip": "puente.mp4", "de": 0.3, "a": 1.94, "encuadre": {"x": 0.42, "mano": 0.6}, "subtitulos": false, "audio": -14,
     "piezas": [{"tipo": "titular", "sobre": "martes", "texto": "Me dijo que\n*se iba*", "en": 0.05, "pos": "abajo"}]},
    {"clip": "puente.mp4", "de": 1.94, "a": 4.0, "encuadre": {"sigue": "cara", "mano": 0.6}, "motivo": "y por qué"},
    {"escena": {"tipo": "fotos", "modo": "mesa", "paso": 0.6, "fotos": [{"clip": "puente.mp4", "de": 3.6, "mira": [0.32, 0.35], "pie": "él"}, {"clip": "puente.mp4", "de": 5.0, "mira": [0.68, 0.35], "pie": "yo"}]}, "dura": 2.2, "entra": "normal"},
    {"clip": "despegue.mp4", "de": 0.0, "a": 2.4, "entra": "fuerte", "encuadre": {"x": 0.52, "mano": 0.6}, "audio": false,
     "piezas": [{"tipo": "titular", "sobre": "viernes", "texto": "*Se fue*", "en": 0.3}]}
  ],
  "musica": {"partes": [{"en": 0, "pasa": "suave"}, {"plano": 4, "pasa": "media"}]},
  "subtitulos": {"traduce": {"and I just want to be awesome in space.": "solo quiero molar en el espacio"}},
  "portada": {"en": 7.6}
}
```

## Haz
- **Deja lo imperfecto**: una risa, un desenfoque, el golpe de coger el móvil. Es lo que hace que te crean.
- Ordena por cómo se vivió, no por lo bonito. Empieza a mitad de algo.
- Frases cortas, en minúscula y en primera persona. Como en una libreta.
- Dos o tres fotos sobre la mesa resumen una mañana. Con su pie: quién es, dónde está.
- Sonido de sitio: pasos, tazas, viento. Baja la música para que se oiga.

## No hagas
- Estabilizarlo todo. Aquí la mano se nota; pero poco (`mano` 0.6): con más, marea.
- Titulares de anuncio.
- Correr. Un plano de cuatro segundos sin que pase nada puede ser el mejor.
- Fechas o sitios inventados.

## Sus trucos
`fecha` al cambiar de día · `foto` con `polaroid` y pie a mano · `velocidad` 0.5 en una mirada · `look` pelicula o archivo · un plano negro de medio segundo entre dos días.

Paletas: `verano` es la suya; `noche` para lo que se cuenta bajito; `mar` para viajes.
