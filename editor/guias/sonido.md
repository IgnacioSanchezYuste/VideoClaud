# El sonido

Con el sonido se nota la diferencia entre algo hecho en el móvil y algo hecho por alguien que sabe. La voz manda; todo lo demás se aparta.

## Música
Se compone sola para cada vídeo, sin derechos de nadie, y encaja sus golpes con tus cortes. `vc generos` los enseña. El estilo ya trae uno; cámbialo solo si la historia pide otra cosa: lo que se cuenta puede ir en contra de lo que suena, y a veces es lo mejor.

La forma la decides tú con `partes`. Cada una cuelga de un segundo, de un plano o de una palabra:

```json montaje
{"estilo": "expediente", "planos": [{"clip": "yo.mp4", "de": 0, "a": 9}],
 "musica": {"genero": "suspense", "vol": -12, "partes": [
   {"en": 0, "pasa": "suave"},
   {"en": 3, "pasa": "sube"},
   {"al_decir": "ahora", "pasa": "fuerte"},
   {"en": 7, "pasa": "calla", "dura": 0.8}]}}
```
- `suave media fuerte`: cuánta música hay. `sube`: crece hasta la siguiente parte. `calla`: silencio de `dura` segundos. `fin`: acorde final.
- `vol`: respecto a la voz, en dB. Con voz encima, de −16 a −11; sin voz, de −6 a −3. `agacha`: cuánto baja cuando alguien habla.
- ¿No te convence la melodía? Otra `semilla` (1, 2, 3…) da otra canción del mismo género.
- Si la persona tiene música suya, `{"archivo": "tema.mp3", "de": 34}` empieza por el trozo bueno. No bajes música de otros.

Regla de oro: **la música cambia cuando cambia la historia**. Una canción igual de principio a fin aplana cualquier vídeo.

## Silencio
Es el efecto más fuerte que tienes. Medio segundo sin nada antes de lo importante vale más que cualquier golpe. Uno por vídeo.

## Efectos
El estilo pone los de las transiciones y las piezas, a su volumen. Tú añades los que **significan** algo:
- Lo que se ve: la puerta que se cierra, las teclas, la caja registradora. `vc sonidos puerta papel golpe` busca varios de una vez.
- Un golpe grave en la palabra clave: `{"sonido": "boom-hit-soft", "al_decir": "nunca", "vol": -6}`.
- Una subida que acaba justo en el corte: `vc sonidos riser`.

Nunca más de uno a la vez. Si quitas un efecto y no lo echas de menos, estaba de más.

## La voz
- La voz grabada se limpia y se iguala sola. Si hay mucho ruido, `"limpiar": true` en ese plano; si suena a lata, `false`.
- **Que el sonido se adelante**: `"antes": 0.25` en un plano hace que se oiga antes de verse. Une dos escenas sin transición.
- El ambiente (calle, cocina, mar) se deja muy bajo en los planos sin voz: da verdad. Sube con `"audio": -10`.
- Voz de IA: `vc voces`. Las frases cortas y con puntos suenan mejor. Los números, en letras («mil quinientos diecinueve»), y los nombres raros, con `pronuncia` (`vc guia montaje`). Un punto da más pausa que una coma; `respira` da la que quieras.

## Antes de entregar
Pasa `vc revisar V001`: vuelve a escuchar el vídeo ya mezclado y dice cuánto se entiende y qué palabras no. Si son sueltas, algo les cae encima (un efecto, un golpe de la música) o la voz las dice mal. Si baja del 90 %, baja la música entera.
