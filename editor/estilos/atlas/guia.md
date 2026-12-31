# Atlas

Explica el mundo con papel, mapas y rotulador. Parece hecho a mano por alguien que ha pasado una semana en un archivo. Va a doce imágenes por segundo a propósito: es recorte, no ordenador.

```json montaje
{
  "estilo": {"id": "atlas", "paleta": "papel"},
  "planos": [
    {"escena": {"tipo": "mapa", "vista": [-6.6, 36.4, 7], "puntos": [{"lugar": [-6.35, 36.78], "t": "Sanlúcar", "en": 0}], "vuela": 1.4, "mueve": 2.2, "hasta": [-38, -8, 104],
      "rutas": [{"de": [-6.35, 36.78], "por": [[-16.5, 28.3], [-24, 12], [-30, -6], [-43, -23], [-58, -36], [-66, -50]], "a": [-70, -53], "medio": "barco", "en": 0.5, "dura": 3, "sigue": true}]}, "dura": 4.5,
     "piezas": [{"tipo": "titular", "sobre": "La primera vuelta al mundo", "texto": "SALIERON\n*239 HOMBRES*", "en": 0, "dura": 2.2, "pos": 250}, {"tipo": "fecha", "texto": "20 septiembre 1519", "en": 0.25, "dura": 2, "pos": "abajo"}, {"tipo": "rotulo", "texto": "Nadie sabía si había paso", "en": 2.9, "pos": "abajo"}]},
    {"escena": {"tipo": "documento", "papel": "carta", "cabecera": "Sanlúcar, 6 de septiembre de 1522", "texto": "Partimos con cinco naves. *Volvemos con una sola*, y en ella muy pocos hombres.", "firma": "J. S. Elcano"}, "dura": 2, "entra": "fuerte",
     "piezas": [{"tipo": "rotulo", "texto": "Recreación", "en": 0.1, "pos": 1420}]},
    {"imagen": "nao.jpg", "encuadre": {"zoom": [1, 1.06]}, "dura": 2, "piezas": [{"tipo": "rotulo", "texto": "La Victoria, en un mapa de 1589", "en": 0.15, "pos": 250}]},
    {"escena": {"tipo": "proporcion", "a": 18, "de": 239, "columnas": 18, "antes": "Salieron *239*", "texto": "Volvieron *18*", "caen": 1.2}, "dura": 3.2, "entra": "normal"}
  ],
  "musica": {"partes": [{"en": 0, "pasa": "media"}, {"en": 1.5, "pasa": "fuerte"}, {"plano": 2, "pasa": "suave"}, {"plano": 4, "pasa": "fuerte"}]},
  "portada": {"en": 0.9}
}
```

## Haz
- **En la primera pantalla, de qué va**: quién, qué y cuándo. El mapa es bonito, pero si no se sabe quién va en el barco no le importa a nadie.
- **Cada escena, una prueba distinta**: mapa, papel, cifra, foto recortada, línea de tiempo. Nunca dos mapas seguidos.
- El mapa empieza donde está la gente de la historia y se abre cuando se entiende lo lejos que está. La ruta se dibuja mientras se cuenta, no antes.
- Los textos largos no se leen: se subrayan. La cámara va a la frase que importa.
- Pon la fuente siempre en pequeño, en la misma esquina. Da autoridad y da igual que casi nadie la lea.
- Las personas, recortadas sobre el papel, con su nombre a rotulador. En blanco y negro si la foto es antigua. Si la historia es de verdad, busca sus retratos y los mapas de la época (`vc archivo`).
- El amarillo del rotulador es para una cosa por pantalla.

## No hagas
- Letras flotando sobre un papel vacío. Si solo hay texto, que sea un recorte de periódico, una carta o una ficha.
- Transición de papel en todos los cortes. Entre frases de la misma idea, corte seco.
- Citas que nadie dijo. Si recreas una carta, escribe «Recreación».

## Sus trucos
`recorte` que entra desde abajo · `cronologia` con fotos · `periodico` que llega girando · `lupa` sobre un detalle del mapa · dibujo a medida (`vc guia propia`) para lo que no se puede fotografiar.

Paletas: `papel` para historia, `oceano` para viajes y ciencia, `arena` para guerras y desiertos, `noche` para el espacio y el misterio.
