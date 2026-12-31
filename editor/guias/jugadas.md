# Jugadas: momentos que se recuerdan

Un vídeo necesita **una**. Elige la que salga de la historia, no la más vistosa, y cámbiala hasta que sea de ese vídeo: los números, las palabras y los segundos de aquí son de ejemplo. Una jugada se entiende sin explicarla: si alguien puede preguntar «¿y eso qué ha sido?», quítala.

## Quién es, en dos segundos
La más útil y la que más se olvida. La persona, quieta y entera, y al lado quién es y qué le pasa. A partir de ahí se puede contar cualquier cosa.

```json planos
[{"clip": "yo.mp4", "de": 0.4, "a": 3.0, "encuadre": {"sigue": "cara"},
  "piezas": [{"tipo": "nombre", "nombre": "Luis, 34 años", "cargo": "Ayer le cerraron el taller", "en": 0.3, "dura": 2.4}]}]
```

## Los dos en pantalla
Una conversación se sigue si se ve a quien habla y a quien escucha. Uno arriba y otro abajo, cada uno con su nombre la primera vez.

```json planos
[{"clip": "yo.mp4", "de": 0.5, "a": 4.0, "encuadre": {"sigue": "cara"}, "abajo": {"clip": "yo.mp4", "de": 5.5, "encuadre": {"sigue": "cara"}}}]
```

## El título detrás de la persona
Para el principio. La persona tapa parte de las letras y parece que está dentro de ellas.

```json planos
[{"clip": "yo.mp4", "de": 0.4, "a": 2.8, "encuadre": {"sigue": "cara"},
  "piezas": [{"tipo": "titular", "texto": "NADIE ME\n*AVISÓ*", "en": 0, "detras": true}]}]
```
Dos líneas cortas, de 4 a 9 letras. El plano, medio o más abierto: con la cara muy cerca no queda sitio. El programa busca solo la altura a la que se lee.

## Parar el tiempo y presentar
La imagen se congela en el gesto más raro, la persona se recorta como una pegatina y sale un cartel. Para presentar a alguien, para «sí, ese soy yo» o para una nota al margen.

```json planos
[{"clip": "yo.mp4", "de": 1.0, "a": 2.6, "encuadre": {"sigue": "cara"}},
 {"clip": "yo.mp4", "de": 2.6, "congela": true, "dura": 1.9, "persona": {"fondo": "fuera", "borde": 14}, "encuadre": {"sigue": "cara"},
  "piezas": [{"tipo": "titular", "texto": "LUIS\n*34 AÑOS*", "en": 0.1, "detras": true}, {"tipo": "rotulo", "texto": "Aún no lo sabe", "en": 0.8, "pos": "abajo"}]},
 {"clip": "yo.mp4", "de": 2.6, "a": 4.4, "encuadre": {"sigue": "cara"}}]
```
Calla la música mientras está congelado: `{"plano": 2, "pasa": "calla", "dura": 1.8}` en `musica.partes`.

## Un cartel que la persigue
La etiqueta va pegada a su cabeza y se mueve con ella, como si estuviera en la escena. Para lo que piensa y no dice, para poner nombre a cada uno o para un marco que la «detecta».

```json planos
[{"clip": "yo.mp4", "de": 0.6, "a": 3.4, "encuadre": {"zoom": 1.0, "x": 0.25},
  "piezas": [{"tipo": "marca", "forma": "esquinas", "sigue": "cara", "en": 0.2}, {"tipo": "rotulo", "texto": "Lleva 9 cafés", "sigue": "cara", "en": 0.7}]}]
```
Luce cuando la persona se mueve y la cámara no: aquí, sin `sigue` en el `encuadre`.

## El silencio
Lo más fuerte del vídeo se dice sin música, más cerca y sin nada en pantalla. Es el único acercamiento de todo el vídeo; por eso se nota.

