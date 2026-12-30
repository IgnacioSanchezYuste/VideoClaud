# Cuaderno

Un cuaderno de cuadros en el que alguien te lo explica dibujando. Recortes con borde blanco, rotulador, tachones y flechas torcidas. Para enseñar, para recetas, para niños mayores y para adultos que se aburren.

```json montaje
{
  "estilo": {"id": "cuaderno", "paleta": "libreta"},
  "planos": [
    {"clip": "puente.mp4", "de": 1.94, "a": 4.0, "persona": {"fondo": "fuera", "borde": 16, "baja": 0.27}, "encuadre": {"sigue": "cara"}, "motivo": "la pregunta",
     "piezas": [{"tipo": "titular", "texto": "¿Cómo se llega\nal *espacio*?", "en": 0, "pos": 250}]},
    {"escena": {"tipo": "foto", "clip": "despegue.mp4", "velocidad": 0.45, "marco_foto": "cinta", "alto": 900}, "dura": 5, "entra": "normal", "motivo": "la explicación, sobre la foto",
     "piezas": [{"tipo": "flecha", "de": [420, 1440], "a": [540, 1120], "texto": "1. echa gas hacia abajo", "en": 0.4, "dura": 4.6, "color": "tinta"},
       {"tipo": "flecha", "de": [420, 420], "a": [560, 680], "texto": "2. y sale hacia arriba", "en": 2.4, "dura": 2.6}]},
    {"escena": {"tipo": "lista", "titulo": "Lo que hace falta", "puntos": ["Mucho gas, muy deprisa", "Pesar poco", "Ir a 8 km por segundo"], "paso": 0.6}, "dura": 2.8, "entra": "suave"}
  ],
  "musica": {"partes": [{"en": 0, "pasa": "media"}, {"plano": 2, "pasa": "fuerte"}, {"plano": 3, "pasa": "media"}]},
  "subtitulos": {"resaltar": ["espacio"], "traduce": {
    "and I just want to be awesome in space.": "Yo solo quiero molar en el espacio."}},
  "portada": {"en": 1.2}
}
```

## Haz
- **Dibuja lo que explicas, cuando lo explicas.** La flecha llega con la palabra, no antes, y se queda hasta que se ha entendido.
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
