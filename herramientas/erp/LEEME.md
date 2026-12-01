# Cruce SC-OC y datos del sistema (ERP de ITT y Taval)

Herramienta hecha por Matías y registrada en el repositorio el 26-11-2026. Lee la base del sistema de gestión, que es SQL Server y solo está en la red de ITT, y arma una página local con el cruce de solicitudes (SC) y órdenes de compra (OC), las fórmulas, las ventas y un cotizador simple con los últimos costos. **No es parte del cotizador automático del repositorio.** Es una fuente de datos que puede alimentarlo; los pendientes están al final.

## Archivos

| Archivo | Qué hace |
|---|---|
| `PROGRAMAR_TAREA.bat` | (01-12-2026) Programa `ACTUALIZAR.bat /auto` una vez por día en el Programador de tareas de Windows (`Register-ScheduledTask`, tarea «Cotizador ITT - Actualizar ERP», hora a elección, 07:00 por defecto) con **StartWhenAvailable**: si a esa hora la PC está apagada, corre apenas se prende y se inicia sesión. Corre con el usuario de la PC cuando tiene la sesión iniciada, así ve `N:`. |
| `ACTUALIZAR.bat` | Lo único que se ejecuta. Con `/auto` (modo automático): no pregunta nada (sin token o con errores de lectura no sube y deja la copia anterior), no abre el navegador ni espera a GitHub Pages, y anota todo en `actualizar.log`. Desbloquea los archivos de la carpeta y corre `cruce_erp.ps1` **como texto** (`[scriptblock]::Create`), pasándole la carpeta en `CRUCE_DIR`. Así Windows no muestra la "Advertencia de seguridad" de archivos bajados de Internet o en unidad de red (pasó en `N:` el 26-11-2026). |
| `cruce_erp.ps1` | Baja la última plantilla del repositorio, se conecta a cada base, corre 6 consultas (solo `SELECT`), arma la página, sube todo a la rama `datos-erp` y abre la página de GitHub Pages. |
| `plantilla.html` | La página. Lleva adentro xlsx-js-style 1.2.0-beta para leer y escribir Excel. Sin datos funciona en modo manual: se arrastran los reportes .xls del sistema. |
| `ITTSA_ERP.udl`, `Taval_ERP.udl` | Conexiones OLE DB. **No están en el repositorio** porque tienen la contraseña (`.gitignore`); están en la carpeta de la PC de ITT. |
| `Cruce SC-OC (sistema).html` | Salida generada, con datos. No va en `main` (`.gitignore`); la copia sube a la rama `datos-erp`. |
| `github_token.txt` | Token de GitHub para subir la copia. No se sube (`.gitignore`); está en la carpeta de la PC de ITT. Si falta, el script lo pide en la ventana y lo guarda; también acepta `github_token.txt.txt` (Bloc de notas) y rechaza lo que no empiece con `github_pat_`/`ghp_`. |
| `actualizar_pagina.py` | (Lo usa Claude.) Publica la plantilla de este checkout en GitHub Pages sin volver a leer la base. |
| `armar_zip.py`, `zip/` | (Lo usa Claude.) Arma `zip/cruce_erp_itt.zip` con `.bat`, `.ps1`, plantilla y `zip/LEEME.txt`, lo que se extrae en la carpeta de la PC. |

