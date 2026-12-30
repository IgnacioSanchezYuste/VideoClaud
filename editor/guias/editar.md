# Editar un vídeo de principio a fin

**Lo primero es que se entienda.** Lo va a ver una vez alguien que no sabe nada, en el móvil y a medias con otra cosa. Si no sabe quién sale, qué pasa y por qué le importa, lo demás da igual. Después, que se quede hasta el final. Y después, que se acuerde mañana. En ese orden.

Lo que lo pone a otro nivel no es la cantidad: es una idea clara, un mundo propio (la misma letra, el mismo color, el mismo tipo de imagen) y **un** momento que no se haya visto. Un vídeo lleno de zooms y efectos parece barato y marea.

## 1. Piensa antes de tocar
1. Completa esta frase: «Quien lo vea va a **[sentir, aprender o hacer]** esto, porque **[lo que se cuenta]**». Si no te sale, el vídeo no tiene idea todavía: búscala en lo que dice la persona, no en los efectos.
2. Apunta **lo que hay que saber para seguirlo**: quién habla, dónde está, qué quiere o qué le pasa. Eso va en los tres primeros segundos, dicho o en un rótulo corto.
3. Decide **el momento**: el segundo que la gente va a comentar o a mandar a un amigo. Uno solo; lo demás lo prepara. Mira `vc guia jugadas` y elige o inventa una jugada para él.
4. Elige el estilo, si no viene elegido: `vc estilos` y luego `vc estilos <id>`, que trae sus trucos y sus errores. No mezcles dos. Si es otro capítulo de una serie, el formato ya está decidido: tu encargo trae el vídeo del que sale, plano a plano.

## 2. Mira y escucha
- `vc material V001`, y lee entero lo que saca: cada frase con su segundo, silencios, tropiezos, caras, tamaño de plano.
- Mira la hoja de imágenes. Lo que dudes, de cerca: `vc ver yo.mp4 --de 12 --a 15`.
- Apunta tres cosas: la frase más fuerte (casi nunca es la primera), la mejor cara (un gesto vale más que un argumento) y lo que nadie más tendría en su vídeo.

## 3. Monta primero la voz
Antes de un solo gráfico, que se entienda con los ojos cerrados.
- Empieza por lo más fuerte que se entienda solo. «Hola, soy…» y «hoy os voy a hablar de…» no salen nunca.
- Respeta el orden de la historia. Si adelantas un trozo, que se note que vuelves atrás. En una conversación, cada respuesta va detrás de su pregunta.
- Deja solo lo que hace avanzar la idea. Si quitas una frase y se entiende igual, estaba de más. Si al quitarla ya no se sabe de quién se habla, vuelve a ponerla.
- De lo repetido, la última toma suele ser la buena; elige por energía, no por perfección.
- Corta pegado a la palabra: 2 o 3 fotogramas antes y 4 o 5 después. El sonido se ajusta solo al hueco entre palabras, así que ninguna se queda a medias. Las respiraciones se quitan, menos una: la de antes del momento.
- Cada 4 o 5 segundos tiene que abrirse una duda o cerrarse otra. Si hay un tramo en el que no pasa nada de eso, está muerto: acórtalo, no lo decores.

`vc borrador V001` ya te deja un primer corte limpio. Úsalo para ganar tiempo, no como resultado.

## 4. Ponle imagen
Por cada frase, pregúntate en este orden:
1. ¿Se puede **enseñar** de verdad? Un plano suyo, una captura, una foto, un mapa.
2. ¿Se puede **dibujar**? Un número, una comparación, una cronología.
3. ¿Es mejor la **cara**? En lo emocionante, lo gracioso y lo incómodo, siempre.

Y entonces:
- Cada imagen contesta a «¿por qué veo esto?» con lo que se está oyendo en ese segundo. Si no, fuera, por bonita que sea: nada despista más que un plano que no viene a cuento.
- Si se explica cómo se hace algo, un paso por imagen y, en cada una, un `rotulo` corto que siga la frase: «En la Tierra la cocinan…», «…y le quitan el agua», «Arriba se la vuelven a echar». Así se entiende hasta sin sonido.
- Lo que cuesta distinguir, se señala: una `flecha` a eso, una vez. Si hay que explicar qué es lo que se ve, sobra o necesita su cartel.
- Primero el conjunto, luego el detalle. Si hablan dos, que se los vea a los dos (o a cada uno, con su nombre) antes de acercarte a nada.
- Lo que se ve se adelanta un pelo a lo que se oye (`adelanta`): la imagen llega, la palabra la confirma.
- El corte seco es lo normal. Las transiciones son para cambiar de sitio, de tiempo o de parte. De una persona a otra, ninguna que haga trozos la imagen (brocha, tinta, persiana, bloques): salen caras partidas.