```json montaje
{"estilo": "impacto", "planos": [
  {"clip": "yo.mp4", "de": 0.5, "a": 3.0, "encuadre": {"sigue": "cara"}},
  {"clip": "yo.mp4", "de": 3.0, "a": 5.4, "encuadre": {"sigue": "cara", "zoom": 1.22}},
  {"clip": "yo.mp4", "de": 5.4, "a": 7.5, "encuadre": {"sigue": "cara"}}],
 "musica": {"partes": [{"plano": 2, "pasa": "calla", "dura": 2.4}, {"plano": 3, "pasa": "fuerte"}]}}
```

## Una palabra ocupa la pantalla
Un golpe de medio segundo entre dos planos, sin subtítulo. Una vez por vídeo; dos ya es un truco.

```json planos
[{"clip": "yo.mp4", "de": 0.5, "a": 2.4, "encuadre": {"sigue": "cara"}},
 {"escena": {"tipo": "palabra", "texto": "*CERO*", "tono": "acento"}, "dura": 0.6},
 {"clip": "yo.mp4", "de": 2.4, "a": 4.0, "encuadre": {"sigue": "cara"}}]
```

## Todo se apaga menos la persona
En la palabra clave el fondo se queda en blanco y negro y la persona sigue en color. Es barato y nadie lo espera.

```json planos
[{"clip": "yo.mp4", "de": 0.5, "a": 2.4, "encuadre": {"sigue": "cara"}},
 {"clip": "yo.mp4", "de": 2.4, "a": 4.6, "persona": "gris", "encuadre": {"sigue": "cara"}}]
```

## La cabeza se sale del cuadro
El vídeo se encoge a una tarjeta, pero la cabeza sobresale. Arriba queda sitio para lo que explica.

```json planos
[{"clip": "yo.mp4", "de": 0.5, "a": 4.5, "encuadre": {"sigue": "cara"}, "marco": {"tipo": "tarjeta", "salta": true},
  "piezas": [{"tipo": "lista", "puntos": ["Un móvil", "Una ventana", "Cero excusas"], "en": 0.5, "paso": 0.8}]}]
```

## La gráfica le da la razón
Habla, el vídeo se aparta, la línea sube o se hunde mientras sigue hablando, y vuelve a pantalla llena para el remate.

```json planos
[{"clip": "yo.mp4", "de": 0.5, "a": 2.0, "encuadre": {"sigue": "cara"}},
 {"clip": "yo.mp4", "de": 2.0, "a": 6.0, "encuadre": {"sigue": "cara"}, "marco": "abajo",
  "piezas": [{"tipo": "linea", "titulo": "Visitas al día", "datos": [210, 190, 230, 205, 980, 1450], "etiquetas": ["L", "M", "X", "J", "V", "S"], "notas": [{"i": 4, "t": "El vídeo de la luz"}], "en": 0.2, "dibuja": 2.6}]},
 {"clip": "yo.mp4", "de": 6.0, "a": 7.6, "encuadre": {"sigue": "cara"}}]
```
Los datos, de verdad y con su fuente. Si no los hay, no hay gráfica.

## Los que se van
Muñecos por toda la pantalla; con la palabra, los que sobran se caen y los que quedan se juntan en el centro. Una proporción que duele de ver.

```json planos
[{"escena": {"tipo": "proporcion", "valor": 3, "de": 60, "antes": "Empezaron *60*", "texto": "Quedaron *3*", "caen": 0.9}, "dura": 3.4}]
```

## El viaje
Un mapa que vuela mientras se cuenta. La ruta se dibuja al nombrarla, y la cámara cambia de altura: primero dónde estamos, luego lo lejos que está. Sin `camara`, sale de `vista` en el segundo `vuela` y se abre hasta que cabe todo.

```json planos
[{"escena": {"tipo": "mapa", "vista": "España", "puntos": [{"lugar": "Sevilla", "en": 0.6}], "rutas": [{"de": "Sevilla", "por": [[-16.5, 28.3], [-23, 15]], "a": [-34, -8], "medio": "barco", "en": 1.4, "dura": 2.8}], "vuela": 1.2, "mueve": 2.2}, "narra": "Salieron de Sevilla con cinco barcos y sin saber a dónde iban de verdad."}]
```