En la PC de ITT está todo en `N:\` (carpeta del `.bat`, los `.udl` y el token). `.bat` y `.ps1` van con fin de línea CRLF, y el `.ps1` en UTF-8 **con BOM** (sin BOM, PowerShell 5 lee mal los acentos). `.gitattributes` evita que git los convierta.

## Conexiones

| Empresa | Base | Servidor | Usuario |
|---|---|---|---|
| ITT | `ITTSA` | `192.168.0.61,1436` | `sa` |
| TAVAL | `Taval` | `WS2020\WS2020`; si no conecta, el script prueba el servidor de ITT con `ITTSA_ERP.udl` y `USE [Taval]` | `sa` |

Proveedor `SQLOLEDB.1`, idioma `spanish`. **Riesgo:** `sa` es el administrador total. Las consultas son solo de lectura, pero conviene que Sistemas cree un usuario de solo lectura para estas tablas y cambiar la contraseña de `sa` si los `.udl` circularon. Pendiente de Sistemas de ITT.

## Copia en el repositorio (rama `datos-erp`, desde el 26-11-2026)

Pedido de Matías: tener la base de ITT y de Taval accesible desde cualquier lado y que el repositorio se actualice cada vez que se corre `ACTUALIZAR.bat`. La copia sube por la API de GitHub (blobs → tree → commit sin padre → ref con `force`), así que la PC no necesita git; el freno de repositorio público mira `GET /repos/{repo}` antes de subir. Primera subida exitosa: 26-11-2026 14:22, desde la PC TAVAL60 (usuario ralvarez).

- **Dónde:** rama `datos-erp` del repositorio preferido `ricardoalvarezu2-cyber/cotizador-itt-2.0` (`$REPO`), separada de `main`. **El repositorio es público y los datos quedan visibles para cualquiera: decisión de Matías del 26-11-2026**, advertido del riesgo (precios de compra, proveedores, clientes y ventas de ITT y Taval). El script no muestra aviso (pedido de Matías). Con `$PERMITIR_PUBLICO = $false` vuelve a frenar si el repositorio es público. Cada subida es un commit nuevo sin padre que reemplaza la rama entera. Siempre queda solo la última lectura (una sola versión vigente) y el repositorio no crece con cada corrida. No hay que pasarla a `main`.
- **Qué sube:**
  - `LEEME.md` con la fecha de lectura, los períodos, la PC, los errores y las filas por archivo.
  - Por empresa (`ITT/`, `TAVAL/`): `solicitudes.tsv`, `ordenes_compra.tsv`, `remitos.tsv`, `precios.tsv`, `ventas_nv.tsv` y `formulas.tsv`. Son TSV en UTF-8, con encabezado y las mismas columnas de abajo.
  - `Cruce SC-OC (sistema).html`, la página con datos, para bajarla y abrirla en cualquier PC.
- **Si hubo errores de lectura** pregunta "¿Subir igual?" (s/n), para no pisar una copia buena con una incompleta. Si la subida falla, se abre la copia local y el error se muestra en la ventana.
- **Archivos de más de 90 MB** no se suben (GitHub no acepta más de 100 MB); avisa en la ventana.
- **Token (una sola vez):** en GitHub, Settings → Developer settings → Personal access tokens → Fine-grained tokens → Generate new token. Se crea **desde la cuenta `ricardoalvarezu2-cyber`**, con Resource owner `ricardoalvarezu2-cyber` y Repository access solo `cotizador-itt-2.0`. Permissions → Repository permissions → **Contents: Read and write**. Se copia el token en un archivo `github_token.txt` en la carpeta del `.bat`. Cuando vence, se genera otro y se reemplaza el archivo.
- **Apagarlo:** `$SUBIR_REPO = $false` en los ajustes.
- **Leerla desde una sesión de Claude** (sin cambiar de rama):

  ```bash
  git fetch origin datos-erp
  git show FETCH_HEAD:LEEME.md
  git show FETCH_HEAD:ITT/precios.tsv | head
  ```

  Para trabajar con los archivos: `git worktree add ../datos-erp FETCH_HEAD`.

## Página en la web (GitHub Pages) — la versión de trabajo

- **Link:** https://ricardoalvarezu2-cyber.github.io/cotizador-itt-2.0/ (Matías, 26-11-2026). Se abre desde cualquier navegador sin iniciar sesión, porque es pública como el repositorio. **Siempre se trabaja ahí, con todas las mejoras.**
- **Flujo de `ACTUALIZAR.bat`:**
  1. Baja la última `plantilla.html` de `main` (raw.githubusercontent); si no puede, usa la local.
  2. Lee las bases.
  3. Sube todo a la rama `datos-erp`.
  4. Espera a que GitHub Pages publique (hasta 4 minutos, mirando que `index.html` tenga el sello nuevo).
  5. **Abre la página web.** La copia local `Cruce SC-OC (sistema).html` solo se abre si no se pudo subir.
- **Cómo está armada la rama `datos-erp`:**
  - `index.html` = plantilla + `<script src="datos.js?v=<sello>">`. El sello evita que el navegador muestre datos viejos.
  - `datos.js` = `window.DATOS_ERP = {...}`.
  - Además: `.nojekyll`, los TSV y la página completa.
- **Cambios en la planilla (los hace Claude):** se editan en `herramientas/erp/plantilla.html`, se suben a `main` en los dos repositorios y se corre `python herramientas/erp/actualizar_pagina.py`. Ese script rearma `index.html` en `datos-erp` con la plantilla nueva, sin tocar los datos, y la web queda al día en 1 o 2 minutos sin correr el `.bat`. Las corridas siguientes del `.bat` bajan esa misma plantilla, así que no la pisan.
- **Cambios en `cruce_erp.ps1` o `ACTUALIZAR.bat`** (qué se lee de la base o cómo se sube) **no llegan solos**: hay que volver a extraer el zip (`herramientas/erp/zip/`) en la carpeta de la PC. No se auto-actualizan a propósito, porque correrían en la PC código bajado de Internet.
- **Configuración de GitHub Pages (una vez):** Settings → Pages → Source: *Deploy from a branch*, Branch `datos-erp`, `/ (root)`.
- El artefacto de claude.ai publicado antes (https://claude.ai/artifact/1G1y9kwhCudwVhq6TBkgEW) quedó viejo y no se usa.

## Seguimiento de NV (01-12-2026)

- **Página:** https://claude.ai/artifact/8fDmPLRJ4DkhvCTQWe1w2L, fuente en `seguimiento/pagina.html`. Es privada. Es un artefacto a pedido de Matías, porque necesita la base de la página y el chat con su suscripción de Claude; la planilla de GitHub Pages sigue igual.
  - **Monitoreo:** filtros de selección múltiple (empresa, vendedor, cliente, entrega) y casilla «Seguir» por NV. Se guarda en la base de la página: `seguimiento/config` → `{nvs: ["ITT|471", ...]}`.
  - **Informes:** colección `informes/<AAAA-MM-DD>`.
  - **Chat:** capacidad `sample`, con herramientas que consultan los datos (buscar_nv, detalle_nv, buscar_compras, precio_articulo, ventas_agrupadas, informes_recientes).
  - **Datos:** `erp.json`, archivo publicado junto a la página (lo arma `seguimiento.py json`).
- **Informe y configuración (Matías, 01-12-2026):**
  - **Informe por NV:** cada NV abre con una introducción corta (vendedor, fecha, OC del cliente, equipos, entrega, facturación, importe) y después muestra solo sus cambios. Las NV con más cambios van primero y las demás dicen «Sin cambios».
  - **En la página:** buscador de texto, descarga en Excel (capacidad `downloads`, SheetJS desde cdnjs) y botón para copiar el texto.
  - **Pestaña Configuración** (`seguimiento/config`):
    - `dejar_completadas`: deja de seguir las NV completadas, es decir, con todo entregado y facturado.
    - `envio` = {activo, mails, dias, hora, cron}: los días y la hora son los del informe. Al guardar, la página cambia el horario de la tarea con `update_trigger` (capacidad `mcp`, Claude Code Remote); si no puede, lo aplica la tarea en su próxima corrida.
  - **Voz (01-12-2026):** botón «Escuchar» para el informe y para cada respuesta del chat (capacidad `tts`; corta el texto en partes de hasta 1.900 caracteres), y micrófono «Dictar» en el chat (capacidad `dictation`). Funcionan en Chrome y en la app de escritorio; en Safari y en el celular pueden no estar disponibles y los botones no aparecen.
  - **Pantalla de cada NV (`#nv-EMP-NUM`, 01-12-2026):** se abre con un clic en la fila o en el número de NV. Muestra:
    - los datos generales y cifras;
    - los renglones con sus remitos y facturas;
    - los materiales de la fórmula (MP), con lo necesario (cantidad por unidad × cantidad vendida) contra lo que está en SC, en OC y recibido en las compras vinculadas;
    - las OC y SC vinculadas;
    - el historial de cambios de los informes.
    
    Tiene los botones Seguir y «Preguntarle a Claude». «Sin compra vinculada» no quiere decir que el material falte: puede salir de stock o de una compra de hace más de 12 meses.
  - **Recuerda cada pantalla (01-12-2026):** filtros, búsqueda, «solo las que sigo», NV desplegadas, informe elegido y su búsqueda, conversación del chat (últimos 20 mensajes) y la pestaña donde estabas. Se guarda en la base de la página (`seguimiento/vista`, sirve desde cualquier computadora) y en el navegador como respaldo.
  - **Mail:** lo manda la tarea con el conector de Gmail (`seguimiento.py mail` arma el texto y el HTML). **Pendiente:** agregar el conector de Gmail a la tarea en claude.ai; desde una sesión no se puede asignar.
