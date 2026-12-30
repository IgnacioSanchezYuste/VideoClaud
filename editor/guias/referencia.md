# Aprender de un vídeo que gusta

Se copia **el oficio**, no el vídeo: ni sus imágenes, ni sus frases, ni su música, ni su logo. Sale un estilo propio que se podrá elegir como los demás.

1. `vc referencia ruta/al/video.mp4` mide el ritmo, los colores, la voz y el sonido, y saca una hoja de fotogramas. Mírala despacio.
2. Escribe para ti qué lo hace especial, en cinco líneas: qué letra y cómo entra, cuándo corta, qué hace la cámara, qué colores, qué se oye. Si la persona ha dicho qué le gusta, eso pesa el doble.
3. Mira los estilos que hay (`vc estilos`) y elige el que más se acerque en **movimiento y ritmo**; los colores y las letras se cambian.
4. Crea `estilos/<nombre>/estilo.json` en la carpeta del canal, partiendo de ese y con solo lo que cambia:

```json estilo
{
  "parte_de": "editorial",
  "nombre": {"es": "Mi estilo", "en": "My style"},
  "lema": {"es": "Letra fina, cortes largos y un solo color", "en": "Thin type, long cuts and one colour"},
  "paletas": {"propia": {"fondo": "#10110f", "tinta": "#f5f1e6", "acento": "#ff7a45", "acento2": "#8fd3c8", "papel": "#f5f1e6", "negro": "#10110f"}},
  "fuentes": {"titulo": "Instrument Serif"},
  "subtitulos": {"modo": "linea", "y": 1420},
  "transicion": {"normal": "fundido", "fuerte": "blanco"},
  "musica": {"genero": "piano"},
  "ritmo": {"plano_max": 4.5, "algo_cada": 3.5},
  "portada": {"tipo": "titular", "tam": 170}
}
```
`portada` es la pieza con la que se escribe el título en la portada, con sus campos.

Las letras que hay:
- **De cartel**: `Anton`, `Bebas Neue`, `League Gothic`, `Big Shoulders`, `Archivo`, `Dela Gothic One`, `Rubik Mono One`, `Unbounded`
- **Limpias**: `Inter Tight`, `Geist`, `Instrument Sans`, `Hanken Grotesk`, `Outfit`, `Space Grotesk`, `Bricolage Grotesque`
- **Con remates**: `Instrument Serif`, `Bodoni Moda`, `Playfair Display`, `Newsreader`, `Fraunces`, `Young Serif`, `Abril Fatface`, `Old Standard TT`, `IM Fell Double Pica`, `UnifrakturCook`
- **Divertidas**: `Bagel Fat One`, `Titan One`, `Fredoka`
- **A mano**: `Gochi Hand`, `Permanent Marker`, `Caveat`, `Reenie Beanie`, `Shadows Into Light`, `Covered By Your Grace`
- **De máquina**: `JetBrains Mono`, `DM Mono`, `Martian Mono`, `Courier Prime`, `Special Elite`

Si la suya no está, elige la que más se parezca en peso y anchura. El acento tiene que leerse sobre el fondo.

5. Al lado, `guia.md` con diez o doce líneas: cómo se edita en este estilo, qué se hace siempre y qué nunca. Es lo que leerás la próxima vez.
6. Pruébalo. Haz un vídeo pequeño o cambia el estilo de uno que ya esté (`"estilo": "mi-estilo"`), y compara `vc foto` con la hoja de la referencia. Ajusta hasta que se reconozca la intención.

Termina diciendo en qué se parece y en qué lo has hecho distinto a propósito.
