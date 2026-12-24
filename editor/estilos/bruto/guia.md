# Bruto

Un cartel pegado encima de otro. Letra que no cabe, colores que chocan y cortes al golpe de la música. Para ropa, comida, conciertos, bares, rebajas y marcas que no piden perdón.

```json montaje
{
  "estilo": {"id": "bruto", "paleta": "naranja"},
  "planos": [
    {"escena": {"tipo": "palabra", "texto": "PISA", "repite": 2}, "pulsos": 2},
    {"escena": {"tipo": "palabra", "texto": "FUERTE", "repite": 2, "tono": "oscuro"}, "pulsos": 2},
    {"escena": {"tipo": "producto3d", "modelo": "zapatilla.glb", "gira": -60, "sube": 12, "zoom": 1.25, "vel": 70, "tono": "acento2"}, "pulsos": 4, "entra": "normal",
     "piezas": [{"tipo": "marquesina", "texto": "NUEVA", "filas": 1, "y": 1330, "giro": -5}]},
    {"escena": {"tipo": "producto3d", "modelo": "zapatilla.glb", "gira": 160, "sube": 40, "zoom": 1.9, "vel": -40}, "pulsos": 2},
    {"escena": {"tipo": "titular", "texto": "12 HORAS\n*0 AMPOLLAS*", "tono": "papel"}, "pulsos": 3, "entra": "fuerte"},
    {"escena": {"tipo": "producto3d", "modelo": "zapatilla.glb", "gira": 30, "sube": 14, "zoom": 1.05, "vel": 30, "alto": 0.17}, "pulsos": 4, "entra": "normal",
     "piezas": [{"tipo": "precio", "antes": 120, "ahora": 79, "en": 0.1, "pos": "abajo"}]}
  ],
  "musica": {"genero": "percusion", "partes": [{"en": 0, "pasa": "fuerte"}, {"plano": 5, "pasa": "media"}, {"plano": 6, "pasa": "fuerte"}]},
  "portada": {"en": 2.2}
}
```

## Haz
- **Corta al golpe.** `pulsos` 2, 2, 4, 2, 3, 4: la música manda y el ojo lo nota.
- Una palabra por pantalla, tan grande que casi se sale. El color de fondo cambia con ella.
- El producto, girando o cayendo, nunca posando.
- Rebaja en grande: el precio de antes, tachado de verdad.
- Blanco y negro duro en las personas y un solo color encima.

## No hagas
- Degradados, sombras suaves, fundidos ni esquinas redondas.
- Frases largas. Si pasa de cuatro palabras, son dos pantallas.
- Cuatro colores a la vez: dos y el negro.
- Bajar el ritmo a la mitad: o vas, o no vas.

## Sus trucos
`marquesina` cruzada por delante del producto · `estallido` detrás del precio · `sello` torcido · `look` bn_duro · la misma toma tres veces, cada vez más cerca.

Paletas: `naranja` es la suya; `azul` para deporte y noche, `rosa` para moda y belleza, `lima` para comida y bebida.
