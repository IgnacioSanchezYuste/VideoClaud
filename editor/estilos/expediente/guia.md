# Expediente

Una carpeta que alguien no quería que abrieras. Papel viejo, máquina de escribir, hilo rojo y una lámpara que parpadea. Para casos sin resolver, misterios, historias reales y también para contar cómo cayó una empresa.

```json montaje
{
  "estilo": {"id": "expediente", "paleta": "caso"},
  "planos": [
    {"escena": {"tipo": "expediente", "titulo": "Amelia Earhart", "etiqueta": "CASO 1937", "cabecera": "Desaparecida en vuelo", "campos": [["Fecha", "2 de julio de 1937"], ["Avión", "Lockheed Electra 10E"], ["A bordo", "Earhart y Fred Noonan"]], "sello": "SIN RESOLVER"}, "dura": 2.6},
    {"escena": {"tipo": "mapa", "vista": [160, -3, 34], "puntos": [{"lugar": [147, -6.73], "t": "Lae", "en": 0.1}, {"lugar": [-176.62, 0.81], "t": "Isla Howland", "en": 1.0}], "rutas": [{"de": [147, -6.73], "a": [-176.62, 0.81], "medio": "avion", "discontinua": true, "en": 0.25, "dura": 1.5}]}, "dura": 2.5, "entra": "fuerte",
     "piezas": [{"tipo": "rotulo", "texto": "4.113 km sin ver tierra", "en": 0.6, "pos": "abajo"}]},
    {"escena": {"tipo": "documento", "papel": "maquina", "cabecera": "ITASCA · REGISTRO DE RADIO", "titulo": "07:42", "texto": "Debemos de estar encima de vosotros, pero no os vemos. *Queda poco combustible.*"}, "dura": 2.4, "entra": "normal"},
    {"escena": {"tipo": "palabra", "texto": "*Silencio*", "tono": "oscuro"}, "dura": 1.1, "entra": "suave"}
  ],
  "musica": {"partes": [{"en": 0, "pasa": "suave"}, {"plano": 2, "pasa": "media"}, {"plano": 4, "pasa": "calla", "dura": 1.1}]},
  "portada": {"en": 1.8}
}
```

## Haz
- **Cada pista es un objeto.** Un papel, una foto, una hora, un mapa. Ponla sobre la mesa y deja que se mire.
- Da la información en orden de investigación: qué se sabía, qué no cuadraba, qué se encontró.
- Las citas, literales y con su fuente. Si se traduce, se traduce lo que decía.
- El hilo rojo une dos cosas cuando la voz las une.
- Acaba en la pregunta, no en tu teoría.

## No hagas
- Dar por culpable a nadie que no lo sea por sentencia. «Según…» y la fuente.
- Usar fotos de víctimas para asustar.
- Sustos de sonido. La tensión sale del silencio.
- Más de un sello por vídeo.

## Sus trucos
`tablon` que se abre al final y lo enseña todo · `periodico` de la época · `fecha` y `lugar` tecleándose · `foco` sobre un detalle de la foto · `look` archivo en las imágenes de recurso.

Paletas: `caso` es la suya; `archivo` para historia y guerras, `nieve` para crímenes fríos y casos del norte.
