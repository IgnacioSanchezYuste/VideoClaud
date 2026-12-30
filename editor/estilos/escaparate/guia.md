# Escaparate

Una presentación mundial de tu producto: luz de estudio, tres dimensiones y mucho silencio alrededor. Lo caro es el vacío. Cada segundo se mira una sola cosa.

```json montaje
{
  "estilo": {"id": "escaparate", "paleta": "grafito"},
  "planos": [
    {"escena": {"tipo": "titular", "texto": "Agua.\n*Y ya está.*"}, "dura": 1.5},
    {"escena": {"tipo": "producto3d", "modelo": "botella.glb", "gira": -50, "sube": 6, "zoom": 1.25, "pasos": [{"en": 0.1, "gira": -10, "sube": 8, "zoom": 0.95, "mueve": 1.9}]}, "dura": 2.4, "entra": "fuerte"},
    {"escena": {"tipo": "producto3d", "modelo": "botella.glb", "gira": 20, "sube": 14, "zoom": 1.45, "mira3d": [0, 0.35, 0], "vel": 5, "puntos": [{"t": "Un solo giro", "sub": "y no gotea", "donde": [0, 0.8, 0], "en": 0.3}]}, "dura": 2},
    {"escena": {"tipo": "bento", "celdas": [{"dato": "24 h", "t": "fría", "icono": "snowflake"}, {"dato": "12 h", "t": "caliente", "icono": "flame"}, {"dato": "0", "t": "plástico", "icono": "leaf", "w": 2}]}, "dura": 2, "entra": "normal"},
    {"escena": {"tipo": "producto3d", "modelo": "botella.glb", "gira": 10, "sube": 6, "vel": 10, "deja": "abajo"}, "dura": 2, "entra": "suave",
     "piezas": [{"tipo": "precio", "ahora": 29, "moneda": "€", "en": 0.35, "pos": "abajo"}]}
  ],
  "musica": {"partes": [{"en": 0, "pasa": "suave"}, {"plano": 2, "pasa": "fuerte"}, {"plano": 5, "pasa": "media"}]},
  "portada": {"en": 3.4}
}
```

## Haz
- **Primero la frase, después el objeto.** Fondo liso, seis palabras, un segundo y medio. Luego aparece.
- **Que se reconozca al primer vistazo**: el producto entero, bien iluminado. Los detalles, después y de uno en uno.
- La cámara se mueve despacio y se para. Cuando se para, sale el dato. Nunca las dos cosas a la vez.
- Si no hay modelo 3D, una foto limpia con `recorta` en `vitrina` y sombra debajo; o un clip de cerca, con una sola luz.
- Tres razones. Si hay siete, `bento` y dos segundos.
- Termina quieto: nombre, precio, dónde. Dos segundos, para que dé tiempo a hacer una captura.

## No hagas
- Adjetivos. «Aguanta 24 horas fría» vende; «increíble» no.
- Logos girando, destellos o estrellas.
- Datos que la marca no te haya dado. Si falta uno, pregúntalo.
- Subtítulos encima del producto: aquí la voz cuenta poco y los textos ya están puestos.

## Sus trucos
`producto3d` con `pasos` y `puntos` sincronizados con la voz, `variante` para que cambie de color mientras gira y `deja` para que se aparte si hay un título (`arriba`, `abajo`, `izquierda` o `derecha`) · `variantes` para los colores si solo hay fotos · `especificaciones` para el final · `detalle` sobre una foto grande · `antes_despues` si lo que vende es el cambio.

Paletas: `claro` para casi todo; `grafito` para tecnología y noche; `arena` para cosmética y casa; `titanio` para lo industrial.
