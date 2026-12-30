# Bruto

Un cartel pegado encima de otro. Letra que no cabe, colores que chocan y cortes al golpe de la música. Para ropa, comida, conciertos, bares, rebajas y marcas que no piden perdón.

```json montaje
{
  "estilo": {"id": "bruto", "paleta": "naranja"},
  "planos": [
    {"escena": {"tipo": "palabra", "texto": "PISA", "repite": 2}, "pulsos": 2},
    {"escena": {"tipo": "palabra", "texto": "FUERTE", "repite": 2, "tono": "oscuro"}, "pulsos": 2},
    {"escena": {"tipo": "producto3d", "modelo": "zapatilla.glb", "gira": -50, "sube": 10, "zoom": 1.05, "vel": 34, "tono": "acento2"}, "pulsos": 4, "entra": "normal",
     "piezas": [{"tipo": "marquesina", "texto": "NUEVA", "filas": 1, "y": 1330, "giro": -5}]},
    {"escena": {"tipo": "titular", "texto": "12 HORAS\n*0 AMPOLLAS*", "tono": "papel"}, "pulsos": 4, "entra": "fuerte"},
    {"escena": {"tipo": "producto3d", "modelo": "zapatilla.glb", "gira": -30, "sube": 10, "zoom": 0.95, "vel": 16, "alto": 0.17}, "pulsos": 4, "entra": "normal",
     "piezas": [{"tipo": "precio", "antes": 120, "ahora": 79, "en": 0.1, "pos": "abajo"}]}
  ],
  "musica": {"genero": "percusion", "partes": [{"en": 0, "pasa": "fuerte"}, {"plano": 4, "pasa": "media"}, {"plano": 5, "pasa": "fuerte"}]},
  "portada": {"en": 2.2}
}
```

## Haz
- **Corta al golpe.** `pulsos` 2, 2, 4, 4: la música manda y el ojo lo nota. Lo que hay que leer o mirar, 4.
- Una palabra por pantalla, tan grande que casi se sale. El color de fondo cambia con ella.
- El producto, entero y girando despacio: que se vea qué es.
- Rebaja en grande: el precio de antes, tachado de verdad.
- Blanco y negro duro en las personas y un solo color encima.

## No hagas
- Degradados, sombras suaves, fundidos ni esquinas redondas.
- Frases largas. Si pasa de cuatro palabras, son dos pantallas.
- Cuatro colores a la vez: dos y el negro.
- Bajar el ritmo a la mitad: o vas, o no vas.

## Sus trucos
`marquesina` cruzada por delante del producto · `estallido` detrás del precio · `sello` torcido · `look` bn_duro en las personas.

Paletas: `naranja` es la suya; `azul` para deporte y noche, `rosa` para moda y belleza, `lima` para comida y bebida.