- **Revisión del 01-12-2026 (tarde):**
  - **Las sesiones de la tarea programada no pueden subir al repositorio.** Por eso la foto del día anterior es el `erp.json` publicado junto a la página: `seguimiento.py informe --base erp_anterior.json [--previo informe_de_hoy.json]`.
  - **Siempre sale el informe del día**, con «Sin cambios» si no hay cambios y un aviso si no llegó una lectura nueva.
  - **Modos de corrida:** normal, manual («NO mandes el mail» → `mail` = «Corrida manual: sin envío») y prueba («MAIL DE PRUEBA»).
  - **Campo `mail` en cada informe:** «Enviado a … (HH:MM)», «No se envió: …» o «Envío desactivado».
  - **La página la edita Matías desde otra cuenta.** La tarea republica la versión publicada, nunca `seguimiento/pagina.html`, que puede estar vieja.
  - Detalle en `seguimiento/tarea_diaria.md`.
- **Historial:** `historial.py` guarda cada lectura en la rama `erp-historial` (`ultima/` y `cambios/<fecha>.json`, con altas, bajas y cambios campo por campo, sin IA). Lo que sale del período leído no cuenta como baja. Primera foto: 01-12-2026 09:01.
- **Vínculos de una NV:** `seguimiento.py` → `vinculos`; la página aplica las mismas reglas.
  - **Seguros:** centro de costo que empieza con «NV-» (en ITT es NV-OP, p. ej. 471-1218), «NV n» en el comentario, la OP de la NV en el comentario, o la OC que cita una SC vinculada.
  - **Posible:** material de la fórmula de la NV, comprado desde la fecha de la NV.
  - **Taval** no usa el centro de costo por NV, así que ahí casi todo el vínculo es por material.
