# El archivo del montaje

`videos/V001 …/montaje.json` es el vídeo entero. Guárdalo pronto y cámbialo poco a poco: la persona lo ve al momento. Un campo mal escrito no se ignora, te dice cuál es: pasa `vc comprobar V001` después de cada cambio gordo.

```json montaje
{
  "titulo": "El error de la luz",
  "estilo": "impacto",
  "formato": "9:16",
  "idioma": "es",
  "planos": [
    {"clip": "yo.mp4", "de": 0.4, "a": 2.6, "encuadre": {"sigue": "cara"}, "motivo": "de qué va",
     "piezas": [{"tipo": "titular", "texto": "TU LUZ\n*TE HUNDE*", "en": 0, "detras": true}]},
    {"clip": "yo.mp4", "de": 3.1, "a": 5.4, "encuadre": {"sigue": "cara", "zoom": 1.12}, "motivo": "otra idea, un poco más cerca"},
    {"escena": {"tipo": "dato", "valor": 73, "despues": "%", "texto": "se va antes del segundo 3"}, "dura": 2.2}
  ],
  "musica": {"genero": "trap", "partes": [{"en": 3.0, "pasa": "calla", "dura": 0.5}]},
  "subtitulos": {"resaltar": ["luz", "hunde"]}
}
```

## Arriba del todo
| campo | qué es |
|---|---|
| `estilo` | `"impacto"` o `{"id": "impacto", "paleta": "acido", "color_marca": false, "acento": "#ff5a36"}`. `vc estilos` los enseña |
| `formato` | `9:16`, `4:5`, `1:1`, `16:9`. `variantes: ["1:1"]` lo entrega además en otros |
| `idioma` | `es`, `en`… el de lo que se dice |
| `planos` | lo que se ve, en orden. Un plano dura lo que diga él; no hay huecos |
| `elementos` | piezas sueltas por encima, con el segundo del vídeo o al decir algo |
| `voces` | voz grabada aparte: `{"archivo": "voz.wav", "plano": 2, "de": 0, "a": 4}` |
| `narracion` | cómo se leen los `narra`: `{"voz": "nora", "velocidad": 1.05, "pausa": 0.25}` o `{"archivo": "mi_voz.wav"}` si la ha grabado la persona (se reparte sola). `"pronuncia": {"iPhone": "aifon"}`: cómo suena un nombre, que en pantalla sigue bien escrito |
| `musica` | `{"genero": "trap"}`, `{"archivo": "tema.mp3", "de": 12}` o `false`. Ver `vc guia sonido` |
| `sonidos` | efectos puestos a mano: `{"sonido": "boom-hit-soft", "al_decir": "nunca", "vol": -6}`. Los de cortes y piezas los pone el estilo |
| `efectos` | `false` quita los que pone el estilo; un número los sube o baja en dB |
| `subtitulos` | `false` o `{"resaltar": ["palabra"], "corrige": {"clod": "Claude"}, "modo": "salta", "tam": 1.25}`. `resaltar` admite varias seguidas (`"300 euros"`). El modo del estilo suele acertar; los demás: `palabras salta bloque caja linea maquina` y `franja`, la frase entera y quieta sobre una banda: se lee encima de lo que sea y es la de los diálogos y las traducciones. `tam` los agranda. Lo que el programa no ha oído, a mano: `"manual": [{"texto": "¿Qué?", "en": 19, "dura": 0.6}]` |
| `pitar` | `["palabra"]`: un pitido la tapa cada vez que se dice, y en los subtítulos sale `p••••••`. Para tacos, nombres y datos que no deben oírse |
| `portada` | `{"en": 3.2, "texto": "DOS O TRES\n*PALABRAS*"}`. Sin `en`, elige el mejor momento (ojos abiertos, mirando, con gesto). El título se pone solo donde mejor queda; para mandarlo tú, `detras` o `pos` (`arriba centro abajo`) |
| `look` | color de todos los planos; si no, el del estilo |
| `persona_fina` | `true`: recorta mejor el pelo. Tarda más; solo si la silueta se nota |

En `vc material`, las palabras con `(?)` detrás no se oyen claras. Antes de ponerlas en grande o de citarlas, mira por el sentido si están bien; si no, ponlas bien en `corrige`. Si dudas entre dos, pregúntalo o no te apoyes en ellas. Y no subtitules un error porque «es lo que ha oído el programa»: los nombres propios y las cifras se comprueban.

