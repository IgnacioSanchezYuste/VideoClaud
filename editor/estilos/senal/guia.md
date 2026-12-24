# Señal

Alguien ha entrado en el sistema. Letra de terminal, marcos de seguimiento y fallos de imagen contados con los dedos. Para tecnología, IA, ciberseguridad, videojuegos y cualquier historia que pase en una pantalla.

```json montaje
{
  "estilo": {"id": "senal", "paleta": "ambar"},
  "planos": [
    {"clip": "laboratorio.mp4", "de": 0.0, "a": 1.5, "encuadre": {"x": 0.3, "zoom": [1.0, 1.12], "movimiento": "empuje"}, "audio": false,
     "piezas": [{"tipo": "titular", "texto": "SEÑAL\n*DETECTADA*", "en": 0, "entrada": "glitch", "pos": 420}]},
    {"escena": {"tipo": "terminal", "titulo": "escucha.sh", "lineas": ["$ escucha --canal 7", "3 fuentes encontradas", {"t": "1 no debería existir", "en": 1.0}]}, "dura": 1.9, "entra": "normal"},
    {"clip": "laboratorio.mp4", "de": 2.1, "a": 3.1, "encuadre": {"x": 0.42, "zoom": [1.0, 1.15], "movimiento": "golpe"}, "audio": false},
    {"clip": "laboratorio.mp4", "de": 4.0, "a": 5.7, "entra": "fuerte", "encuadre": {"x": 0.72, "zoom": [1.0, 1.08]}, "audio": false,
     "piezas": [{"tipo": "marca", "forma": "esquinas", "sigue": "cara", "en": 0.15}, {"tipo": "rotulo", "texto": "OPERADOR 02", "en": 0.35, "sigue": "cara"}]},
    {"escena": {"tipo": "dato", "valor": 99.7, "dec": 1, "despues": "%", "texto": "de coincidencia", "barra": true}, "dura": 1.6},
    {"clip": "laboratorio.mp4", "de": 6.2, "a": 8.0, "entra": "normal", "encuadre": {"x": 0.1, "zoom": [1.0, 1.1]}, "audio": false,
     "piezas": [{"tipo": "titular", "texto": "NOS\n*ESCUCHA*", "en": 0.35, "entrada": "glitch", "pos": 1090}]}
  ],
  "musica": {"partes": [{"en": 0, "pasa": "media"}, {"plano": 3, "pasa": "fuerte"}, {"plano": 5, "pasa": "calla", "dura": 0.9}, {"plano": 6, "pasa": "fuerte"}]},
  "portada": {"en": 0.9}
}
```

## Haz
- **La pantalla cuenta la historia.** Una orden que se escribe, un registro que baja, un cuadro que sigue una cara.
- Datos exactos: 99,7 % suena a máquina; «casi todos» no.
- El fallo de imagen marca un giro. Uno al principio, uno en la revelación.
- Silencio un segundo antes de lo gordo.
- Enseña código o interfaces de verdad si las hay, aunque sea medio segundo: `captura` con zoom.

## No hagas
- Letras verdes cayendo, calaveras ni capuchas.
- Glitch en todos los cortes. Cansa y parece una plantilla.
- Párrafos en letra de máquina. Tres líneas como mucho.
- Datos inventados para que quede técnico.

## Sus trucos
`marca` con `esquinas` y `sigue: "cara"`: un marco que persigue a la persona · `codigo` con la línea culpable resaltada · `notificaciones` que se acumulan · `buscador` que escribe la pregunta del público · `look` neon en los planos oscuros.

Paletas: `ambar` es la suya; `cian` para ciencia y datos, `rojo` para alertas y fallos, `claro` para explicar producto.