- **Informe diario:** tarea programada `trig_01QFZoHWdLEWagE1gF5YfdPy` «Seguimiento de NV: informe diario», a las 08:27 (Buenos Aires), en una sesión nueva. Sigue `seguimiento/tarea_diaria.md`: historial → config de la página → `seguimiento.py informe` → resumen corto → `informes/<fecha>` → republica `erp.json`. El primer informe sale cuando haya dos lecturas para comparar.
- **Cambios en la página:** editar `seguimiento/pagina.html`, probarla localmente (servir la carpeta con `erp.json` y Playwright) y republicar con `url` y `files` {erp.json}. Sin `capabilities`, se conservan db y sample. Si cambian las reglas de vínculo, cambiar las dos copias (Python y página).

## Ajustes (arriba de `cruce_erp.ps1`)

- `$EMPRESAS`: las bases que se leen.
- `$MESES_ATRAS = 12`: meses de SC, OC y remitos.
- `$MESES_VENTAS = 24`: meses de pedidos de clientes (NV).
- `$FORMULAS = 'ITT2[5-9]-%'`: productos cuyas fórmulas se leen. También se leen las de todo artículo vendido en el período de ventas.

## Cómo pasan los datos

1. `Leer` corre cada consulta y la guarda como texto TSV: tabulador entre columnas y `\n` entre filas. Los tabuladores y saltos de los textos se cambian por espacio. Los números van con punto decimal y sin miles. Las fechas van como `yyyy-MM-dd`. NULL queda vacío.
2. Con todo eso se arma `window.DATOS_ERP = {fecha, desde, err, emp: [{nombre, sc, oc, rem, pr, vt, fl}, …]}`, que **reemplaza exactamente** `<script>/*DATOS_ERP*/</script>` de la plantilla. Si ese marcador cambia, la página queda sin datos y no avisa.
3. En la página, `Cruce.desdeERP` reparte cada bloque con `desdeERP1(bloque, empresa)`. Lee **por posición de columna**, así que el orden del `SELECT` y los índices `r[n]` del JS tienen que coincidir.

### Columnas de cada bloque (índice → campo en la página)

- **`sc`**, solicitudes (`SolicitudCompraCab/Det`, `Articulo`, `UnidadMedida`, `CentrosCostos`, `Usuarios`, `ConceptoOperacion`):
  - 0 N° SC (módulo 1.000.000) · 1 fecha · 2 comentario · 3 centro de costo
  - 4 baja (se descarta) · 5 final · 6 usuario que ingresó · 7 usuario que autorizó
  - 8 id del renglón · 9 código · 10 descripción (la del renglón si la usa, si no la del artículo) · 11 unidad
  - 12 cantidad pedida · 13 autorizada · 14 en OC según el sistema · 15 fecha límite · 16 rechazado · 17 concepto (sector)
