# Leer los números

`datos/metricas.csv`, una fila por vídeo, red y momento:

`video,red,cuando,publicado,visitas,entero_pct,se_quedan_pct,tiempo_medio_s,me_gusta,comentarios,compartidos,guardados,seguidores,lista,notas`

- `cuando`: `24h`, `72h` o `7d` después de publicar. Se comparan solo filas del mismo momento.
- `se_quedan_pct`: los que pasan de los tres primeros segundos. `entero_pct`: los que llegan al final.
- `lista`: apuntados o clientes que vinieron de ahí, si se sabe.
- Si llega de una captura, `notas` dice «captura». Lo que no se vea en ella se deja vacío: nunca se estima.

## Qué mira qué
| si falla | se nota en | se arregla en |
|---|---|---|
| el principio | `se_quedan_pct` por debajo del 60 | la primera imagen y la primera frase |
| el medio | mucha gente pasa del segundo 3 y poca llega a la mitad | ritmo, vueltas de más, algo que se explica dos veces |
| el final | llegan y no hacen nada | lo que se pide, o que no se pida nada |
| el tema | se queda bien quien entra, pero entran pocos | título, portada, a quién le habla |

Guardados y compartidos dicen si ha servido. Los «me gusta», muy poco.

## Con cuidado
- Un vídeo no enseña nada; cinco empiezan a decir algo. Compara cada uno con la **mediana** del canal, no con el mejor.
- Cambia una sola cosa cada vez si quieres saber qué ha sido. Para eso están las versiones con otro principio.
- Escribe lo aprendido como algo que se pueda usar mañana, con los códigos que lo prueban, en `conocimiento/aprendido.md`.
