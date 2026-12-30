# Cómo está hecho

```
VideoClaud.cmd / .command   doble clic: instala lo que falte y abre la app
vc, vc.cmd                  la misma herramienta desde la terminal; es lo que usa la IA
editor/
  nucleo/      el motor, en Python
  capa/        lo que se dibuja encima del vídeo: una página web que se fotografía
  vision/      caras, siluetas y recortes, con los modelos corriendo en un navegador sin ventana
  estilos/     los 12 estilos: estilo.json, estilo.css, guia.md, sus piezas y su muestra
  guias/       el manual del oficio que lee la IA (`vc guia`)
  banco/       sonidos, instrumentos, iconos, mapas y material de muestra
  estudio/     la app: servidor local, la IA, el piloto automático y la interfaz (web/)
  pruebas/     comprobaciones que acaban en fotos que se miran
```

El programa y el trabajo van aparte. Los canales viven en `~/VideoClaud/canales/<canal>/`, así que actualizar o borrar el programa no toca ningún vídeo. Los modelos que se bajan van a `~/.videoclaud/modelos`.

## De un montaje a un vídeo
`montaje.json` es el vídeo entero: planos, piezas, música y subtítulos ([formato](../editor/guias/montaje.md)). Todo lo demás se calcula.

1. **`montar.compone`** lo convierte en una línea de tiempo por fotogramas: cuánto dura cada plano, qué se dice y cuándo, dónde está la cara, qué hay que recortar.
2. **La base**: ffmpeg hace cada plano por separado (corte, cámara, velocidad, color) y lo guarda. Al tocar un plano solo se rehace ese.
3. **La capa**: `capa/capa.html` dibuja títulos, mapas, marcos, transiciones y personas recortadas en un navegador sin ventana. Cada fotograma tiene una firma con lo que se ve en él; los que no cambian no se vuelven a dibujar.
4. **El sonido**: voces niveladas, música compuesta a medida (`musica.py`), efectos y mezcla, con el volumen que piden las redes.
5. **`revisar`** mide el resultado (sonido, letra, cámara, ritmo) y saca hojas de fotos. Después se lo enseña a otra IA que no sabe nada del vídeo (`espectador.py`): tiene que contar de qué va, dónde se ha perdido y qué sobra. Por debajo de un 8, la que edita no puede entregarlo. La persona ve la nota, los fallos y lo que ha entendido.

La vista previa de la app es **la misma página** que el paso 3 con el vídeo ligero debajo: por eso lo que se ve al editar es lo que sale.

## Decisiones que conviene conocer
- **El texto pasa por detrás de la persona de verdad**: se saca su silueta en cada fotograma. El título busca solo la altura a la que se lee y, si la cabeza toca el borde, se inventa techo por encima (`encuadre.aire`).
- **Los subtítulos se parten como se leen** (`montar.agrupa`): de todas las formas de trocear una frase se queda con la que no deja un «y» o un «los» colgando, y las palabras de enlace aparecen junto a la que les da sentido.
- **La imagen y el sonido van con el mismo reloj** (`medios.EN_HORA`): hay clips en los que uno empieza unas décimas después que el otro, o con huecos en medio. Se rellenan al leerlos; si no, la letra saldría adelantada.
- **Nada se hace dos veces a la vez** (`comun.solo_uno`): la app va escuchando y mirando los clips en cuanto llegan. Si la IA o un montaje piden lo mismo entretanto, esperan a que esté. Todo lo calculado se guarda con la huella del clip.
- **Un corto sabe de dónde sale** (`largo.py`): copia su trozo sin volver a comprimirlo, mide dónde ha caído de verdad el corte comparando el sonido, y hereda lo que se dice en vez de escucharlo otra vez.
- **La voz se corta en el silencio** (`mezcla._corte`): la imagen cambia donde diga el montaje y el sonido, en el punto más callado entre dos palabras.
- **La cámara es un cálculo por fotograma** (`camara.py`), no un filtro de zoom: no va a saltos y sabe seguir una cara. Lo mismo se usa para pegar piezas a ella (`"sigue": "cara"`).
- **Un clip de móvil entra bien venga como venga**: los HDR de iPhone y Android pasan por una tabla de color propia (`medios.py`) y el temblor lo quita `pulso.py`, que mide cuánto se mueve la imagen entera. Los dos son nuestros porque el ffmpeg de Mac ya no trae los suyos.
- **Las piezas son módulos sueltos**: `{ tipo(e, ctx) { return { n, d, pinta(t) } } }`. Se dibujan según el segundo, sin animaciones de CSS, para que cada fotograma salga siempre igual. Una hecha a medida es un archivo en la carpeta del vídeo.
- **Las conversaciones se montan con lo que se oye y lo que se ve**: `juntos.py` cuadra cámaras y micros comparando su sonido (al milisegundo, y sin confundir dos tomas), `quien.py` separa las voces y las casa con las caras mirando qué boca se mueve, y `charla.py` reparte los planos.
- **La música se compone** a partir de instrumentos grabados y sintetizadores propios: se sabe dónde cae cada golpe y por eso los cortes van con ella.
- **Lo que se puede poner está escrito en un solo sitio**, `capa/piezas/catalogo.json`: de ahí salen los formularios de la app, la ayuda de `vc piezas` y los avisos cuando un campo está mal.

## El nombre
El nombre que se ve, la versión y el repositorio del que se actualiza están en `editor/producto.json`. Al subir la `version`, a quien ya lo tenga le sale en Inicio el botón de actualizar con lo que pongas en `novedades`. Si le añades `"contacto"` (una web o un correo), el programa se presenta con él al buscar en Wikimedia Commons, que entonces deja hacer más búsquedas.

## La IA
La app lanza el Claude Code que la persona tiene instalado, con su cuenta, sin tocarlo y sin ver sus claves. Le da el encargo (`estudio/encargo.md`), la ficha del canal y la del vídeo, y solo le deja usar `vc` y los archivos de ese canal. Trabaja en segundo plano y la app cuenta lo que hace en palabras normales. Puede hacer preguntas con botones. No puede publicar.

## La app
`servidor.py` solo escucha en este ordenador y solo contesta a su propia página. Para el móvil abre otra puerta, con una llave en la dirección, que solo sirve para subir clips, leer el guion y aprobar. No guarda claves en los archivos del canal.

## Otro programa con este motor
Un repositorio puede llevar una copia de `editor/` y un `sitio.json` en la raíz que diga dónde están sus carpetas: entonces el taller es ese repositorio y hay un solo canal. Con una extensión (`"extension"` en `sitio.json`) añade órdenes, encargos, piezas y rutas a la app sin tocar el motor.
