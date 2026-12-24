# El fuego degrada el bosque nativo más de lo que cambia el uso del suelo

Evaluación causal a nivel de píxel con MapBiomas Chile (Cobertura y Uso del Suelo, Colecciones 1, 2 y 3), MapBiomas Fuego (Colección 1) y Landsat en el centro-sur de Chile, 1999–2025.

**El mayor daño.** Tres años después, los incendios de 2014–2021 dejaron degradadas unas **32.000 ha de bosque nativo** (IC 95 %: 27.500–36.900; +27 pp), o 24.000 ha si se cuenta solo el bosque que el mapa nunca vio como plantación. A los siete años el efecto es de +14 pp, con un rango de 9 a 27 según qué incendios se incluyan. Landsat muestra una caída coherente con el mapa, aunque no es una validación independiente.

**¿Cambia el uso del suelo? Casi nada en promedio; hay señales en el bosque nativo.** Con la Colección 2, el efecto promedio sobre el paso a uso antrópico queda entre −0,25 y +0,50 pp (k = 1–3, cohortes 2014–2021). El bosque nativo quemado se convierte más en los incendios de 2022–2023 (+6,4 pp con la Colección 2 y +1,8 pp con la 3); en los de 2014–2021 la señal es frágil (+0,9 pp, sin confirmación en la Colección 3). No se detecta aumento de infraestructura, pero a 30 m no se ven las parcelaciones.

**Auditoría.** `auditoria.py` somete los resultados a re-emparejamiento en cada réplica del bootstrap, bloques de 5 a 50 km, cotas de Rosenbaum y E-value, comparaciones múltiples, exclusión de cada cohorte y controles alejados del fuego. `verificar_cifras.py` contrasta cada cifra del informe, de este archivo y de `HALLAZGOS.md` con su tabla de origen.

Postulación al **Premio MapBiomas Chile, 1.ª edición — Categoría Análisis Técnico o Científico**.

Autor: Cristóbal Martínez Arochas, Ingeniería Civil en Ciencia de Datos, PUCV.

**Contraste con la Colección 3 (diciembre de 2026).** El promedio sigue siendo casi nulo. En bosque nativo, el efecto de 2014–2021 baja a +0,1 pp (n. s.), y el de las cohortes sin censura 2022–2023 se mantiene positivo (+1,8 pp; +4,7 pp con la Colección 2 en los mismos píxeles). Esa cifra difiere de los +6,4 pp de arriba porque parte de otra muestra y de otra definición de bosque. La degradación no se puede medir con la Colección 3, porque su filtro de frecuencia unifica las clases naturales. Detalle en la sección 5.10 del informe.

Para reproducirlo: `extraccion_gee_col3.js` → CSV en `datos/col3/` → notebook 02c → `python robustez.py col3` → `python comparacion_col3.py` → `python diagnostico_bosque_col3.py` → `python figura_col3.py`. `python verificacion_dynamicworld.py` genera el script de Earth Engine para el contraste con Dynamic World y `python analisis_dynamicworld.py` lo analiza. `python prueba_filtro_col3.py` simula el filtro sobre la Colección 2.

**Degradación, hectáreas y Landsat (secciones 5.2 y 5.3).** `python hectareas_degradadas.py` → `python figura_degradacion.py`. `python verdor_landsat.py` sortea los pares y genera `verdor_landsat.js` para Earth Engine → CSV en `datos/col2/verdor_landsat.csv` → `python analisis_verdor.py` → `python figura_verdor.py`.

## Pregunta

Entre píxeles con la misma cobertura natural o silvícola el año previo, ¿cuánto aumenta un incendio la probabilidad de pasar a agricultura, pastura o infraestructura, por sobre lo que habría ocurrido sin fuego? ¿Dónde se concentra ese efecto?

Es el dato que falta en el debate sobre prohibir el cambio de uso de suelo en terrenos quemados. El 6 de marzo de 2024 la Cámara rechazó esa prohibición de 30 años (62 votos a favor, 71 en contra y 11 abstenciones) y no se ha repuesto: el Congreso votó la Ley de Incendios en noviembre de 2026 y en diciembre el Gobierno ingresó un veto, pendiente de votación.

