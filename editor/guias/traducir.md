# El mismo vídeo en otro idioma

Primero, otra versión: `vc version V001 "inglés" --idioma en`. Comparte los clips y tiene su propio montaje. En su `montaje.json`, pon `"idioma": "en"`: cambian los números, los países del mapa y las voces.

## Qué hay que traducir
Todo lo que se lee: títulos, rótulos, piezas, portada y textos para publicar. Con las letras más largas, comprueba que caben (`vc foto`). Lo que está dentro de una imagen (una captura, un cartel) no se toca: se explica con un rótulo.

Traduce **lo que quiere decir**, no las palabras: los chistes, las medidas, las monedas y las referencias, a las del sitio. El principio, reescríbelo de cero en el otro idioma con `vc guia ganchos`: es lo que peor se traduce.

## La voz
Hay dos caminos. Si el encargo no dice cuál, y se ve hablar a la persona, el primero.

**Su voz con subtítulos.** Es lo más honrado y lo que mejor funciona. Saca las frases con `vc frases V001` y ponlas todas en `traduce`; cada una ocupa el tiempo de la suya. Con el modo `franja` sale la frase entera, que es como se lee una traducción. Si hablan varios, pon su nombre en el `quien` de cada plano: quien no entiende el idioma no sabe quién ha dicho qué, y la etiqueta se lo dice:

```json montaje
{"planos": [{"clip": "yo.mp4", "de": 0, "a": 6}],
 "idioma": "en",
 "subtitulos": {"modo": "franja", "traduce": {"esto es lo que se dice en el clip de prueba para que salgan los subtítulos": "This is what they say in the clip"}, "resaltar": ["clip"]}}
```
La frase de la izquierda va tal cual la da `vc frases`. Tiene que caber en el mismo tiempo: si se queda larga, dila con menos. `vc comprobar` avisa de las que falten.

**Otra voz encima.** Para vídeos sin cara o con voz de IA. Cambia cada `narra` por su traducción (la duración se ajusta sola) y elige una voz que hable ese idioma. Si se ve a la persona hablando, baja la suya sin quitarla (`"audio": -22`), pon la nueva con `voces` y empieza medio segundo después: como en los documentales. No se le cambia la boca ni se imita su voz.

## Lo que cuelga de las palabras
`al_decir` sigue buscando lo que **suena**. Con subtítulos traducidos no cambies esos campos; con voz nueva, sí: ahora se dice otra cosa.

## Al acabar
Míralo entero sin acordarte del original. Si algo suena traducido, cámbialo. Luego `vc guia textos` en el otro idioma y `vc entregar`.
