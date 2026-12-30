# Señal

Alguien ha entrado en el sistema. Letra de terminal, marcos de seguimiento y fallos de imagen contados con los dedos. Para tecnología, IA, ciberseguridad, videojuegos y cualquier historia que pase en una pantalla.

```json montaje
{
  "estilo": {"id": "senal", "paleta": "ambar"},
  "planos": [
    {"escena": {"tipo": "terminal", "titulo": "tu cuenta", "lineas": ["$ contraseña: 123456", {"t": "abierta en menos de 1 segundo", "en": 1.3}]}, "dura": 2.8,
     "piezas": [{"tipo": "titular", "texto": "TU CONTRASEÑA\n*NO SIRVE*", "en": 0}]},
    {"clip": "laboratorio.mp4", "de": 3.4, "a": 5.3, "entra": "fuerte", "encuadre": {"x": 0.66}, "audio": false, "motivo": "quién está al otro lado",
     "piezas": [{"tipo": "marca", "forma": "esquinas", "sigue": "cara", "en": 0.15}, {"tipo": "titular", "texto": "YA ESTÁ\n*DENTRO*", "en": 0.3, "pos": "abajo"}]},
    {"escena": {"tipo": "terminal", "titulo": "mejor así", "lineas": ["$ contraseña: tren-queso-lluvia-gato", {"t": "sigue cerrada", "en": 1.5}]}, "dura": 3.4, "entra": "normal",
     "piezas": [{"tipo": "titular", "texto": "CUATRO PALABRAS\n*AL AZAR*", "en": 0.1}]}
  ],
  "musica": {"partes": [{"en": 0, "pasa": "media"}, {"plano": 2, "pasa": "fuerte"}, {"plano": 3, "pasa": "media"}]},
  "portada": {"en": 3.8}
}
```

## Haz
- **La pantalla cuenta la historia, y al lado se dice qué significa.** Una orden que se escribe, un aviso que salta; y en grande, con palabras de la calle, qué está pasando. Quien no sabe de esto también tiene que entenderlo.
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
