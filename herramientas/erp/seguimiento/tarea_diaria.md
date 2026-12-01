# Tarea diaria: informe de seguimiento de NV (días y hora según la configuración de la página; 8:27 por defecto)

Pedido de Matías (01-12-2026). Página: https://claude.ai/artifact/8fDmPLRJ4DkhvCTQWe1w2L (fuente: `herramientas/erp/seguimiento/pagina.html`).
La página guarda en su base qué NV se siguen (`seguimiento/config` → `{"nvs": ["ITT|471", ...]}`) y muestra los informes
(`informes/<AAAA-MM-DD>`). Los cambios salen de un programa, sin IA (`historial.py` y `seguimiento.py`); el agente solo
escribe un resumen corto. Lo único que sale es el mail del informe, solo a los destinatarios de la configuración.

## Pasos
1. Repositorio `ricardoalvarezu2-cyber/cotizador-itt-2.0` (el único vigente). Si no está en la sesión: `add_repo` (access "push"),
   clonarlo y registrarlo. `git pull origin main`. Leer `CLAUDE.md`.
2. `python herramientas/erp/historial.py` (guarda la lectura del día en la rama `erp-historial` y escribe `cambios/<fecha>.json`).
   - Si dice **"ya procesada"**: hoy no hubo lectura nueva del sistema (la PC estaba apagada o el `.bat` falló). Escribir igual
     el informe del día (paso 6, con mail si está activo) con solo `{"fecha": hoy, "resumen": "Hoy no llegó una lectura nueva del sistema (la última es del <fecha>). Revisar que la PC esté prendida y la tarea «Cotizador ITT - Actualizar ERP».", "nvs": []}` y terminar.
   - Si dice **"Primera foto"**: no hay contra qué comparar; terminar sin informe.
3. Leer la configuración: `ArtifactData get` (url de la página, collection `seguimiento`, doc_id `config`; anotar su `version`).
   Guardarla completa en `config.json` (scratchpad): `nvs`, `dejar_completadas` y `envio` (`activo`, `mails`, `dias`, `hora`, `cron`).
   - **Horario:** si `envio.cron` existe y es distinto del de esta tarea (`get_trigger` de `trig_01QFZoHWdLEWagE1gF5YfdPy`), aplicarlo con
     `update_trigger` (solo `cron_expression`). Lo pidió Matías desde la página; vale para las próximas corridas.
   - Si `nvs` está vacío: informe con resumen "No hay NV seguidas: marcalas en Monitoreo." y seguir al paso 6.
4. `python herramientas/erp/seguimiento.py informe --config config.json --salida informe.json` (toma el último `cambios/*.json`).
   Sale una sección por NV (introducción y después solo sus cambios; las NV con más cambios primero; "Sin cambios" en las demás).
   Con `dejar_completadas`, `informe.json` trae `dejar_de_seguir`: sacar esas NV de `nvs` con `ArtifactData update` del documento
   `seguimiento/config` (`if_version` = la versión leída en el paso 3).
5. Agregar a `informe.json` el campo `"texto"`: 2 a 4 líneas en español rioplatense con lo que conviene mirar hoy (los ítems
   `"nivel": "atencion"` primero: OC con entrega que se atrasa, renglones de NV que cambian cantidad, precio o fecha, bajas, cambios
   de fórmula). Solo con lo que dice el informe; sin inventar. Si no hay cambios, una línea que lo diga.
6. **Mail:** si `envio.activo` y hay `mails`: `python herramientas/erp/seguimiento.py mail --informe informe.json --salida mail` y mandar
   `mail.html` (o `mail.txt` si la herramienta no acepta HTML) a todos los `mails`, asunto «Seguimiento de NV · informe del DD-MM-AAAA»,
   con el conector de Gmail (cargarlo con ToolSearch "gmail send"). Anotar en `informe.json` el campo `"mail"`: «Enviado a … a las HH:MM»
   o «No se envió: …» (por ejemplo, si la tarea no tiene el conector de Gmail: se agrega en claude.ai → tareas programadas → editar → conectores).
   Nunca mandar a otras direcciones que las de la configuración.
   Después guardar el informe: `ArtifactData set` (collection `informes`, doc_id = la fecha `AAAA-MM-DD` del informe, `file_path` informe.json).
   Si el documento ya existe, leerlo antes y pasar su `version` como `if_version`.
7. Actualizar los datos de la página: `python herramientas/erp/seguimiento.py json --salida <scratchpad>/seg/erp.json`, copiar
   `herramientas/erp/seguimiento/pagina.html` a `<scratchpad>/seg/index.html`, `Artifact read` de la url (hace falta antes de
   publicar) y `Artifact publish` con `url`, `file_path` = index.html y `files` = {"erp.json": ruta}. Sin `capabilities`
   (se conservan db, sample, downloads, tts, dictation y mcp).
8. Respuesta final de una línea: el resumen del informe, si se mandó el mail y si hubo algún error.
