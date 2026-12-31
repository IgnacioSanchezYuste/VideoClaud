# Un vídeo entero sin grabar nada

Voz de IA, escenas dibujadas, mapas, documentos, fotos libres y música compuesta. Hecho con ganas gana a mucho vídeo grabado; hecho con prisa es relleno. La diferencia está en tener **algo concreto que enseñar en cada frase**.

## 1. Saber de qué se habla
- Si hay internet, busca. Dos fuentes que no se copien entre sí para cada dato. Apunta de dónde sale cada uno: irá en pantalla.
- Quédate con lo concreto y raro: un nombre, una hora, un precio, un objeto. Con diez datos corrientes no hay vídeo; con tres raros, sí.
- Si la persona te ha pasado un texto o un enlace, esa es la historia. No la cambies por otra.
- Lo que no puedas confirmar no se dice, o se dice que no se sabe.

- Si ha dejado material suyo (`vc material`), es el protagonista: su producto, su foto, su modelo en 3D. Lo dibujado lo acompaña.

## 2. El texto
Sigue `vc guia guion` y la forma que toque (`vc guia estructuras`). Para que una voz de IA suene bien:
- Una idea por frase, y frases de 5 a 14 palabras. Alterna largas y muy cortas.
- Los números, en letras: «mil quinientos diecinueve». Los nombres y siglas que la voz pueda decir mal se escriben bien en el guion y se explica cómo suenan: `"narracion": {"pronuncia": {"Microsoft": "maicrosoft", "CO2": "ce o dos"}}`. Los que vayan a salir siempre (la marca, el producto), en `pronuncia.json`, en la carpeta del canal.
- Nada de paréntesis ni de guiones. Los puntos son las pausas; `respira` añade medio segundo donde haga falta.
- Léelo en voz alta. Si suena a enciclopedia o a anuncio, otra vez.

## 3. Una imagen para cada frase
Reparte el texto: un plano por frase, con `narra`. La duración sale sola. Para cada uno decide **qué se ve que no se pueda oír**:

| lo que se dice | lo que se ve |
|---|---|
| un sitio, un viaje | `mapa` que vuela hasta allí, con su ruta |
| una cifra | `dato` enorme; si se compara, `barras` o `linea`; si son personas, `proporcion` |
| un papel, una ley, una carta | `documento` con la frase subrayada, y la fuente |
| una persona | su retrato recortado (`recorte` quita el fondo solo), con quién es y su nombre |
| una época | foto de archivo tratada, `fecha`, una portada (`periodico`) |
| cómo funciona algo | un dibujo hecho para eso: `vc guia propia` |
| una idea sin imagen | una frase sola en pantalla, muy grande. Una vez, no tres |
| una conversación | `chat` o `correo`, con «Recreación» |

Así queda el principio de uno:

```json montaje
{
  "estilo": "atlas",
  "narracion": {"voz": "bruno", "velocidad": 1.02},
  "musica": {"partes": [{"en": 0, "pasa": "suave"}, {"plano": 3, "pasa": "fuerte"}]},
  "planos": [
    {"escena": {"tipo": "dato", "hasta": 239, "texto": "salieron", "fuente": "Archivo General de Indias"}, "narra": "Salieron doscientos treinta y nueve.", "respira": 0.3},
    {"escena": {"tipo": "mapa", "vista": "ES", "puntos": [{"lugar": [-6.35, 36.78], "t": "Sanlúcar"}]}, "narra": "De un pueblo de Cádiz, en cinco barcos.", "entra": "normal", "piezas": [{"tipo": "fecha", "texto": "1519", "en": 0.4}]},
    {"escena": {"tipo": "titular", "texto": "Volvieron *18*"}, "narra": "Volvieron dieciocho.", "entra": "fuerte", "respira": 0.6}
  ]
}
```

## 4. Que no parezca un pase de diapositivas
- Ninguna escena igual a la anterior: cambia el tamaño, el fondo y de dónde entra. Mapa, papel, número, foto, dibujo: alterna.
- Algo se mueve siempre, aunque sea despacio. En los estilos de historia las fotos ya avanzan solas un pelo; a la más importante, `"encuadre": {"relieve": true}` le separa la figura del fondo. Nada de acercamientos grandes: la foto tiene que verse entera antes de irse.
- Presenta a cada persona, sitio y fecha la primera vez que salen: quien mira no ha leído tu guion.
- Encadena: que lo último de una escena sea lo primero de la siguiente (el punto del mapa se vuelve el punto de la gráfica).
- Las transiciones, en los cambios de capítulo. Entre frases, corte.
- Efectos de sonido de lo que se ve: el papel, el sello, el viento, el mar.
- Los subtítulos sobran en las escenas que ya llevan escrito lo que se dice.

## 5. Imágenes de verdad
`vc archivo "tema en inglés"` busca fotos y vídeos libres; mira la hoja antes de elegir y baja con `vc bajar`. Nada de gente sonriendo a cámara: busca el objeto, el sitio, el archivo histórico. Los que piden crédito salen solos en el texto para publicar.
En temas de historia, busca los retratos y los mapas de entonces: tres o cuatro imágenes de verdad valen más que un vídeo entero de dibujos. A quien presentes, así:

```json montaje
{
  "estilo": "atlas",
  "planos": [
    {"escena": {"tipo": "recorte", "imagen": "antigua.jpg", "lado": "centro", "alto": 1150}, "narra": "Al mando, Fernando de Magallanes.", "respira": 0.25, "subtitulos": false,
     "piezas": [{"tipo": "rotulo", "texto": "Al mando", "en": 0.15, "pos": 225}, {"tipo": "titular", "texto": "Fernando de\n*Magallanes*", "en": 0.35, "pos": 330, "tam": 104}]},
    {"imagen": "antigua.jpg", "encuadre": {"x": 0.6, "y": 0.7, "zoom": [1.4, 1.5]}, "narra": "Solo queda la Victoria.", "piezas": [{"tipo": "rotulo", "texto": "La Victoria, en un mapa de 1589", "en": 0.25, "pos": 300}]}
  ]
}
```

En un mapa o un cuadro grande, encuadra lo que se nombra (`x` e `y`, de 0 a 1) y di de cuándo es.
Si no aparece nada bueno, dibújalo. Una foto floja es peor que un dibujo bien hecho.

## 6. Mirarlo y entregarlo
Igual que cualquier otro: pasos 6 y 7 de `vc guia editar`. `vc revisar` vuelve a escuchar el vídeo y dice qué palabras no se entienden y en qué segundo: suelen ser los nombres propios. Arréglalos con `pronuncia`.
