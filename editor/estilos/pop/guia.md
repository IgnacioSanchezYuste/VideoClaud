# Pop

Azúcar. Colores planos, pegatinas que rebotan y un producto que parece estar de fiesta. Para comida, cosmética, juguetes, apps divertidas y todo lo que se compra con una sonrisa.

```json montaje
{
  "estilo": {"id": "pop", "paleta": "menta"},
  "planos": [
    {"escena": {"tipo": "producto3d", "modelo": "aguacate.glb", "gira": -35, "sube": 8, "vel": 38, "flota": true, "alto": -0.15, "tono": "acento", "fondo": "rayos"}, "dura": 1.8,
     "piezas": [{"tipo": "titular", "texto": "¡HOLA,\n*GUAPO!*", "en": 0, "pos": 225}]},
    {"escena": {"tipo": "bento", "celdas": [{"icono": "leaf", "t": "Del árbol a tu casa", "w": 2, "tono": "acento2"}, {"dato": "48 h", "t": "y a comer"}, {"dato": "0 €", "t": "de envío", "tono": "acento"}]}, "dura": 1.9, "entra": "normal"},
    {"escena": {"tipo": "encuesta", "pregunta": "¿Con qué va mejor?", "opciones": [{"t": "Tostada", "v": 71}, {"t": "Ensalada", "v": 29}], "revela": 0.8}, "dura": 2.0, "entra": "fuerte"},
    {"escena": {"tipo": "producto3d", "modelo": "aguacate.glb", "gira": 30, "sube": 10, "zoom": 0.98, "vel": -30, "flota": true, "alto": 0.13, "tono": "acento2"}, "dura": 2.1, "entra": "suave",
     "piezas": [{"tipo": "confeti", "en": 0.3}, {"tipo": "precio", "ahora": 12, "moneda": "€", "nota": "la caja de 3 kilos", "en": 0.25, "pos": "abajo"}]}
  ],
  "musica": {"partes": [{"en": 0, "pasa": "media"}, {"plano": 2, "pasa": "fuerte"}]},
  "portada": {"en": 0.9}
}
```

## Haz
- **Cada pantalla, un color.** Que se distinga del vídeo anterior sin leer nada.
- Que las cosas reboten al llegar. Si algo entra sin gracia, sobra.
- Habla como una amiga: «¡hola, guapo!», «pruébalo y me cuentas».
- Pegatinas y emojis, dos por plano, tapando esquinas y no el producto.
- Pregunta algo y enseña la respuesta: la gente se queda a ver si acierta.

## No hagas
- Texto pequeño ni explicaciones.
- Fotos oscuras. Si la toma es apagada, recórtala y ponla sobre color.
- Reseñas o votos inventados. Si es un ejemplo, dilo.
- Confeti más de una vez.

## Sus trucos
`pegatina` con el producto recortado · `variantes` para los sabores · `resena` de verdad · `cuenta_atras` para una promo · `recorte` de la persona con borde blanco.

Paletas: `chicle` y `sol` para lo dulce, `menta` para lo fresco, `uva` para la noche y los juegos.
