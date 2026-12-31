# VideoClaud

**Tú grabas. Él pregunta, edita y te lo enseña mientras lo hace. Tú apruebas.**
[English below](#english)

![Los 12 estilos](docs/estilos.jpg)

VideoClaud es una app para tu ordenador que edita vídeos con IA. No pone la plantilla de siempre: te hace unas preguntas, te propone varias direcciones, monta el vídeo delante de ti y te deja cambiar lo que quieras.

## Empezar
1. Descarga el proyecto (botón verde **Code → Download ZIP**) y descomprímelo donde se vaya a quedar.
2. Haz doble clic:
   - **Windows:** `VideoClaud.cmd`. Si sale un aviso azul: *Más información → Ejecutar de todas formas*.
   - **Mac:** `VideoClaud.command`. La primera vez no te deja: ve a *Ajustes del Sistema → Privacidad y seguridad*, baja hasta el final y pulsa *Abrir igualmente*.
   - **Linux:** `./VideoClaud.command`
3. La primera vez instala lo que falte y tarda unos minutos. Luego se abre la app y te va preguntando.

Hace falta una cuenta de Claude (suscripción o clave de API): la IA que edita es el Claude Code de tu ordenador, con tu cuenta. Sin ella puedes editar a mano, hacer el primer montaje automático y todo lo demás.

## Qué hace
- **Pregunta antes de tocar nada.** Para qué es, para quién, qué tono, cuánto dura. Si no sabes qué contestar, decide él.
- **12 estilos hechos por entero**, con su letra, sus colores, su música, su forma de cortar y sus trucos. También copia el aire de un vídeo que te guste o hace uno con tu marca.
- **Entiende lo que se dice** y corta silencios, muletillas y tomas repetidas. Puedes editar borrando palabras del texto.
- **Junta varias cámaras y el micro aparte** por el sonido, sabe quién habla y pasa de una cara a otra él solo.
- **Pone lo que hace falta:** títulos detrás de la persona, mapas que vuelan, gráficas, documentos, productos en 3D, 68 piezas en total. Y dibuja las que no existen.
- **Tu producto en 3D:** con soltar su modelo (`.glb` o `.stl`) ya tienes un vídeo. Lo mueve en un plató, señala sus partes y le cambia el color mientras gira.
- **Música hecha para tu vídeo**, que sube, se calla y remata donde toca. Sin derechos que pagar.
- **Vídeos sin grabar nada:** guion, voz, mapas y archivo libre.
- **De un directo o un pódcast, varios cortos**, con su gancho y su título. Los eliges de una lista y cada uno queda como un vídeo aparte, para retocarlo.
- **Graba desde el ordenador o el móvil**, con el guion en pantalla. Y si los clips ya están en el móvil, los pasas con un código QR, sin cables ni aplicaciones.
- **Series:** «otro como este» repite el estilo, el ritmo y el arranque de un vídeo tuyo con otra historia.
- **En otro idioma:** con tu voz y subtítulos, o doblado con una voz de IA. Adapta las frases, los precios y las fechas; no traduce al pie de la letra.
- **Se revisa solo** antes de darte nada: cortes, subtítulos, sonido, zonas tapadas por los botones de cada red. Y tapa con un pitido la palabra que marques.
- **Entrega todo:** vertical, cuadrado y horizontal, portada, subtítulos, textos para cada red, un carrusel de fotos, el sonido en MP3 y una carpeta para seguir en Premiere, DaVinci o Final Cut.
- **Publica y aprende**, si quieres: calendario, programación en tus redes, y las cifras convertidas en qué repetir.

¿Quieres verlo antes de grabar nada? En la pantalla de inicio hay vídeos de ejemplo ya montados: ábrelos y tócalo todo.

## Lo que no hace
Nunca publica sin que lo apruebes. No clona voces ni cambia caras. No inventa datos ni reseñas. Tus vídeos y tu voz no salen de tu ordenador: a la IA le llegan el texto de lo que se dice y algunos fotogramas.

## Desde la terminal
Todo lo que hace la app se puede hacer con `vc`:

```
vc nuevo "Mi primer vídeo" --tipo clips
vc borrador V001 --estilo impacto
vc montar V001
```
`vc --help` enseña las órdenes y `vc guia`, el manual del oficio que lee la IA. Cómo está hecho por dentro: [docs/ARQUITECTURA.md](docs/ARQUITECTURA.md).

## Licencia
Se puede mirar el código, pero no es libre: [LICENSE](LICENSE). Lo que incluye de otros autores está en [AVISOS.md](AVISOS.md). VideoClaud no pertenece a Anthropic.

---

## English

**You film. It asks, edits and shows you as it goes. You approve.**

VideoClaud is a desktop app that edits videos with AI. No tired templates: it asks you a few questions, pitches several directions, cuts the video in front of you and lets you change anything.

### Getting started
1. Download the project (green **Code → Download ZIP** button) and unzip it where it's going to live.
2. Double-click:
   - **Windows:** `VideoClaud.cmd`. If a blue warning shows up: *More info → Run anyway*.
   - **Mac:** `VideoClaud.command`. The first time it gets blocked: go to *System Settings → Privacy & Security*, scroll to the bottom and click *Open Anyway*.
   - **Linux:** `./VideoClaud.command`
3. The first time it installs whatever is missing, which takes a few minutes. Then the app opens and walks you through it, in English or Spanish.

You need a Claude account (subscription or API key): the AI that edits is the Claude Code on your own computer, signed in as you. Without it you can still edit by hand and get an automatic first cut.

### What it does
- **Asks before touching anything:** what it's for, who it's for, tone, length. Not sure? It decides.
- **12 complete styles**, each with its own type, colours, music, cutting and tricks. It can also borrow the feel of a video you like, or build a style from your brand.
- **Understands speech**, and removes silences, filler words and repeated takes. Edit by deleting words from the transcript.
- **Lines up several cameras and a separate mic** by their sound, knows who is talking and cuts between faces on its own.
- **Adds what the story needs:** titles behind the person, flying maps, charts, documents, 3D products, 68 building blocks in all. And it draws the ones that don't exist.
- **Your product in 3D:** drop its model (`.glb` or `.stl`) and you have a video. It moves through a studio, points out its parts and changes colour as it turns.
- **Music made for your video**, rising, stopping and landing where it should. No royalties.
- **Videos without filming:** script, voice, maps and free archive footage.
- **One stream or podcast, several shorts**, each with its hook and title. Pick them from a list; each becomes its own video, ready to tweak.
- **Record from your computer or phone**, with the script on screen. If the clips are already on your phone, send them over with a QR code: no cables, no apps.
- **Series:** "another like this one" reuses the style, pace and opening of one of your videos with a new story.
- **In another language:** your voice with captions, or dubbed with an AI voice. It adapts lines, prices and dates instead of translating word for word.
- **Checks its own work** before handing it over: cuts, captions, sound, areas hidden by each network's buttons. It bleeps any word you mark, too.
- **Delivers everything:** vertical, square and horizontal, cover, captions, texts for each network, a photo carousel, the audio as MP3 and a folder to carry on in Premiere, DaVinci or Final Cut.
- **Publishes and learns**, if you want: a calendar, scheduling to your accounts, and numbers turned into what to repeat.

Want to see it before filming anything? The home screen has example videos, already edited: open them and play with everything.

### What it won't do
It never publishes without your approval. It doesn't clone voices or swap faces. It doesn't make up data or reviews. Your videos and your voice stay on your computer: the AI receives the text of what is said and some still frames.

### Licence
You can read the code, but it isn't open source: [LICENSE](LICENSE). Third-party components are listed in [AVISOS.md](AVISOS.md). VideoClaud is not affiliated with Anthropic.
