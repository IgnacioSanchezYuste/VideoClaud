# VideoClaud, para agentes

Dos trabajos distintos pasan por aquí. Mira cuál te han pedido.

## 1. Editar, escribir o planear vídeos
Usa las habilidades de `.claude/skills/`: [editar-video](.claude/skills/editar-video/SKILL.md), [escribir-guion](.claude/skills/escribir-guion/SKILL.md), [crear-estilo](.claude/skills/crear-estilo/SKILL.md). Son archivos de texto: valen con cualquier agente.

Todo se hace con `./vc` (en Windows, `vc.cmd`). Lee [editor/estudio/encargo.md](editor/estudio/encargo.md): dice cómo se trabaja y qué no se hace nunca. Los vídeos no viven en este repositorio, sino en `~/VideoClaud/canales/<canal>/`. **No toques `editor/` para hacer un vídeo**: lo que haga falta a medida va en la carpeta del vídeo (`vc guia propia`).

## 2. Cambiar el programa
[docs/ARQUITECTURA.md](docs/ARQUITECTURA.md) explica las piezas y por qué son así. Reglas:
- Todo en español, en llano; lo que ve la persona, en español e inglés (`dos("…", "…")` en Python, `T('…', '…')` en la app).
- Python 3.10, solo con lo de `editor/requisitos.txt`. JavaScript sin compilar ni empaquetar.
- Nada con licencia GPL, AGPL ni «no comercial» dentro del repositorio. Lo nuevo de otros se apunta en `AVISOS.md`.
- Un campo nuevo de una pieza se escribe en `editor/capa/piezas/catalogo.json`; una función nueva, en la guía que le toque. Si no está escrita, la IA no sabe que existe.
- Se comprueba mirando: `python editor/pruebas/guias.py montaje jugadas` monta cada ejemplo de las guías y deja hojas de fotos en `editor/pruebas/salida/`. `python editor/pruebas/valida.py` mira que todo lo que nombran los estilos exista (sin salida, todo bien) y `node editor/pruebas/app.mjs fotos` usa la app entera como una persona, en un canal aparte. `moviles.py` monta clips temblorosos y con los fotogramas a destiempo, `fotos.py` abre las de cualquier cámara, `archivo.py` prueba la búsqueda de fotos libres cuando la web contesta y cuando no, y `actualiza.py` pulsa el botón de actualizar en una copia del programa.