- **`oc`**, órdenes de compra (`OrdenCompraCab/Det`, `Proveedor`, `Comprador`, `Usuarios`, `Moneda`, `CentrosCostos`):
  - 0 N° OC · 1 fecha · 2 código del proveedor · 3 proveedor · 4 comentario · 5 baja (se descarta)
  - 6 autorización técnica (usuario) · 7 fecha de autorización · 8 autorización de importe (usuario) · 9 total · 10 comprador
  - 11 id del renglón (une con los remitos) · 12 código · 13 descripción · 14 unidad · 15 cantidad · 16 recibido · 17 final
  - 18 entrega · 19 precio · 20 importe · 21 moneda · 22 centro de costo · 23 comentario del renglón
  - 24 cotización del renglón · 25 cotización de la cabecera
- **`rem`**, remitos de proveedor: 0 id del renglón de OC · 1 N° de remito · 2 fecha.
- **`pr`**, últimos 3 precios de cada artículo, sin límite de fecha, sin OC de baja y con cantidad e importe > 0:
  - 0 código · 1 fecha · 2 N° OC · 3 proveedor · 4 cantidad · 5 importe · 6 moneda
  - 7 cotización del renglón · 8 cotización de la cabecera · 9 descripción · 10 unidad · 11 orden (1 = el último)
- **`vt`**, pedidos de clientes o NV (`PedidoClteCab/Det`, `Cliente`):
  - 0 N° NV · 1 fecha · 2 cliente · 3 OC del cliente · 4 código · 5 descripción · 6 cantidad · 7 precio · 8 importe · 9 moneda
  - 10 cotización del renglón · 11 cotización de la cabecera · 12 entrega · 13 entregado
  - 14 tiene fórmula (1/0) · 15 leyenda · 16 N° de ítem
  - 17 vendedor (`Vendedor.NombreVendedor` por `PedidoClteCab.Regis_Ven`) · 18 id del renglón (`Regis_PedCliDet`), que une con los remitos y las facturas (01-12-2026).
- **`rcl`**, remitos a clientes (opcional): 0 id del renglón de NV · 1 N° de remito · 2 fecha (`RemitoClteDet`/`RemitoClteCab`).
- **`fcl`**, facturas a clientes (opcional): 0 id del renglón de NV · 1 comprobante (abreviatura y letra) · 2 número · 3 fecha. Sale de `ArticuloMovimientoDet` → `ClienteTransaccion`, por el renglón de NV o por el del remito. **Sin probar contra la base:** una factura que no mueve stock (servicios) puede no aparecer.
- **`es`**, estructura de la base (01-12-2026, opcional: si falla no frena la subida): `INFORMATION_SCHEMA` de todas las tablas, columnas 0 tabla · 1 columna · 2 tipo · 3 orden. Sube como `ITT/esquema.tsv` y `TAVAL/esquema.tsv` y sirve para escribir consultas nuevas sin adivinar nombres. No va a la página.
- **`fl`**, fórmulas (`FormulaArticuloCab/Det`, `ProduccionProcesos`; recursiva hasta 6 niveles, se toma la fórmula de número menor y la cantidad va por unidad del producto):
  - 0 código del producto · 1 descripción del producto · 2 nivel · 3 etapa · 4 código del componente · 5 descripción
  - 6 unidad · 7 cantidad por unidad · 8 `SE` (tiene fórmula propia) o `MP` · 9 proceso · 10 ruta de ids (`a/b/c`)

## Qué muestra la página

