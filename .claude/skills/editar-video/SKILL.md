---
name: editar-video
description: Editar un vídeo con VideoClaud de principio a fin, con uno de sus 12 estilos o con uno propio. Úsala cuando pidan montar, editar, recortar, subtitular o mejorar un vídeo, sacar cortos de uno largo, hacer un vídeo sin grabar nada o cambiar algo de uno ya montado. Also for requests in English to edit, cut, caption or improve a video, make shorts, or create a video without footage.
---
# Editar un vídeo

La orden es `./vc` desde la raíz del programa (`vc.cmd` en Windows). Abajo, `vc`.

1. **Lee cómo se trabaja**: `editor/estudio/encargo.md`. Vale igual fuera de la app.
2. **Mira dónde estás**: `vc contexto V001` (el canal, sus gustos y el encargo). Si no hay canal o vídeo, `vc nuevo "título" --tipo clips` y copia los clips a la carpeta que te diga.
3. **Pregunta antes de editar**, si no está claro: para qué es, para quién, cuánto dura, con qué estilo (`vc estilos`). Tres preguntas como mucho, con opciones. Si no sabe, propón tú: `vc guia direcciones`.
4. **Lee la guía** del trabajo y la del estilo, y sigue sus pasos:

| Piden | Lee |
|---|---|
| Montar unos clips | `vc guia editar`, y `vc estilos <estilo>` |
| Cortos de un vídeo largo | `vc guia cortos` |
| Un vídeo sin grabar nada | `vc guia sin-grabar` |
| Copiar el aire de otro vídeo | `vc guia referencia` |
| Otros principios para probar | `vc guia ganchos` |
| Otro idioma | `vc guia traducir` |
| Textos para publicar | `vc guia textos` |

5. **Mira lo que haces**: `vc foto V001 0.5 3 7` enseña esos segundos ya montados. Abre las imágenes. Si no lo has mirado, no está hecho.
6. **Que lo vea alguien de fuera**: `vc revisar V001` mide el vídeo y se lo enseña a alguien que no sabe nada de él. Si no ha entendido lo que querías contar, cambia el vídeo.
7. **Entrega**: `vc comprobar V001`, `vc entregar V001`. Queda todo en `publicar/`. No lo publiques tú.
