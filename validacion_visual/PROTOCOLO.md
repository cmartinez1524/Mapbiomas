# Protocolo de validación visual

**Estado: sin completar.** Ninguna cifra del informe usa esta validación.

**Objetivo.** Comprobar con imágenes de alta resolución si las conversiones de bosque nativo quemado a uso antrópico que muestra MapBiomas (Colección 2) son reales o errores de clasificación.

**Muestra.** 146 píxeles de bosque nativo quemados entre 2014 y 2021: 102 que el mapa clasifica como agricultura, pastura o infraestructura tres años después del incendio y 44 que no. El orden es aleatorio y la página de revisión no dice a qué grupo pertenece cada punto. Para que la revisión sea a ciegas, no abras `clave_muestra.csv` ni `ejemplos_trayectorias.png` antes de terminar.

## Pasos

1. Abre `revisar_puntos.html` en el navegador, con conexión a internet. Muestra cada punto con imágenes de antes del incendio y de dos años después o más (Esri, World Imagery Wayback), con la fecha de captura. El recuadro amarillo mide 30 × 30 m: responde solo por lo que hay adentro.
2. Responde tres preguntas por punto, con el mouse o el teclado:
   - ¿Había bosque nativo antes? `S` sí, `N` no, `D` dudoso.
   - ¿Qué hay después? Teclas `1` a `9` y `0`.
   - ¿Pasó a uso agrícola, ganadero o construido? La página propone la respuesta según la anterior; cámbiala con `J` sí, `K` no, `L` dudoso.
   - `Enter` pasa al siguiente.
3. Si la imagen no alcanza para decidir, abre el punto en Google Earth con el botón de la página o marca «dudoso». Una plantación no cuenta como conversión: es uso silvícola, que el informe mide aparte.
4. Las respuestas se guardan solas en el navegador, así que puedes parar y seguir después en el mismo computador. Para respaldar o cambiar de equipo, usa **Descargar respuestas** y **Cargar avance**.
5. Al terminar, pulsa **Descargar respuestas**, deja `respuestas_validacion.csv` en esta carpeta y ejecuta:

       python calcular_precision.py

Lo ideal es que otra persona revise por separado unos 30 puntos, para medir cuánto coinciden dos observadores.

También se puede trabajar en Google Earth Pro con `muestra_validacion.kml` y completar `muestra_validacion.xlsx`; el programa lee cualquiera de las dos planillas.

## Qué se calcula

- **Precisión:** de los puntos que el mapa da como convertidos, qué parte lo está en la imagen.
- **Omisión:** de los que el mapa da como no convertidos, qué parte sí se convirtió.
- **Bosque previo:** qué parte tenía de verdad bosque nativo antes del incendio.
- **Tasa corregida:** proporción de bosque quemado convertido a los tres años, corregida por los dos primeros errores.

Cada cifra sale con su intervalo de confianza al 95 %, en versión simple y ponderada por la superficie que representa cada estrato (`estratos.csv`). Los puntos dudosos quedan fuera de la estimación central y se informa cuánto cambiaría si todos fueran «sí» o todos «no». El resultado queda en `resultado_validacion.csv`.

**Límite.** El programa corrige la proporción de bosque quemado convertido, no el efecto causal: para eso habría que revisar también los controles no quemados.

## Archivos

`revisar_puntos.html` se genera con `buscar_imagenes.py` a partir de `plantilla_revision.html` e `imagenes.json`. La muestra se sortea con `muestra_validacion.py` (semilla fija).
