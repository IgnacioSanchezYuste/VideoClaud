# Cine

Un tráiler. Bandas negras, planos que duran, letra fina muy separada y un golpe de sonido que llega cuando ya no lo esperas. Para lanzamientos, historias grandes, viajes y finales.

```json montaje
{
  "estilo": {"id": "cine", "paleta": "oro"},
  "planos": [
    {"clip": "despegue.mp4", "de": 0.0, "a": 2.3, "velocidad": 0.9, "encuadre": {"x": 0.52}, "audio": false, "motivo": "se fue"},
    {"escena": {"tipo": "titular", "texto": "Se fue\na las estrellas", "entrada": "borroso"}, "dura": 1.7, "entra": "suave"},
    {"clip": "noche.mp4", "de": 5.9, "a": 7.9, "encuadre": {"sigue": "cara", "zoom": [1.0, 1.05]}, "audio": false, "motivo": "y volvió otro"},
    {"escena": {"tipo": "titular", "texto": "Cuarenta años después\nha vuelto", "entrada": "borroso"}, "dura": 1.9, "entra": "suave"},
    {"escena": {"tipo": "titular", "sobre": "Este otoño", "texto": "*La última señal*", "entrada": "borroso"}, "dura": 2.0, "entra": "normal"}
  ],
  "musica": {"partes": [{"en": 0, "pasa": "suave"}, {"plano": 3, "pasa": "sube", "dura": 2}, {"plano": 4, "pasa": "fuerte"}, {"plano": 5, "pasa": "calla", "dura": 2}]},
  "portada": {"en": 5.2}
}
```

## Haz
- **Que se sepa de quién va y qué le pasa.** Las pantallas de texto, leídas seguidas, son una frase que se entiende sola.
- Imagen, silencio, frase, imagen. El texto va en su propia pantalla, no encima de lo que se mira.
- Planos de 2 a 4 segundos, quietos o con un avance casi invisible (de 1 a 1.05). Cuando algo explota, la cámara no se mueve.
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
