---
name: crear-estilo
description: Crear un estilo de edición nuevo para VideoClaud, o adaptar uno a una marca. Úsala cuando pidan un estilo propio, que los vídeos vayan con los colores y la letra de su marca, o copiar el aire de un canal que les gusta. Also for requests in English for a custom or on-brand editing style.
---
# Un estilo propio

Un estilo es una carpeta con `estilo.json` (letra, colores, movimiento, música, sonidos, ritmo), `estilo.css` (cómo se ven las piezas) y `guia.md` (cómo se edita con él). Si va a ser de un canal, vive en `~/VideoClaud/canales/<canal>/estilos/<id>/` y solo lleva lo que cambia; el resto lo hereda con `"parte_de": "impacto"`.

1. **Pregunta** por su marca o por un vídeo que le guste. Con su web, `vc contexto` ya trae sus colores y su logo. Con un vídeo: `vc referencia <enlace o archivo>` mide su ritmo, sus cortes y sus colores.
2. **Elige la base** que más se parezca: `vc estilos`. Lee su guía y su `estilo.json` en `editor/estilos/<id>/`.
3. **Cambia poco y bien**: la letra del titular, los colores (con contraste: el texto se lee sobre su fondo) y una cosa propia que se reconozca sin ver el logo.
4. **Escribe su `guia.md`** con la misma forma que las demás: qué es, un montaje de ejemplo, haz, no hagas, trucos.
5. **Míralo** en un vídeo de verdad: `vc foto V001 0.5 3 7`, y enséñaselo a la persona antes de darlo por bueno.
