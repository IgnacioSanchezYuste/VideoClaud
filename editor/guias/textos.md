# Los textos para publicar

Van en `videos/V001 …/publicacion.json`. Lee antes `vc frases V001`: el texto sale de lo que de verdad dice el vídeo.

```json publicacion
{
  "titulo": "Esta mesa iba a la basura",
  "texto": "Mi vecina me pidió que tirara una puerta. Tardé tres días en no hacerlo.\n\n¿Qué has salvado tú de un contenedor?",
  "redes": {
    "tiktok": "La puerta iba a la basura. Tres días después cenamos en ella.",
    "instagram": "Mi vecina me pidió que tirara una puerta.\n\nTardé tres días en no hacerlo. La bisagra es la original: por eso cojea un poco, y por eso no la cambio.\n\n¿Qué has salvado tú de un contenedor?",
    "youtube": "De puerta vieja a mesa en 3 días (con las bisagras originales)"
  },
  "descripcion": "Una puerta de los años 60, tres días y las bisagras de siempre. Medidas y materiales, en el primer comentario.",
  "etiquetas": ["restauracion", "carpinteria", "hechoamano", "muebles"],
  "comentario": "La madera es pino de los 60. Si quieres las medidas, te las dejo por aquí.",
  "al_publicar": ["Etiqueta a la vecina, que ha dicho que sí."],
  "categoria": "howto"
}
```

## Reglas
- **La primera línea es otro gancho**, no un resumen. En el móvil se ven unas ocho palabras antes del «más».
- El texto añade algo que el vídeo no dice: un detalle, un motivo, un dato. Si repite, sobra.
- Una pregunta que se pueda contestar con una historia. No «¿qué opinas?».
- Suena como el canal habla. Mira en el contexto su tono y sus gustos.
- Las palabras con las que alguien buscaría esto, dentro de las frases, con naturalidad. Pesan más que las etiquetas.
- De tres a cinco etiquetas concretas. Fuera las gigantes (`viral`, `fyp`, `parati`).
- Emojis, solo si el canal ya los usa. Ninguno por frase.
- Nada de «link en la bio» si no hay nada que enlazar, ni promesas que el vídeo no cumple.

## Cada red
- **TikTok**: una o dos frases. Directo.
- **Instagram**: puede contar un poco más, con aire entre líneas.
- **YouTube**: lo que pones en `redes` es el título: hasta 100 letras, que diga qué es y por qué verlo, con la palabra que se busca. Lo de debajo va en `descripcion`; en un vídeo largo, con los momentos («0:00 …»).
- **LinkedIn**: una idea, contada en primera persona y sin tono de vendedor. Sin etiquetas en medio.
- **X, Threads, Bluesky**: una frase que se sostenga sin el vídeo.
- **Facebook**: como Instagram, más cercano.

Escribe solo las redes que tiene el canal. `comentario` es el primer comentario, para fijarlo: contesta a lo que van a preguntar. `al_publicar`, solo si hay algo que marcar o hacer al subirlo.

Si en el vídeo hay fotos o música que piden crédito, `publicar/…/creditos.txt` trae la frase exacta: añádela al final del texto.
Si es una colaboración pagada o lleva voz o imágenes hechas con IA que parezcan de verdad, dilo: las redes lo exigen y la gente lo agradece.