> **Resultados: ver `HALLAZGOS.md`.** Análisis principal con la Colección 2 (Earth Engine, 19-10-2026): `02b_analisis_causal_col2.ipynb`, `figuras_col2/`, `resultados_col2/`. Replicación con la Colección 1: `02_analisis_causal.ipynb`, `figuras/`, `resultados/`.
>
> Colección 2: `extraccion_gee_col2.js` (pegar en el Code Editor de Earth Engine) → CSV en `datos/col2/` → notebook 02b (`COLECCION = 2`) → `python robustez.py col2` → `python figuras_extra.py col2` → `python figura_replicacion.py`.

## Archivos

| Archivo | Qué hace |
|---|---|
| `HALLAZGOS.md` | Resumen de resultados, validez y limitaciones de la corrida con datos reales. |
| `informe/` | Informe de postulación (`Informe_Premio_MapBiomas_Fuego_CambioUso.pdf/.docx`) y su generador (`build_informe.js`). |
| `figuras_extra.py`, `figura_replicacion.py` | Mapa de focos, conversión persistente y figura de replicación entre colecciones. |
| `extraccion_navegador.js` | **Extracción usada:** lee por ventanas los GeoTIFF públicos de MapBiomas (Cobertura Col. 1 y Fuego Col. 1) sin necesidad de cuenta. |
| `datos/` | Muestra extraída (`muestra_mapbiomas_col1.csv`, 204.182 píxeles), hectáreas quemadas por cohorte y metadatos. |
| `02_analisis_causal.ipynb` | Emparejamiento, estudio de eventos, cotas, heterogeneidad, hectáreas y figuras. Ejecutado con los datos reales (`FUENTE = "real"`, `COLECCION = 1`). |
| `asignar_regiones.py`, `datos/regiones_zona_estudio.geojson` | Región oficial de cada píxel (límites MapBiomas Chile, nivel político 2). |
| `robustez.py`, `prep_real.py` | Conversión persistente, destino de las conversiones transitorias, sensibilidad, placebo espacial, región × cobertura. |
| `auditoria.py`, `figura_auditoria.py`, `resultados_auditoria/` | Pruebas de solidez y sus tablas. |
| `verificar_cifras.py` | Contrasta cada cifra de los documentos con su CSV (`resultados_auditoria/verificacion_cifras.csv`). |
| `muestra_validacion.py`, `validacion_visual/` | Kit para validar a ciegas las conversiones de bosque nativo quemado: muestra, página de revisión y cálculo de la precisión. **Sin completar.** |
| `figura_ejemplos.py` | Ejemplos visuales de la muestra: trayectoria anual de cobertura de 16 píxeles (`validacion_visual/ejemplos_trayectorias.png`, Fig. 15 del informe). |
| `requirements.txt` | Dependencias de Python. |
| `figuras/`, `resultados/` | Figuras y tablas de la corrida real. |
| `fuegocausal.py` | Módulo con todo el estimador (reutilizable y documentado). |
| `01_extraccion_gee.ipynb` | Alternativa en Earth Engine con la **Colección 2** (1999–2024); requiere cuenta de Earth Engine. |
| `simular.py`, `validar_simulacion.py`, `validacion_simulada/` | Paisaje sintético con efecto conocido y la validación del estimador. |

## Cómo correrlo

**Ruta usada (sin cuenta):** abre `https://storage.googleapis.com/mapbiomas-public/` en Chrome, pega `extraccion_navegador.js` en la consola y ejecuta `await correr()` (~5–10 min). Copia los 3 archivos descargados a `datos/`, abre el notebook 02 con `FUENTE = "real"`, `COLECCION = 1` y ejecuta todo. Luego corre `python robustez.py`.

**Ruta Colección 2 (Earth Engine):**

1. **Notebook 01:** pon tu ID de proyecto de Earth Engine en `PROYECTO_GEE` y ejecútalo en orden. Las celdas 3.1 y 3.2 verifican el acceso a los datos. Si 3.2 falla, la 3.3 imprime los comandos para ingerir los GeoTIFF de Fuego como assets propios.
2. Espera a que las tareas terminen (*Tasks*) y descarga los CSV de la carpeta de Drive `premio_mapbiomas_fuego` a `./datos/`.
3. **Notebook 02:** cambia `FUENTE = "real"` y ejecuta todo. Las figuras quedan en `figuras/` y las tablas en `resultados/`.

Dependencias: `earthengine-api` (y opcionalmente `geemap`) para el 01; `numpy pandas scikit-learn matplotlib` para el 02.

## Diseño metodológico