## Un plano
De qué sale, uno de los tres:
- `"clip": "yo.mp4", "de": 3.1, "a": 5.4`: ese trozo. Con `dura` en vez de `a`, desde `de` y lo que dure.
- `"imagen": "foto.jpg", "dura": 2`: una foto. En los estilos de historia ya se mueve sola un pelo; en los demás, `"encuadre": {"zoom": [1, 1.05]}`.
- `"escena": {"tipo": "mapa", …}, "dura": 4`: una pantalla dibujada entera; vale cualquier pieza. `"fondo"` y `"tono"` dentro cambian lo de detrás.

Lo demás:
| campo | qué hace |
|---|---|
| `narra` | lo que dice la voz en ese plano. El plano dura lo que se tarda en decirlo. Una frase puede repartirse en varios planos seguidos |
| `espera`, `respira` | segundos de silencio antes y después de lo que se narra |
| `pulsos` | dura tantos golpes de la música: `1`, `2`, `4`. Para montajes al ritmo |
| `velocidad` | `0.5` a cámara lenta, `2` acelerado. Si cambia por el camino, `[[segundo, velocidad], …]`: `[[0, 1], [0.8, 0.25], [1.8, 0.25], [2, 1]]` frena justo en el gesto. Así va sin su sonido |
| `congela`, `reves` | `"congela": true` con `dura` para el tiempo en `de`; `"reves": true` lo pasa hacia atrás (8 s como mucho) |
| `encuadre` | la cámara; justo debajo |
| `entra` | cómo llega: `"normal"`, `"fuerte"` o `"suave"` (las del estilo), o `{"tipo": "papel", "dura": 0.5}`. Sin nada, corte seco: es lo normal |
| `tapa` | se sigue oyendo este plano, pero se ve otra cosa: `{"clip": "mesa.mp4", "de": 2}` o `{"imagen": "foto.jpg"}`. Solo lo que se está nombrando |
| `marco` | el vídeo deja sitio a los gráficos: `abajo arriba tarjeta lado burbuja esquina foto cine pantalla fuera`. Con opciones: `{"tipo": "tarjeta", "salta": true, "fondo": "papel"}`; con `salta`, la cabeza se sale de la tarjeta |
| `persona` | la persona, separada del fondo: `"gris"`, `"desenfoque"`, `"oscuro"`, `"color"`, `"fuera"` (la recorta sobre un fondo dibujado) o `{"fondo": "fuera", "borde": 14, "color": "#ffffff"}`. Recortada baja sola para que el título asome por detrás; `baja` (0 a 0.36) lo fija a mano |
| `abajo` | pantalla partida: `{"clip": "otro.mp4", "de": 0, "encuadre": {…}}` va en la mitad de abajo. También una foto: `{"imagen": "producto.jpg"}` |
| `audio` | `false` lo calla; un número sube o baja su sonido en dB (`-6`) |
| `antes`, `cola` | el sonido empieza antes o acaba después que la imagen, en segundos: `"antes": 0.2` engancha dos planos |
| `look`, `igualar`, `estabilizar` | color de ese plano; `igualar: true` corrige una toma oscura o verdosa; `estabilizar: true` quita el temblor de un clip grabado con la mano (acerca la imagen un 10 % como mucho); el borrador ya se lo pone a los que tiemblan |
| `quien` | quién habla (1, 2 o un nombre): en entrevistas cambia el color del subtítulo. Con nombres (`"Marta"`, `"Él"`) y el modo `franja`, sale además una etiqueta encima de cada frase (`"nombres": false` en `subtitulos` la quita): ponlos siempre que se oiga a alguien sin verle hablar. `"voces"` lo mira palabra a palabra en el sonido, para planos en los que hablan varios |
| `subtitulos` | `false` en ese plano |
| `piezas` | las que van con ese plano; `en` cuenta desde que empieza |
| `motivo` | para qué está ese plano, en tres palabras. Si no sabes ponerlo, sobra |

### La cámara: `encuadre`
| | |
|---|---|
| `zoom` | `1.12`, o `[1, 1.08]` para que se acerque durante el plano. Lo normal es no ponerlo: la cámara, quieta. No pasa de lo que aguanta el clip sin verse borroso |
| `sigue` | `"cara"`: la cara siempre en su sitio aunque se mueva, sin que baile la imagen. Si el clip es más ancho que el vídeo y no dices nada, ya busca a la persona. Si salen varias personas, `1`, `2`… contando desde la izquierda. `altura_cara` (0.36) la sube o la baja |
| `x`, `y` | qué parte se ve, de 0 a 1 (0.5 es el centro) |
| `movimiento` | `empuje` (arranca deprisa y se posa), `golpe` (de golpe y se queda), `suave`, `temblor` (un impacto), `latido` |
| `golpes` | `[1.2, 1.8]`: un empujón en cada uno de esos segundos del plano |
| `puntos` | `[[0, 1, 0.5, 0.5], [1.5, 1.9, 0.7, 0.3]]`: segundo, zoom, x, y. Recorre una foto o una pantalla |
| `relieve` | solo fotos y planos congelados: de 0 a 1, separa a la persona o la cosa del fondo y al moverse parece que hay profundidad. `0.35` se nota lo justo. Necesita algo de `zoom` |
| `mano` | `1`: cámara en mano |
| `aire` | de 0 a 0.35: inventa techo encima de una cabeza pegada al borde, para que quepa un título. Con un título `detras` va solo |
| `giro` | grados, o `[-1, 1.5]` |
| `modo` | `"encajar"`: se ve entero, con el fondo borroso. Un clip horizontal en un vídeo vertical se queda en un tercio de la pantalla: úsalo solo para lo que no se entiende recortado (una pantalla, un partido). Con `"recorta": 0.35` pierde esa parte de los lados (`x` dice cuáles) y se ve bastante más grande |

