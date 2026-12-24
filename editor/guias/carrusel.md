# Un carrusel a partir del vídeo

Lo mismo que cuenta el vídeo, para quien prefiere pasar fotos. No es el vídeo a trozos: es otra pieza, y se tiene que entender sin haberlo visto.

1. `vc frases V001` y mira el montaje: quédate con la idea y con lo que se guardaría alguien (pasos, cifras, comparación, lista). Si no hay nada que guardar, dilo y propón otra cosa.
2. Escribe `videos/V001 …/carrusel.json` con entre 5 y 9 láminas. Cada una es un plano del montaje, sin duración: `clip` y `de`, `imagen` o `escena`, con sus `piezas`, `marco` y `persona`. Salen quietas y con el estilo del vídeo.
3. `vc carrusel V001` las dibuja en `publicar/V001 …/carrusel/`, y un PDF para LinkedIn. Ábrelas todas y arregla lo que no se lea en pequeño.

```json laminas
[
  {"clip": "yo.mp4", "de": 2.1, "encuadre": {"sigue": "cara"}, "piezas": [{"tipo": "titular", "texto": "Tres fallos que\n*arruinan* tu voz", "detras": true}, {"tipo": "rotulo", "texto": "Desliza →", "pos": "abajo", "alinea": "der"}]},
  {"escena": {"tipo": "numeral", "numero": "1", "texto": "Hablas *lejos* del micro"}},
  {"clip": "yo.mp4", "de": 5.2, "persona": "gris", "piezas": [{"tipo": "gancho", "texto": "Un palmo. Ni más ni menos."}]},
  {"escena": {"tipo": "comparativa", "a": {"titulo": "Lejos", "puntos": ["Suena a baño", "Se oye la nevera"]}, "b": {"titulo": "A un palmo", "puntos": ["Suena a ti", "No se oye nada más"]}, "gana": "b"}},
  {"escena": {"tipo": "titular", "texto": "Guárdalo para\n*la próxima vez*"}}
]
```

- **La primera** promete algo concreto y deja a medias. Es la portada: se decide ahí. «Desliza» ayuda.
- **La segunda** ya da algo: mucha gente la ve primero, porque la red la enseña cuando no pasaste de la portada.
- **Una idea por lámina**, veinte palabras como mucho. Lo que no quepa, a otra.
- Alterna: cara, número, dibujo, foto. Dos seguidas iguales aburren.
- **La penúltima** resume todo en una lista: es la que se guarda. **La última** pide una sola cosa.
- Caras y texto grandes: en el móvil se ve a un tercio de tamaño.

El archivo entero: `{"formato": "4:5", "laminas": [ … ], "texto": "lo que se escribe al publicarlo"}`. `formato` puede ser `1:1` o `9:16` (TikTok). El texto no repite las láminas: cuenta por qué te importa y acaba en una pregunta.
