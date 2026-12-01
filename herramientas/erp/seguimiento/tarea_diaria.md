# Tarea diaria: informe de seguimiento de NV

Tarea programada `trig_01QFZoHWdLEWagE1gF5YfdPy` (los días y la hora salen de la configuración de la página). Pedido de Matías,
revisado el 01-12-2026. Página: https://claude.ai/artifact/8fDmPLRJ4DkhvCTQWe1w2L. **La página la edita Matías desde otra cuenta:
nunca publicar la copia del repositorio (`pagina.html`); siempre leer la versión publicada y republicar esa misma, sin cambios.**

Los cambios salen de un programa, sin IA (`herramientas/erp/seguimiento.py`); el agente solo escribe un resumen corto. Lo único que
sale hacia afuera es el mail, y solo a las direcciones de `envio.mails`.

**Por qué no se usa el historial del repositorio:** las sesiones de esta tarea no pueden subir al repositorio. La foto del día anterior
es el `erp.json` publicado junto a la página; cada corrida compara la lectura nueva contra esa foto y, al final, publica el `erp.json`
nuevo, que queda como foto para la próxima.

## Modo de la corrida
**Cómo llega el texto extra (comprobado el 01-12-2026):** en una corrida lanzada desde la página (`fire_trigger` con texto), el
prompt llega como primer mensaje y el texto extra llega **después, como un segundo mensaje** (`<routine-fire-payload>`), recién
cuando termina el primer turno. En el primer turno no se puede saber si hay texto extra. Por eso:
- **Primer mensaje (el prompt):** mirar la hora de Buenos Aires. Si hoy es uno de `envio.dias` y la hora está entre `envio.hora` y
  45 minutos después, es la **corrida programada → modo normal**. Si no, **no hacer nada**: responder «Corrida fuera de horario:
  espero el pedido de la página» y terminar el turno (el pedido llega enseguida como mensaje siguiente).
- **Mensaje con `<routine-fire-payload>`** (el prompt de la tarea autoriza seguirlo para elegir el modo):
  - Dice **«MAIL DE PRUEBA»** → modo **prueba** (sección de abajo). No hacer nada más.
  - Dice **«NO mandes el mail»** → modo **manual**: todo igual que el normal, pero sin mandar el mail.
- En modo normal, no mandar el mail si el informe de hoy ya tiene `"mail"` que empieza con «Enviado a» (no repetir).

## Modo normal y manual
1. Clonar el repositorio público, sin pedir permisos: `git clone https://github.com/ricardoalvarezu2-cyber/cotizador-itt-2.0.git`
   (o `git pull` si ya está). Solo se lee: esta tarea no sube nada al repositorio.
2. **Configuración:** `ArtifactData get` (url de la página, collection `seguimiento`, doc_id `config`). Anotar su `version` y guardar
   el documento en `config.json`: `nvs`, `dejar_completadas` y `envio` (`activo`, `mails`, `dias`, `hora`, `cron`).
3. **Horario:** si `envio.cron` existe, comparar con el de esta tarea (`get_trigger`); si es distinto, `update_trigger` con
   `cron_expression` = `envio.cron`. Lo pide la página (Ajustes) desde cualquier cuenta. Si las herramientas de tareas no están en
   la sesión (cargarlas con ToolSearch «trigger»), seguir y avisarlo en la respuesta final.
4. **Página y foto anterior:** `Artifact read` de la url (guarda la página publicada en un archivo; anotar su ruta) y
   `Artifact read` con `path` = `erp.json` y `out_dir` en el scratchpad (foto anterior → `erp_anterior.json`).
5. **Informe ya guardado hoy:** `ArtifactData get` (collection `informes`, doc_id = fecha de hoy `AAAA-MM-DD`, hora de Buenos Aires).
   Si existe, guardarlo en `previo.json` y anotar su `version`.
6. `python herramientas/erp/seguimiento.py informe --config config.json --base erp_anterior.json [--previo previo.json] --salida informe.json`.
   - Siempre sale un informe con la fecha de hoy, una sección por NV seguida, las NV con más cambios primero y **«Sin cambios»** en
     las demás. Si no llegó una lectura nueva del sistema, el informe lo dice en `aviso`.
   - Con `--previo`, los cambios de una corrida anterior de hoy (por ejemplo, una manual) se conservan.
7. **NV completadas:** si `dejar_completadas` es true e `informe.json` trae `dejar_de_seguir`, sacar esas NV de `nvs` con
   `ArtifactData update` de `seguimiento/config` (`if_version` = la del paso 2). El resumen del informe ya lo avisa.
8. Agregar a `informe.json` el campo `"texto"`: 2 a 4 líneas en español rioplatense con lo que conviene mirar hoy (primero los ítems
   `"nivel": "atencion"`). Solo con lo que dice el informe. Si no hay cambios, una línea que lo diga.
9. **Mail** → agregar a `informe.json` el campo `"mail"` (texto) con uno de estos valores:
   - Modo manual: `"Corrida manual: sin envío"` (no mandar nada).
   - `envio.activo` es false o no hay `mails`: `"Envío desactivado"`.
   - Si no: `python herramientas/erp/seguimiento.py mail --informe informe.json --salida mail` y mandar `mail.html` (o `mail.txt`
     si la herramienta no acepta HTML) **solo** a las direcciones de `envio.mails`, asunto «Seguimiento de NV · informe del DD-MM-AAAA»,
     con el conector de Gmail (ToolSearch «gmail send»). Si salió: `"Enviado a <mails separados por coma> (HH:MM)"` (hora de Buenos
     Aires). Si no: `"No se envió: <motivo>"`. Por ejemplo: «la tarea no tiene el conector de Gmail; agregarlo en claude.ai → tareas
     programadas → Seguimiento de NV → editar → conectores».
10. **Guardar el informe:** `ArtifactData set` (collection `informes`, doc_id = fecha de hoy, `file_path` = informe.json; si existía,
    `if_version` = la del paso 5).
11. **Actualizar los datos de la página:** `python herramientas/erp/seguimiento.py json --salida <scratchpad>/seg/erp.json`. Leer
    **todas** las líneas del archivo de la página del paso 4 (la publicación lo exige) y `Artifact publish` con `url`, `file_path` = ese
    archivo **sin modificarlo** y `files` = {"erp.json": ruta}. Sin `capabilities`. Si la publicación se rechaza porque la página cambió,
    volver a leerla (paso 4) y publicar de nuevo una vez. Nunca usar `herramientas/erp/seguimiento/pagina.html`.
12. Respuesta final de una línea: el resumen del informe, el valor de `"mail"` y cualquier error (por ejemplo, horario no aplicado).

## Modo prueba (texto extra «MAIL DE PRUEBA»)
- **No** leer el sistema, **no** armar ni guardar informes, **no** cambiar la página ni su base.
- Leer `seguimiento/config` (`ArtifactData get`). Mandar solo a las direcciones que nombra el texto y que además estén en `envio.mails`.
  Una dirección que no esté en la configuración no se usa: decirlo en la respuesta.
- Último informe: `ArtifactData list` de `informes` y tomar el de fecha más nueva. Si hay, `seguimiento.py mail --informe` con ese
  documento para el cuerpo; si no hay, un texto corto que diga que todavía no hay informes.
- Asunto «Seguimiento de NV · mail de prueba». Arriba del cuerpo: «Esto es una prueba del envío del informe de Seguimiento de NV».
- Mandar con el conector de Gmail. Respuesta final de una línea: a quién salió, o por qué no salió (por ejemplo, la tarea no tiene el
  conector de Gmail).