Un clip horizontal en un vídeo vertical llena la pantalla y pierde los lados: elige tú qué parte se ve. Sale una persona: `sigue`. Está en otro sitio (una mano, una máquina, un plato): `x`. Míralo con `vc foto` antes de dar el plano por bueno. Las franjas negras que traiga un clip se quitan solas.

### Varias cámaras, micro aparte y gente que habla
`vc material` dice qué clips se grabaron a la vez, dónde se oye mejor y qué cara es la de cada voz. No hace falta cuadrar nada a mano:
- `"micro": "solapa.wav"` en el montaje: se ve la cámara y se oye el micro, en todos los planos en los que grababa.
- `"tapa": {"clip": "camara2.mp4", "encuadre": {"sigue": "cara"}}` sin `de`: el mismo instante, desde la otra cámara. Igual en `abajo`.
- `vc borrador` ya reparte los planos de una conversación: quien habla, a ratos quien escucha y los dos cuando se cruzan. Parte de ahí.

## Una pieza
`vc piezas` las enseña todas y `vc piezas mapa dato cita` los campos de las que vayas a usar, con un ejemplo (de una vez, no de una en una). Todas admiten:
- **Cuándo**: `en` (segundo del vídeo, o del plano si va en `piezas`), `dura`, y lo mejor: `"al_decir": "la palabra"`, que la clava a la voz aunque cambies el montaje (`"casa#2"`: la segunda vez que se dice). `hasta_decir` la quita. Lo que sigue en varios planos (un producto, un marcador) va en `elementos` con `"plano": 3, "hasta_plano": 5`: no calcules tú cuánto dura, que cambia con la voz.
- **Dónde**: `pos` (`arriba centro abajo`, una altura en px, o `[x, y]`), `ancho`, `alinea`, `escala`, `detras` (detrás de la persona), `"sigue": "cara"` (va pegada a la cara y se mueve con ella).
  **Mejor no digas `pos`**: sin él, el texto busca solo el sitio en el que no tapa ninguna cara, ni los subtítulos, ni otro texto. Con `pos` se respeta lo que digas, aunque tape. Igual con `subtitulos.y`.
  Con `detras`, el programa elige la altura a la que se lee, pone un renglón por detrás de la cabeza y el otro por delante si hace falta, y oscurece un poco el fondo si las letras no contrastan.
- **Cómo**: `color` (`"#ff5a36"` o uno del estilo: `acento acento2 tinta papel fondo`), `tono` (`acento acento2 papel oscuro`), `ya` (sin entrada), `queda` (sin salida), `sonido` (otro efecto, o `false`), `sin_subtitulos` (los quita mientras está; en las que ya dicen lo mismo va solo).

En los puntos de una lista también vale `al_decir`: cada uno sale al nombrarlo.

```json pieza
{"tipo": "lista", "titulo": "Lo que cambia", "puntos": [{"t": "La luz", "al_decir": "la luz"}, {"t": "El fondo", "al_decir": "el fondo"}]}
```

El lienzo mide 1080 × 1920 en vertical. La zona donde las redes no ponen botones va de 60 a 960 a lo ancho y de 220 a 1540 a lo alto; las piezas ya se colocan solas ahí.

## Cambiarlo sin romperlo
Lo que cuelga de un plano se mueve con él si lo haces con `vc tocar`:
- `vc tocar V001 '{"que": "corta", "t": 3.2}'`
- `vc tocar V001 '{"que": "tramos", "rangos": [[4.1, 5.0], [7.2, 7.9]]}'` quita esos trozos y junta lo demás
- `vc tocar V001 '{"que": "mueve", "i": 4, "a": 1}'` (el primero es el 0)
- `vc limpiar V001` quita silencios, muletillas y repeticiones (`--prueba` solo las enseña)
