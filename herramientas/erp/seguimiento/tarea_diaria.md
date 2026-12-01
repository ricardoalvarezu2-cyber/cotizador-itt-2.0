# Tarea diaria: informe de seguimiento de NV (8:30)

Pedido de Matías (01-12-2026). Página: https://claude.ai/artifact/8fDmPLRJ4DkhvCTQWe1w2L (fuente: `herramientas/erp/seguimiento/pagina.html`).
La página guarda en su base qué NV se siguen (`seguimiento/config` → `{"nvs": ["ITT|471", ...]}`) y muestra los informes
(`informes/<AAAA-MM-DD>`). Los cambios salen de un programa, sin IA (`historial.py` y `seguimiento.py`); el agente solo
escribe un resumen corto. Nunca se envía nada a nadie.

## Pasos
1. Repositorio `ricardoalvarezu2-cyber/cotizador-itt-2.0` (el único vigente). Si no está en la sesión: `add_repo` (access "push"),
   clonarlo y registrarlo. `git pull origin main`. Leer `CLAUDE.md`.
2. `python herramientas/erp/historial.py` (guarda la lectura del día en la rama `erp-historial` y escribe `cambios/<fecha>.json`).
   - Si dice **"ya procesada"**: hoy no hubo lectura nueva del sistema (la PC estaba apagada o el `.bat` falló). Escribir igual
     el informe del día (paso 5) con solo `{"fecha": hoy, "resumen": "Hoy no llegó una lectura nueva del sistema (la última es del <fecha>). Revisar que la PC esté prendida y la tarea «Cotizador ITT - Actualizar ERP».", "nvs": []}` y terminar.
   - Si dice **"Primera foto"**: no hay contra qué comparar; terminar sin informe.
3. Leer qué NV se siguen: `ArtifactData get` (url de la página, collection `seguimiento`, doc_id `config`). Guardar
   `{"nvs": [...]}` en `config.json` (scratchpad). Si no existe o está vacío, informe con resumen "No hay NV seguidas: marcalas en Monitoreo." y terminar.
4. `python herramientas/erp/seguimiento.py informe --config config.json --salida informe.json` (toma el último `cambios/*.json`).
5. Agregar a `informe.json` el campo `"texto"`: 2 a 4 líneas en español rioplatense con lo que conviene mirar hoy (los ítems
   `"nivel": "atencion"` primero: OC con entrega que se atrasa, renglones de NV que cambian cantidad, precio o fecha, bajas, cambios
   de fórmula). Solo con lo que dice el informe; sin inventar. Si no hay novedades, una línea que lo diga.
6. Guardar el informe: `ArtifactData set` (collection `informes`, doc_id = la fecha `AAAA-MM-DD` del informe, `file_path` informe.json).
   Si el documento ya existe, leerlo antes y pasar su `version` como `if_version`.
7. Actualizar los datos de la página: `python herramientas/erp/seguimiento.py json --salida <scratchpad>/seg/erp.json`, copiar
   `herramientas/erp/seguimiento/pagina.html` a `<scratchpad>/seg/index.html`, `Artifact read` de la url (hace falta antes de
   publicar) y `Artifact publish` con `url`, `file_path` = index.html y `files` = {"erp.json": ruta}. Sin `capabilities`
   (se conservan db y sample).
8. Respuesta final de una línea: el resumen del informe y si hubo algún error.