- **Unidad:** píxel de 30 m. **Tratamiento:** primer incendio detectado en el año *g*. El análisis principal usa las cohortes 2014–2021; las de 2022–2023 se analizan aparte, porque el filtro del producto Fuego se trunca al final de la serie y no las censura.
- **Elegibilidad:** el píxel está en el mismo grupo de cobertura (bosque, matorral, pastizal/estepa o silvicultura) en *g−2* y *g−1*.
- **Controles:** píxeles nunca quemados entre 2013 y 2025, del mismo grupo basal y la misma región. Se emparejan por puntaje de propensión 1:1 con reemplazo y caliper de 0,2 DE del logit.
- **Covariables (fijadas en 2012):** elevación, pendiente, orientación, distancias a caminos (GRIP4), zona urbana, agricultura y plantaciones, coordenadas e inestabilidad previa de la cobertura.
- **Estimando:** ATT_k, la diferencia en la probabilidad de estar en la clase de destino *k* años después del incendio. Los destinos son uso antrópico (agricultura, pastura e infraestructura), cada uno por separado, silvicultura y degradación de bosque.
- **Efecto resumen:** promedio de k = 1–3 solo con cohortes balanceadas (observables en los tres años). Robustez con k = 1–5.
- **Inferencia:** bootstrap por bloques espaciales de unos 10 km, ponderado por superficie.
- **Ponderación:** según las hectáreas quemadas por región y cohorte, para escalar el ATT a hectáreas atribuibles.

### El punto crítico: el filtro del producto Fuego

Según el ATBD y el repositorio `mapbiomas/chile-fire`, el filtro LULC borra la quema de todo píxel cuya cobertura es infraestructura, agricultura, pastura o agua durante 4 años consecutivos desde el año del incendio. Esto oculta justamente las conversiones inmediatas y estables al uso antrópico, el fenómeno que se quiere medir. Un análisis ingenuo lo subestima sin saberlo. Se corrige en dos pasos:

1. **Regla simétrica:** se excluye de tratados y controles todo píxel que el filtro habría borrado en *g*.
2. **Identificación parcial (cotas):**
   - La regla *conservadora* mantiene controles con conversión posterior, que pueden ser incendios ocultos. Da la cota inferior.
   - La regla *estricta* los descarta. Da la cota superior, deliberadamente amplia, porque trata toda conversión estable de los controles como incendio oculto.

En la simulación, el efecto verdadero (6,4 %) queda dentro de las cotas (5,7 %–8,9 %), mientras el contraste ingenuo marca 4,8 % (Anexo A, Fig. 13 del informe).

## Validación visual de las conversiones (pendiente)

**Todavía no se ha hecho.** `muestra_validacion.py` sorteó 146 píxeles de bosque nativo quemado: 102 que el mapa da como convertidos a uso antrópico tres años después y 44 que no. Para revisarlos a ciegas basta abrir `validacion_visual/revisar_puntos.html` en el navegador: muestra las imágenes de alta resolución de antes y después de cada punto y guarda las respuestas. Al terminar, `python validacion_visual/calcular_precision.py` calcula la precisión con su intervalo de confianza. Detalle en `validacion_visual/PROTOCOLO.md`.

## Entorno

Python 3.11 o superior. Dependencias: `pip install -r requirements.txt`. El informe se compila con Node (`npm install docx`, luego `node informe/build_informe.js`).

## Checklist de las bases

- [x] Usa datos de MapBiomas Chile: Cobertura Col. 1, 2 y 3 + Fuego Col. 1 (req. 1).
- [x] Trabajo concluido con resultados verificables (req. 3).
- [x] En español (req. 5).
- [x] Código público en GitHub o anexado (req. 8).
- [x] Cita según https://chile.mapbiomas.org/terminos-de-uso/ (req. 9).
- [ ] Anexo I firmado por todos los autores (req. 10).
- [ ] Postulado por el formulario oficial antes del cierre (15 de enero de 2027, 23:59).

## Limitaciones a declarar

- Fuego parte en 2013, así que no hay historia de quemas anterior.
- La magnitud de la conversión del bosque nativo depende de la colección.
- La cobertura llega a 2024 (2025 en la Colección 3): las cohortes recientes tienen menos años de seguimiento.
- Con resultados absorbentes, los coeficientes pre-incendio son ~0 por construcción. La validez descansa en el balance, la estabilidad previa y la simulación.
- La clase «bosque nativo» del mapa incluye píxeles que podrían ser plantación, sobre todo en el Maule y Biobío.
- La persistencia del daño a siete años depende de los incendios de 2015 y 2017.
- La conversión no se ha validado con imágenes de alta resolución.
- Los errores de clasificación de MapBiomas afectan a ambos grupos.