## El documento
Una página de verdad, y la cámara va a la frase que importa mientras se lee. Después, un sello.

```json planos
[{"escena": {"tipo": "documento", "papel": "informe", "cabecera": "INFORME 114", "titulo": "Inspección de la presa", "texto": "Se observan grietas en la cara norte. *No se recomienda llenar el embalse* hasta repararlas."}, "dura": 4,
  "piezas": [{"tipo": "sello", "texto": "IGNORADO", "en": 2.7}]}]
```
El texto, literal y con su fuente. Si es una recreación, dilo en pantalla.

## El tablón
Cuatro o cinco pistas en un tablón, unidas con hilo rojo según se nombran, y al final la cámara se aleja y se ve todo junto. Para misterios, para tramas y también para explicar cómo gana dinero una empresa.

```json planos
[{"escena": {"tipo": "tablon", "nodos": [{"t": "La carta", "imagen": "antigua.jpg", "tinta": "bn"}, {"t": "1937"}, {"t": "El testigo", "imagen": "foto.jpg", "tinta": "bn"}, {"t": "¿Quién?"}], "hilos": [[0, 1], [1, 2], [2, 3]], "paso": 1.1, "abre": true}, "dura": 6}]
```

## Al ritmo
Planos cortos que caen en los golpes de la música: 4, 2, 2, 2, 2 y uno largo para respirar. Para enseñar un sitio, un producto, un antes y después o una semana entera en seis segundos, cuando nadie habla. El ritmo lo dan los cortes: la cámara, quieta. En cada plano, una sola cosa y grande, que se reconozca al momento.

```json montaje
{"estilo": "bruto", "musica": {"genero": "percusion", "vol": -4}, "planos": [
  {"clip": "mesa.mp4", "de": 0.5, "pulsos": 4, "audio": false, "piezas": [{"tipo": "titular", "texto": "TODO EN\n*UN DÍA*", "en": 0}]},
  {"clip": "andando.mp4", "de": 1, "pulsos": 2, "audio": false}, {"imagen": "foto.jpg", "pulsos": 2, "encuadre": {"zoom": [1.05, 1.0]}},
  {"clip": "mesa.mp4", "de": 3, "pulsos": 2, "audio": false}, {"imagen": "antigua.jpg", "pulsos": 2},
  {"clip": "andando.mp4", "de": 5, "pulsos": 6, "velocidad": 0.5, "audio": false}]}
```

## Frenar justo ahí
El plano va a su velocidad, frena en el gesto (el salto, la gota, el portazo) y vuelve a arrancar.

```json planos
[{"clip": "andando.mp4", "de": 1, "velocidad": [[0, 1.6], [0.7, 1.6], [0.85, 0.25], [2.0, 0.25], [2.2, 2]], "dura": 2.8}]
```

## Rebobinar
«Espera, volvamos al principio.» Se repite lo último hacia atrás y a toda prisa, y se cuenta de otra manera.

```json planos
[{"clip": "andando.mp4", "de": 1, "a": 3},
 {"clip": "andando.mp4", "de": 1, "a": 3, "reves": true, "velocidad": 4, "look": "archivo", "piezas": [{"tipo": "rotulo", "texto": "« 1 año antes", "en": 0}]},
 {"clip": "yo.mp4", "de": 0.5, "a": 2.5, "entra": {"tipo": "glitch"}, "encuadre": {"sigue": "cara"}}]
```

## Entrar en una foto
Una sola foto da para dos planos si la cámara sabe a dónde va: primero entera, que se vea qué es; luego, despacio, al detalle del que se habla.