- **Artículos pedidos y Solicitudes:** cada renglón de SC se une con las OC que citan "SC nnnn" o "NV nnnn" en el comentario (`scsDe`, que también entiende "SC 2693, 94 y 95"). Primero busca el mismo código. Si no lo encuentra, toma las primeras 5 palabras iguales de la descripción y lo marca "Probable". Con datos del sistema, la cantidad en OC que registra la base manda aunque la OC no cite la SC.
- **Órdenes de compra:** recibido, remitos e importe en USD. Si la moneda no es dólar, divide por la cotización de la OC o por la de la OC más cercana en fecha.
- **Fórmulas vs SC-OC:** lo que falta pedir para cada fórmula. Con "Solo SC del mismo proyecto", solo cuenta las SC que nombran la NV de la fórmula, que sale de los 3 dígitos de `ITTaa-n-NNN`.
- **Equipos vendidos:** precio de venta contra costo de materiales por NV. El costo es el de la fórmula (`costoFormula`): si una pieza tiene precio de compra, se usa ese precio y no se abren sus partes; si no, se suman sus partes.
- **Cotizador:** el último costo de cada código con su variación contra el anterior. Se arma una cotización con margen % y se exporta a Excel interno o para el cliente. Las cotizaciones quedan en el `localStorage` de ese navegador (`cruceSCOC_cotizador_v1`).
- **Lista de materiales desde Excel** (Matías, 26-11-2026), en la pestaña Cotizador:
  - **"Descargar modelo de lista"** baja un Excel con la hoja `Lista` (columnas: Código o descripción, Cantidad, Unidad, Margen %, Observaciones; las tres últimas son opcionales) y la hoja `Instrucciones`.
  - **"Importar lista (Excel)"** suma una línea a la cotización por cada fila. También reconoce columnas separadas "Código" y "Descripción", o sin títulos (A = texto, B = cantidad).
  - **Cómo busca cada artículo** (`buscarArt` sobre el catálogo de últimos costos):
    1. Código exacto → **Por código** (verde).
    2. Descripción idéntica, sin mayúsculas ni acentos → **Por descripción** (verde). Si hay varios artículos iguales, toma el de compra más nueva.
    3. Todas las palabras y un solo candidato → **Parecida** (amarillo).
    4. El 60 % o más de las palabras, o varios igual de parecidos → **Revisar** (amarillo).
    5. Si no encuentra nada → **Sin precio** (rojo, línea manual).
    6. Si la fila no trae cantidad, pone 1 y la marca para revisar.
  - **Qué guarda en cada línea:** el texto pedido y el artículo tomado quedan en la fuente de la línea (se ven al pasar el mouse sobre "Coincidencia") y van al Excel interno. Un margen de Excel con formato % (0,25) se toma como 25.

- **Filtros de selección múltiple** (Matías, 01-12-2026): cada filtro de las pestañas abre una lista con casillas (con buscador si tiene más de 8 opciones, «Marcar visibles» y «Ninguno»); sin nada marcado es «Todos». El estado se guarda como lista en `st.f[vista].sN`.
- **Equipos vendidos, primera lectura con remitos y facturas (01-12-2026 09:01):** todos los renglones con vendedor. Taval: de 2.418 entregados, todos con remito y 2.235 con factura. ITT: de 119 entregados, 98 con remito y 76 con factura. **A revisar:** si los 43 de ITT sin factura están sin facturar o facturados sin movimiento de stock, que la consulta no ve.

## Diferencias con las reglas del cotizador del repositorio

Antes de usar estos datos en el cotizador hay que resolver estas diferencias:

1. **Dólar:** usa la cotización de la OC. El cotizador usa el promedio mensual BNA venta (`conocimiento/costos/dolar_mensual.csv`), salvo que el documento diga otro tipo de cambio. La cotización de la OC sería ese caso, pero hay que decidirlo.
2. **Precio de venta:** usa costo × (1 + margen %), sin los factores 1,35 / 1,40 ni los estados borrador → revisado → aprobado. El Excel "para el cliente" no dice "borrador, sin revisar".
3. **Formatos:** las fechas salen DD/MM/AAAA y no DD-MM-AAAA. Los números a la vista no siempre van como 1.234,56.
4. **IVA:** toma los importes de la OC como sin IVA. No está comprobado que `ImpoTotal_OrdCpDet` venga sin IVA en todos los casos.
5. **Cotización usada:** en `pr` manda la de la cabecera y en `vt` la del renglón. No está claro si es a propósito.

## Cómo modificarla sin romperla

- **Solo `SELECT`.** Nunca `INSERT`, `UPDATE`, `DELETE`, `EXEC` ni tablas temporales: el usuario es `sa`.
- **Columnas nuevas, siempre al final del `SELECT`**, para no correr los índices. Después se lee la nueva `r[n]` en `desdeERP1`.
- **Bloque nuevo:** sumarlo en `LeerEmpresa` (return), en la línea `$partes += …` del armado, en `$BLOQUES` (archivo y encabezados para el repositorio) y en `desdeERP1`/`desdeERP` de la página. Si se agrega una columna, sumar también su encabezado en `$BLOQUES`.
- **No tocar el marcador** `<script>/*DATOS_ERP*/</script>`.
- **Mantener CRLF y el BOM del `.ps1`.** Editar con Python leyendo y escribiendo bytes, o con Edit, y comprobar después con `file`.
- **Prueba acá, sin la base:** generar una copia de la plantilla con un `DATOS_ERP` de prueba (TSV inventado con las mismas columnas), abrirla con Playwright y comprobar que no hay errores en la consola y que las vistas cargan. El SQL nuevo solo se prueba en ITT: Matías corre `ACTUALIZAR.bat` y manda lo que muestra la ventana; el script lista los errores de cada lectura y sigue con las demás.