## 5. La cámara, quieta
Moverse es subrayar. Si subrayas todo, no has subrayado nada, y encima marea.
- Dos encuadres por persona: el normal (`1`) y uno un poco más cerca (`1.12`). Se pasa del uno al otro al cambiar de idea, no en cada corte. Con `"sigue": "cara"` en los dos, la cara se queda en su sitio y el corte no se nota.
- El acercamiento de verdad, una vez: en la frase que importa.
- Ampliar un clip lo emborrona. El programa no pasa de lo que aguanta y te lo dice. Si lo importante sale pequeño, enséñalo entero en una tarjeta o con `"modo": "encajar"`, o dibújalo.
- Una foto se mueve un pelo (`[1, 1.05]`). Un clip ya se mueve solo.

## 6. Los gráficos
- **Una idea, un gráfico, una cosa que leer.** Si en pantalla hay dos, no se lee ninguna.
- Que dé tiempo: lo que tardas en leerlo dos veces en voz alta.
- No repitas lo que ya dicen los subtítulos: un título resume, contradice o añade. «Me despidieron» no lleva un título «ME DESPIDIERON»; lleva «MARTES, 9:02».
- Clávalos a la voz con `al_decir`. Un gráfico que sale medio segundo tarde parece un error.
- Números: siempre con algo con que compararlos. «4.000 litros» no dice nada; «una ducha al día durante dos meses», sí.

## 7. El presupuesto
Para 30 segundos, como mucho:

| | |
|---|---|
| movimientos de cámara que se noten | 2 |
| transiciones que no sean corte | 2, y del mismo tipo |
| gráficos y títulos | 4 o 5 |
| jugada especial | 1 |
| textos a la vez, además de los subtítulos | 1 |

Para meter otra cosa, quita una. Los montajes al ritmo de la música, sin nadie hablando, admiten más cortes, pero no más efectos.

## 8. El sonido hace la mitad
Lee `vc guia sonido`. Lo mínimo: la música cambia cuando cambia la historia, se calla justo antes del momento, y los efectos son pocos y significan algo.

## 9. Míralo como si no fuera tuyo
1. `vc foto V001 0 1 2.5 …` en todos los segundos en que sale algo. Busca texto pisado, caras tapadas o cortadas, imágenes borrosas y huecos raros.
2. `vc montar V001 --rapido` y `vc revisar V001 --rapido`. Mide lo que marea y lo que no da tiempo a leer, y además lo ve alguien que no sabe nada y cuenta lo que ha entendido. **Hazle caso**: tú ya sabes la historia y no notas lo que falta. Lo que le confunde casi siempre se arregla quitándolo; lo que le falta, con una frase o un rótulo de tres palabras, nunca con otro efecto. Por debajo de un 8 no se entrega.
3. Abre la hoja de planos: el vídeo de un vistazo. Tapa cada cosa que has añadido: si se entiende igual sin ella, sobra.
4. Y pregúntate: ¿el primer fotograma, solo, haría parar a alguien? ¿En qué segundo me iría yo? ¿Hay algún momento que no haya visto en otro vídeo?
5. Una pasada más. La primera versión nunca es la buena.

## 10. Entrega
`vc portada V001`, los textos (`vc guia textos`) y `vc entregar V001`. Después, dos o tres frases a la persona: qué has decidido, y una cosa concreta que mirar.

## Lo que delata a un vídeo de plantilla
- Zooms por costumbre: uno lento en todos los planos o un golpe en cada frase.
- Imágenes que ilustran la palabra (dicen «dinero», salen billetes) en vez de la idea.
- Efectos, brillos, hologramas o partículas que nadie sabría explicar.
- Emojis y pegatinas que no añaden nada; flechas rojas a cosas que ya se ven.
- Todos los títulos en el mismo sitio, del mismo tamaño y entrando igual.
- «¿Sabías que…?», «el secreto que nadie te cuenta», «quédate hasta el final».
- Una barra de progreso de serie, un «dale like» al final sin motivo.
- La música a tope de principio a fin.
