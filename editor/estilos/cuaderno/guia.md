# Cuaderno

Un cuaderno de cuadros en el que alguien te lo explica dibujando. Recortes con borde blanco, rotulador, tachones y flechas torcidas. Para enseñar, para recetas, para niños mayores y para adultos que se aburren.

```json montaje
{
  "estilo": {"id": "cuaderno", "paleta": "libreta"},
  "planos": [
    {"clip": "puente.mp4", "de": 0.86, "a": 2.95, "persona": {"fondo": "fuera", "borde": 16, "baja": 0.27}, "encuadre": {"sigue": "cara", "zoom": 1.05},
     "piezas": [{"tipo": "lista", "titulo": "Lo que quiere cada uno", "puntos": [{"t": "Robots", "mal": true, "al_decir": "robotics"}, {"t": "Molar", "al_decir": "awesome"}], "en": 0, "pos": 230}]},
    {"escena": {"tipo": "foto", "clip": "despegue.mp4", "marco_foto": "cinta", "alto": 820, "giro": -4}, "dura": 1.5, "entra": "normal",
     "piezas": [{"tipo": "flecha", "de": [250, 1430], "a": [560, 1120], "texto": "¡aquí!", "en": 0.25}]},
    {"clip": "puente.mp4", "de": 5.1, "congela": true, "dura": 2.1, "entra": {"tipo": "papel"}, "persona": {"fondo": "fuera", "borde": 16, "baja": 0.2}, "encuadre": {"x": 0.64, "zoom": [1.0, 1.05]},
     "piezas": [{"tipo": "titular", "texto": "Mano robot", "en": 0.05, "pos": 235}, {"tipo": "marca", "forma": "circulo", "x": 190, "y": 1000, "w": 330, "h": 340, "en": 0.5}, {"tipo": "flecha", "de": [330, 560], "a": [230, 830], "texto": "4 dedos", "en": 0.8}]},
    {"escena": {"tipo": "pasos", "titulo": "Para construirla", "puntos": ["Dibuja la tuya", "Mide el brazo", "Prueba, rompe, repite"], "paso": 0.45}, "dura": 2.3, "entra": "suave"}
  ],
  "musica": {"partes": [{"en": 0, "pasa": "media"}, {"plano": 3, "pasa": "fuerte"}, {"plano": 4, "pasa": "media"}]},
  "subtitulos": {"resaltar": ["robots", "molar"], "traduce": {
    "You have your robotics and I just want to be awesome": "Tú tienes tus robots y yo solo quiero molar"}},
  "portada": {"en": 4.6}
}
```

## Haz
- **Dibuja lo que explicas, cuando lo explicas.** La flecha llega con la palabra, no antes.
- Recorta a la persona y ponla sobre el papel. En los primeros dos segundos ya se ve que esto no es un vídeo normal.
- Tacha lo malo, rodea lo bueno. Un tachón cuenta más que un «no».
- Las fotos, pegadas con cinta y torcidas. Dos grados, no diez.
- Letra a mano grande y pocas palabras: a mano se lee peor.

## No hagas
- Iconos limpios de oficina. Aquí todo tiembla un poco.
- Tres flechas a la vez.
- Fondo de cuadros y vídeo a pantalla completa alternando cada segundo: elige dónde pasa cada parte.

## Sus trucos
`marca` con `tacha` sobre un precio o un mito · `nota` amarilla para el recordatorio · `pasos` para el resumen · `recorte` de un objeto entrando por un lado · un dibujo a medida (`vc guia propia`) para lo que no se puede grabar.

Paletas: `libreta` para casi todo; `pizarra` para clase y ciencia; `azul` para notas técnicas; `kraft` para manualidades y comida.
