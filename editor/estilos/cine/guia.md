# Cine

Un tráiler. Bandas negras, planos que duran, letra fina muy separada y un golpe de sonido que llega cuando ya no lo esperas. Para lanzamientos, historias grandes, viajes y finales.

```json montaje
{
  "estilo": {"id": "cine", "paleta": "oro"},
  "planos": [
    {"clip": "noche.mp4", "de": 5.9, "a": 7.9, "encuadre": {"sigue": "cara", "zoom": [1.0, 1.08]}, "audio": false},
    {"escena": {"tipo": "titular", "texto": "Tuvo una oportunidad", "entrada": "borroso"}, "dura": 1.5, "entra": "suave"},
    {"clip": "cohete.mp4", "de": 0.5, "a": 3.0, "velocidad": 1.25, "encuadre": {"zoom": [1.0, 1.16]}, "audio": false},
    {"clip": "noche.mp4", "de": 7.9, "a": 9.0, "encuadre": {"sigue": "cara", "zoom": [1.75, 1.85]}, "audio": false},
    {"clip": "despegue.mp4", "de": 0.1, "a": 2.4, "velocidad": 0.9, "entra": "suave", "encuadre": {"x": 0.52, "zoom": [1.0, 1.08]}, "audio": false},
    {"escena": {"tipo": "titular", "sobre": "Este otoño", "texto": "*La última señal*", "entrada": "borroso"}, "dura": 2.0, "entra": "normal"}
  ],
  "musica": {"partes": [{"en": 0, "pasa": "suave"}, {"plano": 3, "pasa": "sube", "dura": 2}, {"plano": 5, "pasa": "fuerte"}, {"plano": 6, "pasa": "calla", "dura": 2}]},
  "portada": {"en": 7.0}
}
```

## Haz
- **Imagen, silencio, frase, imagen.** El texto va en su propia pantalla, no encima de lo que se mira.
- Planos de 2 a 4 segundos con un avance casi invisible. Cuando algo explota, la cámara no se mueve.
- Una voz, grave y cerca. Seis frases en todo el vídeo.
- Corta a negro antes de la revelación. Un segundo entero.
- Guarda el plano más grande para el penúltimo lugar; el último es el título.

## No hagas
- Subtítulos que saltan, iconos o emojis.
- Letra gorda. Aquí manda el espacio entre letras.
- Cámara lenta en todo. Una vez.
- Explicar el final.

## Sus trucos
`look` cine o frio para cambiar de mundo · `antes` y `cola`: el sonido del plano siguiente empieza en el negro · `musica.partes` con `sube` y corte seco · `fecha` pequeña abajo para situar.

Paletas: `oro` es la suya; `acero` para thriller y tecnología, `sangre` para terror y deporte.