```json planos
[{"imagen": "foto.jpg", "dura": 5, "encuadre": {"puntos": [[0, 1.0, 0.5, 0.5], [1.8, 1.0, 0.5, 0.5], [3.4, 1.6, 0.5, 0.3], [5, 1.6, 0.5, 0.3]]}, "piezas": [{"tipo": "marca", "forma": "circulo", "x": 540, "y": 860, "w": 460, "h": 460, "en": 3.4}]}]
```

## Antes y después, con la cortina
La cortina no va de lado a lado sin más: amaga, vuelve y entonces lo enseña.

```json planos
[{"escena": {"tipo": "antes_despues", "antes": {"imagen": "antes.jpg"}, "despues": {"imagen": "despues.jpg"}, "pasos": [{"en": 0.6, "x": 0.35, "mueve": 0.5}, {"en": 1.3, "x": 0.8, "mueve": 0.4}, {"en": 2.0, "x": 0.06, "mueve": 0.8}]}, "dura": 3.6}]
```

## El producto gira hasta lo que dices
En 3D y sincronizado: dice «la tapa» y la cámara va a la tapa. Si en el mismo plano hay un título o un precio, el producto se aparta solo y nada se pisa; `deja` (`arriba`, `abajo`, `izquierda` o `derecha`) es para mandarlo tú.

```json planos
[{"escena": {"tipo": "producto3d", "modelo": "producto.glb", "gira": -30, "zoom": 1, "pasos": [{"en": 0.2, "gira": 20, "zoom": 1.1, "mueve": 1.6}, {"en": 2.2, "gira": 60, "sube": 12, "zoom": 1.35, "mira": [0, 0.6, 0], "mueve": 1.6}], "puntos": [{"t": "Tapa de acero", "sub": "No gotea", "donde": [0, 0.9, 0], "en": 3}]}, "dura": 5}]
```

## Un color por golpe de música
Mientras gira, una cortina recorre el producto y sale en otro color. Si el modelo trae los suyos (`vc material` los dice), pon su nombre: `"variante": "arena"`. Si no, píntalo tú: una parte por su nombre, o `todo`. Que cada cambio caiga en un pulso.

```json planos
[{"escena": {"tipo": "producto3d", "modelo": "producto.glb", "gira": -40, "vel": 14, "variante": {"todo": "#f2f0ea"}, "pasos": [{"en": 0.7, "gira": 20, "mueve": 1, "variante": {"todo": "#ff6a3d"}}, {"en": 2, "gira": 80, "zoom": 1.15, "mueve": 1, "variante": {"todo": "#5b7cff"}}]}, "dura": 3.6}]
```

## La pantalla que se usa sola
Una captura dentro de un móvil, con el dedo tocando y la cámara acercándose al botón. Mejor que grabar la pantalla entera.

```json planos
[{"escena": {"tipo": "telefono", "imagen": "captura.png", "toques": [{"x": 0.5, "y": 0.62, "en": 1.4}], "pasos": [{"en": 0.8, "x": 0.5, "y": 0.6, "zoom": 1.7, "dura": 1.6}]}, "dura": 3.2}]
```

## Hablar consigo mismo
Dos personajes con una sola persona: cada uno, a un lado del encuadre, con otro color de subtítulo y otro tono de imagen. Para objeciones: «ya, pero es que yo no tengo tiempo».

```json planos
[{"clip": "yo.mp4", "de": 0.5, "a": 2.3, "encuadre": {"zoom": 1.2, "x": 0.3, "y": 0.3}, "quien": 1},
 {"clip": "yo.mp4", "de": 2.3, "a": 4.0, "encuadre": {"zoom": 1.2, "x": 0.7, "y": 0.3}, "quien": 2, "look": "frio"}]
```

## El bucle
La última frase se queda a medias y la termina la primera. Quien lo vuelve a ver no nota el corte, y se queda. Corta el último plano justo donde empieza el primero, sin cierre ni música que se apague (`{"pasa": "fin"}` no se usa aquí).

## Inventar una
Si ninguna sirve, hazla a medida: `vc guia propia` explica cómo dibujar una animación que solo existe en este vídeo. Suele ser lo que de verdad lo hace distinto.