## Cómo se trabaja (reglas de Matías, 26-11-2026)

- **Todo pedido sobre cómo se ve la información o una función nueva de la planilla** se resuelve en `plantilla.html` y se publica en GitHub Pages con `actualizar_pagina.py`: no hace falta zip ni correr el `.bat`.
- **El zip solo cuando cambia qué se lee de la base o cómo se sube** (`.ps1` o `.bat`), avisándole antes a Matías. Se arma con `python herramientas/erp/armar_zip.py` y se le manda; lo extrae en `N:\` encima de lo anterior.
- **Repositorios:** el preferido es `ricardoalvarezu2-cyber/cotizador-itt-2.0`. `main` va igual a los dos (`git push origin main` y `git push ricardo main`, con el remoto `ricardo` agregado). `datos-erp` existe solo en el de Ricardo.
- **No usar artefactos de claude.ai** para esta planilla: Matías quiere la web en GitHub.

## Receta para Claude

1. **Leer los datos:** `git fetch <remoto de Ricardo> datos-erp`, y después `git show FETCH_HEAD:LEEME.md` y los TSV.
2. **Cambiar la planilla:**
   - Editar `plantilla.html`.
   - Probar con Playwright: servir `index.html` y `datos.js` sacados de `datos-erp` con un `http.server` y revisar que no haya errores en consola y que estén las pestañas.
   - Subir a `main` en los dos repositorios.
   - Correr `python herramientas/erp/actualizar_pagina.py`.
3. **Cambiar `.ps1`/`.bat`:**
   - Editar conservando BOM y CRLF, con Python leyendo y escribiendo bytes.
   - Revisar a mano, porque acá no hay PowerShell y no se pudo bajar.
   - Correr `armar_zip.py`, subir a `main` en los dos repositorios, mandar el zip y pedir que Matías lo corra y pase el texto de la ventana.

## Pendientes

- ~~Probar el flujo completo en la PC~~ Hecho: Matías confirmó el 26-11-2026 que funciona bien desde la PC (GitHub Pages activado).

- Usuario de solo lectura en SQL Server y cambio de la contraseña de `sa` (Sistemas de ITT).
- Decidir si el historial de precios (`pr`, o una exportación más larga) pasa al catálogo de materiales (`buscar_material.py`) como fuente con fecha, OC y proveedor, convertido con el dólar BNA mensual.
- Resolver las diferencias de arriba si la herramienta se va a usar para cotizar al cliente.

## SC y SCE (01-12-2026)
- Hay dos tipos de solicitud: **SC** (compras locales) y **SCE** (compras del exterior). Están en la misma tabla (`SolicitudCompraCab`) y se distinguen por el comprobante (`Regis_Com` → `Comprobante.Abreviatura` / `Descripcion`).
- `cruce_erp.ps1` agrega al final de `solicitudes.tsv` y de `ordenes_compra.tsv` las columnas `Tipo` y `Tipo_desc`. Hace falta extraer el zip nuevo en la PC de ITT.
- Se toma como SCE todo comprobante cuya abreviatura o descripción diga SCE, «exterior» o «importación». Las SCE se numeran aparte: su clave es «SCE n», y las OC que las citan tienen que decir «SCE n» en el comentario.
- Planilla web: filtro «Tipo de SC» en Artículos pedidos y Solicitudes, «Tipo de OC» en Órdenes, y el número sale como «SCE n». Seguimiento de NV: los cambios dicen «SCE nueva», etc.
- **Confirmado con la lectura del 01-12-2026:** en Taval, 133 renglones (58 solicitudes) son SCE, abreviatura «SCE», numeración aparte (694–751; las SC van por 16xxx). ITT no tiene SCE. Las OC de Taval son «OCp» (Orden de Compra) u «OCI» (Purchase Order, exterior). Pocas OC citan la SCE («SCE744»).
- **Error corregido el mismo día:** las SC de Taval tienen 5 dígitos y el reconocimiento de «SC n» en los comentarios de las OC solo aceptaba 4 dígitos que empiezan con 2 (ITT). 111 OC de Taval no se vinculaban con su SC. Ahora acepta los dos formatos (planilla, `seguimiento.py` y página del seguimiento).

## Comisiones (01-12-2026, pedido de Ricardo)
- Lecturas opcionales nuevas: `vendedores_comision.tsv` (Vendedor + VendedorComision + GrupoComision: porcentaje por vendedor y grupo de comisión, con asociados) y `comisiones_facturas.tsv` (ClienteTransaComiGrupo + ClienteTransaccion: comisión calculada en cada comprobante, desde la fecha de ventas). También van en `datos.js` (`vco`, `cfa`) para la página.
- En el sistema la comisión figura también en el nombre del vendedor («Ricardo Alvarez 1.5»). Ricardo dice que tiene tres usuarios: 0%, 0,5% y 1,5%. Pendiente: verificarlo contra la tabla con la primera lectura y armar la pestaña de seguimiento de comisiones.
- **Verificado con la lectura del 01-12-2026 14:23:** ITT «Ricardo Alvarez» (cód. 19) grupo «al 1.5%» pero comisión 0 → 0% (y ningún comprobante de ITT le calcula comisión). Taval «Ricardo Alvarez 0.5» (cód. 28) 0,5% y «Ricardo Alvarez 1.5» (cód. 20) 1,5%. En los comprobantes de Taval desde 12-2024: 5 al 0,5% (comisión 85,79) y 177 comprobantes al 1,5%: 168 facturas y 1 nota de débito suman 17.936,36 y 8 notas de crédito restan 631,37, neto 17.304,99 (dólares; también viene en pesos). **Las notas de crédito vienen con importe positivo: hay que restarlas según el comprobante (NC).**
- Cuidado: en ITT el grupo se llama «al 1.5%» y el porcentaje cargado es 0. Hay vendedores sin fila de comisión (sin grupo ni porcentaje).
- **Pestañas de la planilla (01-12-2026):**
  - «Comisiones por NV»: venta de la NV (US$ s/IVA) × % de la tabla del usuario = comisión total; facturado = renglones de la NV con factura; comisión facturada = la que calculó el sistema en los comprobantes de esa NV (una factura de varias NV se reparte según el importe de sus renglones); por facturar = total − facturada.
  - «Comisiones por factura»: cada comprobante con su NV, % aplicado vs % de la tabla (control), base y comisión en US$ y $, y un resumen por mes y usuario de lo filtrado. Las NC restan.
  - Las dos tienen selección múltiple de usuario (los tres de Ricardo: «Ricardo Alvarez», «Ricardo Alvarez 0.5», «Ricardo Alvarez 1.5»).
- **Pago de la comisión al vendedor: el sistema no lo registra.** Sí registra si el cliente pagó la factura (vista `00_zCliComisFactPagas1`, `FechaUltPago`, y `ClienteImputacion`): sin leer todavía.
- **Cobro de los comprobantes (01-12-2026):** lectura opcional `cobros_facturas.tsv` (por comprobante con comisión: total de sus vencimientos `ClienteVtoTransa` y lo imputado por recibos `ClienteImputacion.RegTraFC_ImpuCli`, en pesos y monedas 1 y 2, y fecha del último cobro). La planilla toma la mayor proporción cobrada entre pesos y monedas: ≥ 99% «Cobrada», > 1% «Cobro parcial». Comisión cobrada = comisión × proporción cobrada (las NC restan entera). Filtros «Cobro» y «Mes de cobro» para liquidar por cobro. Sin esa lectura, todo figura «Sin dato de cobro». Probado con cobros simulados; falta verificar con la primera lectura real.
- **Pestaña «Comisiones» en el artefacto Seguimiento de NV (01-12-2026)**, que es donde la quiere Ricardo: vistas «Por NV» y «Por factura», filtros de selección múltiple (Empresa, Usuario, Facturación/Comprobante, Cobro, Mes de NV/factura, Mes de cobro, Cliente), indicadores, resumen por mes y usuario, detalle con enlace a cada NV y Excel. Mismas reglas que la planilla. `seguimiento.py json` ahora incluye `vco`, `cfa` y `cob` en `erp.json`, así que la tarea diaria los actualiza sola.
