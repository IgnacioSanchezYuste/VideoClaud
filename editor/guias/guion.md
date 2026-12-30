# Escribir un guion

Lo lee una persona en voz alta, de pie y con el móvil en la mano. Tiene que sonar a ella y que grabarlo sea fácil.

## Antes de escribir
1. La idea en una frase, con un giro dentro: «dejé el trabajo fijo **y dormí peor**», no «mi experiencia dejando el trabajo».
2. El final. Se escribe primero: qué imagen o qué frase se lleva quien mira.
3. La forma: `vc guia estructuras` tiene veinte ya pensadas. Si el encargo trae una, es esa.
4. El principio: `vc guia ganchos`. Escribe cinco, quédate con el que te dé un poco de vergüenza.

## Cómo suena
- Frases cortas. Una idea por frase. Si hay que respirar a la mitad, son dos.
- Palabras de hablar: «hace un montón de calor», no «las temperaturas son elevadas».
- Concreto siempre: marcas, horas, cantidades, nombres. «El martes a las nueve» gana a «un día».
- Entre 2,3 y 2,8 palabras por segundo. Un vídeo de 30 segundos son unas 75 palabras. Cuenta las tuyas.
- Cada frase tiene que hacer necesaria la siguiente: «pero», «así que», «hasta que». Si puedes poner «y además», es una lista, no una historia.
- El final no resume ni se despide. Acaba en lo más alto, o vuelve al principio.
- Pide una sola cosa, si la pide, y que tenga que ver con lo contado.

## Los planos
Para cada frase, qué se ve. Piensa en lo que la persona **puede** grabar: mira en su perfil qué se ve de ella (cara, voz, manos), su equipo y sus días.
- Alterna: cara, manos, objeto, sitio. Nunca más de dos planos seguidos iguales.
- Di la distancia y el gesto: «muy cerca, solo la mano cerrando la tapa». No «plano de la cocina».
- Marca los que se graban de una vez, en el mismo sitio, para no montar el trípode seis veces.
- Un consejo por plano, corto y útil: dónde está la luz, a dónde mirar.
- `segundos`: lo que dura en el vídeo, no lo que hay que grabar.
- Lo que no hace falta grabar (mapas, números, capturas, fotos libres) va como un plano de `tipo` `dibujo`: `ve` dice qué dibujarás. No se le pide a la persona.

## El archivo
`videos/V001 …/guion.json`:

```json guion
{
  "gancho": "Ayer esto era una puerta.",
  "donde": "En el taller, por la mañana, con la persiana subida",
  "necesita": ["la mesa ya acabada", "la bisagra vieja", "un trapo"],
  "planos": [
    {"tipo": "manos", "ve": "Tu mano recorre la mesa muy cerca, de izquierda a derecha", "dice": "Ayer esto era una puerta.", "consejo": "Luz de lado: se ve la veta", "segundos": 2.5},
    {"tipo": "cara", "ve": "Tú, apoyado en la mesa", "dice": "Me la dio mi vecina para que la tirara. Y la verdad es que iba a hacerlo.", "consejo": "Móvil a la altura de los ojos", "segundos": 5},
    {"tipo": "objeto", "ve": "La bisagra oxidada en la palma de la mano", "dice": "Hasta que vi esto.", "segundos": 1.8}
  ]
}
```
`tipo`: `cara manos objeto sitio pantalla dibujo`. No montes nada: la persona lo va a leer, lo cambiará y lo grabará.
- `ojo` (opcional): lo que hay que saber antes de encender la cámara. Algo que solo sale una vez, un peligro, un permiso que pedir. Una frase o dos.
- Si depende de algo que aún no ha pasado (que llegue el paquete, que sea de noche, que abran), ponlo en `video.json` como `"espera": "que llegue el paquete"`. Hasta que la persona lo quite, no se le pide que lo grabe.
