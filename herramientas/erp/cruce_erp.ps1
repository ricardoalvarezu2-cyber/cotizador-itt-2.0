# Cruce SC - OC - Fórmulas leyendo directo de la base ITTSA (SOLO LECTURA: únicamente SELECT).
# Necesita en la misma carpeta: el archivo .udl de conexión y plantilla.html
# Lee la base, sube todo al repositorio (rama datos-erp, publicada en GitHub Pages) y abre la pagina web.
# Si no puede subir, abre la copia local "Cruce SC-OC (sistema).html".

# ---------- Ajustes ----------
$EMPRESAS = @(                 # bases a leer: archivo de conexión .udl (en esta carpeta) y nombre de la base
  @{ nombre = 'ITT';   udl = 'ITTSA_ERP.udl'; base = 'ITTSA' },
  @{ nombre = 'TAVAL'; udl = 'Taval_ERP.udl'; base = 'Taval'; alt = 'ITTSA_ERP.udl' }   # alt: si no conecta, prueba la base Taval por el servidor de ITT
)
$MESES_ATRAS = 12           # cuántos meses hacia atrás leer solicitudes, órdenes y remitos
$FORMULAS    = 'ITT2[5-9]-%' # productos cuyas fórmulas se leen (códigos de proyecto ITT25..ITT29)
$MESES_VENTAS = 24          # cuántos meses hacia atrás leer pedidos de clientes (NV)
$SUBIR_REPO  = $true        # subir una copia de los datos al repositorio (rama datos-erp) después de abrir la planilla
$REPO        = 'ricardoalvarezu2-cyber/cotizador-itt-2.0'   # repositorio preferido (26-11-2026)
$RAMA_DATOS  = 'datos-erp'  # rama solo de datos: cada subida la reemplaza entera (no acumula historia)
$PERMITIR_PUBLICO = $true   # Matias, 26-11-2026: decide subir los datos aunque el repositorio sea publico. En $false, no sube si es publico.
$TOKEN_ARCH  = 'github_token.txt'   # token de GitHub en esta carpeta (no se sube; ver herramientas/erp/LEEME.md)
$PAGINA_URL  = 'https://ricardoalvarezu2-cyber.github.io/cotizador-itt-2.0/'   # pagina en GitHub Pages (rama datos-erp)
$PLANTILLA_URL = "https://raw.githubusercontent.com/$REPO/main/herramientas/erp/plantilla.html"   # se baja en cada corrida: los cambios de la planilla llegan solos
# ------------------------------

$ErrorActionPreference = 'Stop'
# ACTUALIZAR.bat lo corre como texto (sin la advertencia de seguridad de Windows) y pasa la carpeta en CRUCE_DIR
$carpeta = if ($env:CRUCE_DIR) { $env:CRUCE_DIR.TrimEnd('\') } elseif ($PSCommandPath) { Split-Path -Parent $PSCommandPath } else { (Get-Location).Path }
$plantilla = Join-Path $carpeta 'plantilla.html'
# Modo automatico (tarea programada de Windows: ACTUALIZAR.bat /auto): no pregunta nada, no abre el navegador y deja todo en actualizar.log
$AUTO = ($env:CRUCE_AUTO -eq '1')
if ($AUTO) { try { Start-Transcript -Path (Join-Path $carpeta 'actualizar.log') -Append | Out-Null } catch {} ; Write-Host ("=== Corrida automatica " + (Get-Date).ToString('dd-MM-yyyy HH:mm') + " ===") }
$salida = Join-Path $carpeta 'Cruce SC-OC (sistema).html'
# Bajar la ultima plantilla del repositorio (los cambios que se hacen en la planilla llegan solos). Si no hay Internet, usa la local.
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
try {
  $wc = New-Object System.Net.WebClient
  $nueva = [System.Text.Encoding]::UTF8.GetString($wc.DownloadData($PLANTILLA_URL + '?t=' + (Get-Date).Ticks))
  if ($nueva -and $nueva.Contains('<script>/*DATOS_ERP*/</script>')) {
    [System.IO.File]::WriteAllText($plantilla, $nueva, (New-Object System.Text.UTF8Encoding($false)))
    Write-Host "Plantilla actualizada desde el repositorio." -ForegroundColor Green
  } else { Write-Host "La plantilla del repositorio no es valida: uso la local." -ForegroundColor Yellow }
} catch { Write-Host ("No pude bajar la plantilla del repositorio (uso la local): " + $_.Exception.Message) -ForegroundColor Yellow }
if (-not (Test-Path $plantilla)) { Write-Host "Falta plantilla.html en $carpeta" -ForegroundColor Red; if (-not $AUTO) { Read-Host "Enter para salir" } else { try { Stop-Transcript | Out-Null } catch {} }; exit }
Add-Type -AssemblyName System.Web
$inv = [System.Globalization.CultureInfo]::InvariantCulture
$desde = (Get-Date).AddMonths(-$MESES_ATRAS)
$desdeSQL = $desde.ToString('yyyyMMdd')
$desdeVentasSQL = (Get-Date).AddMonths(-$MESES_VENTAS).ToString('yyyyMMdd')
$errores = @()
$avisos = @()   # lecturas opcionales que fallaron: se informan pero no frenan la subida

$BLOQUES = [ordered]@{
  sc  = @{ arch = 'solicitudes.tsv';    enc = 'N_SC','Fecha','Comentario','Centro_costo','Baja','Final','Usuario_ingreso','Usuario_autorizo','Id_renglon','Codigo','Descripcion','Unidad','Cant_pedida','Cant_autorizada','Cant_en_OC','Fecha_limite','Rechazado','Concepto','Tipo','Tipo_desc' }
  oc  = @{ arch = 'ordenes_compra.tsv'; enc = 'N_OC','Fecha','Cod_proveedor','Proveedor','Comentario','Baja','Aut_tecnica','Fecha_aut','Aut_importe','Total','Comprador','Id_renglon','Codigo','Descripcion','Unidad','Cantidad','Recibido','Final','Entrega','Precio','Importe','Moneda','Centro_costo','Comentario_renglon','Cotiz_renglon','Cotiz_cabecera','Tipo','Tipo_desc' }
  rem = @{ arch = 'remitos.tsv';        enc = 'Id_renglon_OC','N_remito','Fecha' }
  pr  = @{ arch = 'precios.tsv';        enc = 'Codigo','Fecha','N_OC','Proveedor','Cantidad','Importe','Moneda','Cotiz_renglon','Cotiz_cabecera','Descripcion','Unidad','Orden' }
  vt  = @{ arch = 'ventas_nv.tsv';      enc = 'N_NV','Fecha','Cliente','OC_cliente','Codigo','Descripcion','Cantidad','Precio','Importe','Moneda','Cotiz_renglon','Cotiz_cabecera','Entrega','Entregado','Tiene_formula','Leyenda','Item','Vendedor','Id_renglon' }
  rcl = @{ arch = 'remitos_clientes.tsv';  enc = 'Id_renglon_NV','N_remito','Fecha' }
  fcl = @{ arch = 'facturas_clientes.tsv'; enc = 'Id_renglon_NV','Comprobante','Numero','Fecha' }
  vco = @{ arch = 'vendedores_comision.tsv'; enc = 'Cod_vendedor','Vendedor','Activo','Grupo_comision','Comision_vta','Asociado1','Comision_aso1','Asociado2','Comision_aso2' }
  cfa = @{ arch = 'comisiones_facturas.tsv'; enc = 'Id_comprobante','Fecha','Comprobante','Numero','Cod_cliente','Cliente','Vendedor','Grupo_comision','Base','Base_pesos','Comision','Comision_pesos','Moneda_oper','Cotizacion' }
  cob = @{ arch = 'cobros_facturas.tsv'; enc = 'Id_comprobante','Total_pesos','Total_mda1','Total_mda2','Cobrado_pesos','Cobrado_mda1','Cobrado_mda2','Ultimo_cobro' }
  es  = @{ arch = 'esquema.tsv';        enc = 'Tabla','Columna','Tipo','Orden' }
  fl  = @{ arch = 'formulas.tsv';       enc = 'Producto','Desc_producto','Nivel','Etapa','Componente','Desc_componente','Unidad','Cant_por_unidad','Tipo_SE_MP','Proceso','Ruta' }
}

# Sube los archivos a la rama $RAMA_DATOS con un solo commit nuevo (sin padre) que reemplaza al anterior.
# Usa la API de GitHub, así que no hace falta tener git instalado.
function SubirRepo($archivos, $mensaje) {
  $rutaTok = Join-Path $carpeta $TOKEN_ARCH
  if (-not (Test-Path $rutaTok)) {
    # Bloc de notas suele guardarlo como github_token.txt.txt
    $otro = Get-ChildItem -LiteralPath $carpeta -Filter 'github_token*' -File -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($otro) { $rutaTok = $otro.FullName }
    elseif ($AUTO) { throw ("falta el archivo " + $TOKEN_ARCH + ": correr ACTUALIZAR.bat a mano una vez para cargar el token") }
    else {
      Write-Host ""
      Write-Host "Falta el token de GitHub (se pide una sola vez; ver LEEME.txt para crearlo)." -ForegroundColor Yellow
      $nuevo = (Read-Host "Pega el token (empieza con github_pat_) y Enter, o solo Enter para no subir") -replace '\s', ''
      if (-not $nuevo) { throw "no se cargo el token: no se subio la copia" }
      [System.IO.File]::WriteAllText($rutaTok, $nuevo, (New-Object System.Text.UTF8Encoding($false)))
      Write-Host ("  Token guardado en " + $rutaTok) -ForegroundColor Green
    }
  }
  $tok = ((Get-Content -LiteralPath $rutaTok -Raw) -replace '\s', '')
  if ($tok -notmatch '^(github_pat_|ghp_)') { throw ("el archivo " + (Split-Path -Leaf $rutaTok) + " no tiene un token de GitHub (tiene que empezar con github_pat_)") }
  [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
  $h = @{ Authorization = "Bearer $tok"; Accept = 'application/vnd.github+json'; 'X-GitHub-Api-Version' = '2022-11-28'; 'User-Agent' = 'cruce-erp-itt' }
  $api = "https://api.github.com/repos/$REPO/git"
  # Freno: los datos de compras y ventas nunca van a un repositorio publico.
  try { $info = Invoke-RestMethod -Uri "https://api.github.com/repos/$REPO" -Headers $h -TimeoutSec 60 }
  catch { throw ("no pude entrar al repositorio " + $REPO + " (revisar que el token sea de esa cuenta y tenga acceso a ese repositorio): " + $_.Exception.Message) }
  if (-not $info.private -and -not $PERMITIR_PUBLICO) { throw ("el repositorio " + $REPO + " es PUBLICO: no se suben los datos. Pasarlo a privado en GitHub (Settings > General > Danger Zone > Change visibility) y volver a correr.") }
  $post = {
    param($url, $json, $metodo)
    if (-not $metodo) { $metodo = 'Post' }
    Invoke-RestMethod -Uri $url -Method $metodo -Headers $h -ContentType 'application/json; charset=utf-8' -Body ([System.Text.Encoding]::UTF8.GetBytes($json)) -TimeoutSec 900
  }
  $arbol = @()
  foreach ($k in $archivos.Keys) {
    $bytes = $archivos[$k]
    Write-Host ("  Subiendo " + $k + " (" + [math]::Round($bytes.Length / 1MB, 1) + " MB)...")
    if ($bytes.Length -gt 90MB) { Write-Host "    Muy grande para GitHub, no se sube" -ForegroundColor Yellow; continue }
    $b = & $post "$api/blobs" ('{"encoding":"base64","content":"' + [Convert]::ToBase64String($bytes) + '"}')
    $arbol += @{ path = $k; mode = '100644'; type = 'blob'; sha = $b.sha }
  }
  $t = & $post "$api/trees" (ConvertTo-Json @{ tree = $arbol } -Depth 5 -Compress)
  $c = & $post "$api/commits" (ConvertTo-Json @{ message = $mensaje; tree = $t.sha; parents = @() } -Compress)
  $existe = $true
  try { [void](Invoke-RestMethod -Uri "$api/ref/heads/$RAMA_DATOS" -Headers $h -TimeoutSec 60) } catch { $existe = $false }
  if ($existe) { [void](& $post "$api/refs/heads/$RAMA_DATOS" (ConvertTo-Json @{ sha = $c.sha; force = $true } -Compress) 'Patch') }
  else { [void](& $post "$api/refs" (ConvertTo-Json @{ ref = "refs/heads/$RAMA_DATOS"; sha = $c.sha } -Compress)) }
}

function Leer($nombre, $sql, $opcional = $false) {
  Write-Host ("  " + $script:empActual + ": leyendo " + $nombre + "...") -NoNewline
  $sb = New-Object System.Text.StringBuilder
  try {
    $cmd = $script:cn.CreateCommand(); $cmd.CommandText = $sql; $cmd.CommandTimeout = 300
    $rd = $cmd.ExecuteReader(); $n = 0
    while ($rd.Read()) {
      $vals = New-Object string[] $rd.FieldCount
      for ($i = 0; $i -lt $rd.FieldCount; $i++) {
        $v = $rd.GetValue($i)
        if ($v -is [DBNull]) { $s = '' }
        elseif ($v -is [decimal] -or $v -is [double] -or $v -is [single]) { $s = ([decimal]$v).ToString('0.######', $inv) }
        elseif ($v -is [datetime]) { $s = $v.ToString('yyyy-MM-dd') }
        else { $s = ([string]$v) -replace "[`t`r`n]+", ' ' }
        $vals[$i] = $s.Trim()
      }
      [void]$sb.Append(($vals -join "`t")).Append("`n"); $n++
    }
    $rd.Close()
    Write-Host (" " + $n + " filas") -ForegroundColor Green
  } catch {
    Write-Host " ERROR" -ForegroundColor Red
    Write-Host ("    " + $_.Exception.Message) -ForegroundColor Red
    if ($opcional) { $script:avisos += ($script:empActual + ' - ' + $nombre + ': ' + $_.Exception.Message) }
    else { $script:errores += ($script:empActual + ' - ' + $nombre + ': ' + $_.Exception.Message) }
  }
  return $sb.ToString()
}

function LeerEmpresa($emp) {
  Write-Host ""
  Write-Host ("=== " + $emp.nombre + " (base " + $emp.base + ") ===") -ForegroundColor Cyan
  $opciones = @($emp.udl); if ($emp.alt) { $opciones += $emp.alt }
  $conectado = $false; $ultimoError = ''
  foreach ($arch in $opciones) {
    $ruta = Join-Path $carpeta $arch
    if (-not (Test-Path $ruta)) { $ultimoError = 'falta el archivo ' + $arch; continue }
    try {
      Write-Host ("  Conectando con " + $arch + "...")
      $script:cn = New-Object System.Data.OleDb.OleDbConnection("File Name=$ruta")
      $script:cn.Open()
      $u = $script:cn.CreateCommand(); $u.CommandText = "USE [" + $emp.base + "]"; [void]$u.ExecuteNonQuery()
      $conectado = $true; Write-Host ("  Conectado (" + $arch + ")") -ForegroundColor Green; break
    } catch {
      $ultimoError = $_.Exception.Message
      Write-Host ("  No conecto con " + $arch + ": " + $ultimoError) -ForegroundColor Yellow
    }
  }
  if (-not $conectado) {
    Write-Host ("  No pude conectar a " + $emp.nombre) -ForegroundColor Red
    $script:errores += ($emp.nombre + ': no pude conectar (' + $ultimoError + ')'); return $null
  }
  $script:empActual = $emp.nombre
  $sc = Leer 'solicitudes de compra' @"
SELECT CAST(c.Numero_SoliCab AS bigint) % 1000000, c.Fecha_SoliCab, c.Comentario_SoliCab, cc.DescrCtroCosto,
 c.Baja_SoliCab, c.Final_SoliCab, ui.Usuario, ua.Usuario,
 d.Regis_SoliDet, a.CodInternoArti,
 CASE WHEN d.UsoDescri_SoliDet = 0 OR d.DescripcionArti_SoliDet IS NULL OR d.DescripcionArti_SoliDet = '' THEN a.DescripcionArti ELSE d.DescripcionArti_SoliDet END,
 um.DescrUniMed, d.CantSoli1_SoliDet, d.CantAuto1_SoliDet, d.CantOCpra1_SoliDet, d.FechaLimite_SoliDet, d.Rechazado_SoliDet, co.DescrConceOpe, cpb.Abreviatura, cpb.Descripcion
FROM SolicitudCompraDet d
JOIN SolicitudCompraCab c ON c.Regis_SoliCab = d.Regis_SoliCab
LEFT JOIN Articulo a ON a.Regis_Arti = d.Regis_Arti
LEFT JOIN UnidadMedida um ON um.Regis_UniMed = a.Regis_UniMedPri
LEFT JOIN CentrosCostos cc ON cc.Regis_CCo = c.Regis_CCo
LEFT JOIN Usuarios ui ON ui.Regis_Usu = c.Regis_UsuIng
LEFT JOIN Usuarios ua ON ua.Regis_Usu = c.Regis_UsuAuto
LEFT JOIN ConceptoOperacion co ON co.Regis_ConceOpe = d.Regis_ConceOpe
LEFT JOIN Comprobante cpb ON cpb.Regis_Com = c.Regis_Com  -- SC o SCE (compras del exterior), 01-12-2026
WHERE c.Fecha_SoliCab >= '$desdeSQL'
ORDER BY c.Numero_SoliCab, d.Regis_SoliDet
"@

  $oc = Leer 'ordenes de compra' @"
SELECT o.Numero_OrdCpCab, o.Fecha_OrdCpCab, p.CodigoProve, p.RazonSocialProve, o.Comentario_OrdCpCab, o.Baja_OrdCpCab,
 ut.Usuario, o.FecAut_OrdCpCab, um2.Usuario, o.Total_OrdCpCab, cp.NombreCprador,
 d.Regis_OrdCpDet, a.CodInternoArti,
 CASE WHEN d.UsoDescri_OrdCpDet = 0 OR d.DescripcionArti_OrdCpDet IS NULL OR d.DescripcionArti_OrdCpDet = '' THEN a.DescripcionArti ELSE d.DescripcionArti_OrdCpDet END,
 um.DescrUniMed, d.Cant1_OrdCpDet, d.CanRec1_OrdCpDet, d.Final_OrdCpDet, d.FechaEntrega_OrdCpDet, d.PrFinal_OrdCpDet, d.ImpoTotal_OrdCpDet,
 m.Descr_Mda, cc.DescrCtroCosto, d.Comentario_OrdCpDet, d.Cotizacion_OrdCpDet, o.CotizMda1_OrdCpCab, cpb.Abreviatura, cpb.Descripcion
FROM OrdenCompraDet d
JOIN OrdenCompraCab o ON o.Regis_OrdCpCab = d.Regis_OrdCpCab
LEFT JOIN Proveedor p ON p.Regis_Prove = o.Regis_Prove
LEFT JOIN Comprador cp ON cp.Regis_Cprador = o.Regis_Cprador
LEFT JOIN Usuarios ut ON ut.Regis_Usu = o.RegUsuAut_OrdCpCab
LEFT JOIN Usuarios um2 ON um2.Regis_Usu = o.RegUsuAutImp_OrdCpCab
LEFT JOIN Articulo a ON a.Regis_Arti = d.Regis_Arti
LEFT JOIN UnidadMedida um ON um.Regis_UniMed = a.Regis_UniMedPri
LEFT JOIN Moneda m ON m.Regis_Mda = d.Regis_Mda
LEFT JOIN CentrosCostos cc ON cc.Regis_CCo = d.Regis_CCo
LEFT JOIN Comprobante cpb ON cpb.Regis_Com = o.Regis_Com  -- tipo de OC (local o exterior)
WHERE o.Fecha_OrdCpCab >= '$desdeSQL'
ORDER BY o.Numero_OrdCpCab, d.Regis_OrdCpDet
"@

  $rem = Leer 'remitos de proveedor' @"
SELECT d.Regis_OrdCpDet, CAST(c.NroComprob_RtoProveCab AS bigint), c.Fecha_RtoProveCab
FROM RemitoProveDet d JOIN RemitoProveCab c ON c.Regis_RtoProveCab = d.Regis_RtoProveCab
WHERE d.Regis_OrdCpDet IS NOT NULL AND c.Fecha_RtoProveCab >= '$desdeSQL'
"@

  $pr = Leer 'ultimos precios de cada articulo' @"
SELECT a.CodInternoArti, u.Fecha_OrdCpCab, u.Numero_OrdCpCab, p.RazonSocialProve, u.Cant1_OrdCpDet, u.ImpoTotal_OrdCpDet, m.Descr_Mda, u.Cotizacion_OrdCpDet, u.CotizMda1_OrdCpCab,
       a.DescripcionArti, um.DescrUniMed, u.n
FROM (
  SELECT d.Regis_Arti, o.Fecha_OrdCpCab, o.Numero_OrdCpCab, o.Regis_Prove, d.Cant1_OrdCpDet, d.ImpoTotal_OrdCpDet, d.Regis_Mda, d.Cotizacion_OrdCpDet, o.CotizMda1_OrdCpCab,
         ROW_NUMBER() OVER (PARTITION BY d.Regis_Arti ORDER BY o.Fecha_OrdCpCab DESC, d.Regis_OrdCpDet DESC) AS n
  FROM OrdenCompraDet d JOIN OrdenCompraCab o ON o.Regis_OrdCpCab = d.Regis_OrdCpCab
  WHERE o.Baja_OrdCpCab = 0 AND d.Cant1_OrdCpDet > 0 AND d.ImpoTotal_OrdCpDet > 0
) u
JOIN Articulo a ON a.Regis_Arti = u.Regis_Arti
LEFT JOIN UnidadMedida um ON um.Regis_UniMed = a.Regis_UniMedPri
LEFT JOIN Proveedor p ON p.Regis_Prove = u.Regis_Prove
LEFT JOIN Moneda m ON m.Regis_Mda = u.Regis_Mda
WHERE u.n <= 3
"@

  $vt = Leer 'pedidos de clientes (NV)' @"
SELECT CAST(c.Numero_PedCliCab AS bigint), c.Fecha_PedCliCab, cl.RazonSocialCli, c.OrdCpra_PedCliCab, a.CodInternoArti,
 CASE WHEN d.UsoDescri_PedCliDet = 0 OR d.Descripcion_PedCliDet IS NULL OR d.Descripcion_PedCliDet = '' THEN a.DescripcionArti ELSE d.Descripcion_PedCliDet END,
 d.CanPed1_PedCliDet, d.Precio_PedCliDet, d.Importe_PedCliDet, m.Descr_Mda, d.Cotiz_Mda, c.CotizMda1_PedCliCab, d.FecEntrega_PedCliDet, d.CanEnt1_PedCliDet,
 CASE WHEN EXISTS (SELECT 1 FROM FormulaArticuloCab z WHERE z.Regis_Arti = d.Regis_Arti) THEN 1 ELSE 0 END, c.Leye1_PedCliCab, d.NumeroItem_PedCliDet,
 ve.NombreVendedor, d.Regis_PedCliDet
FROM PedidoClteDet d
JOIN PedidoClteCab c ON c.Regis_PedCliCab = d.Regis_PedCliCab
LEFT JOIN Vendedor ve ON ve.Regis_Ven = c.Regis_Ven
LEFT JOIN Articulo a ON a.Regis_Arti = d.Regis_Arti
LEFT JOIN Cliente cl ON cl.Regis_Cli = c.Regis_Cli
LEFT JOIN Moneda m ON m.Regis_Mda = d.Regis_Mda
WHERE c.Fecha_PedCliCab >= '$desdeVentasSQL'
ORDER BY c.Numero_PedCliCab, d.Regis_PedCliDet
"@

  $fl = Leer 'formulas de proyectos y equipos vendidos' @"
WITH F AS (
  SELECT fc.Regis_ForArtiC, fc.Regis_Arti, CASE WHEN fc.Cantidad1_ForArtiC > 0 THEN fc.Cantidad1_ForArtiC ELSE 1 END AS base
  FROM FormulaArticuloCab fc
  WHERE fc.NroFormula_ForArtiC = (SELECT MIN(x.NroFormula_ForArtiC) FROM FormulaArticuloCab x WHERE x.Regis_Arti = fc.Regis_Arti)
), X AS (
  SELECT f.Regis_Arti AS raiz, 1 AS nivel, CAST(d.Etapa_ForArtiD AS varchar(10)) AS etapa, d.Regis_Arti AS comp,
         CAST(d.Cantidad1_ForArtiD / f.base AS decimal(18,6)) AS cant, d.Regis_ProdPro AS prpro,
         CAST(CAST(d.Regis_ForArtiD AS varchar(12)) AS varchar(300)) AS ruta
  FROM F f JOIN FormulaArticuloDet d ON d.Regis_ForArtiC = f.Regis_ForArtiC
  JOIN Articulo ar ON ar.Regis_Arti = f.Regis_Arti
  WHERE ar.CodInternoArti LIKE '$FORMULAS'
     OR f.Regis_Arti IN (SELECT pd.Regis_Arti FROM PedidoClteDet pd JOIN PedidoClteCab pc ON pc.Regis_PedCliCab = pd.Regis_PedCliCab WHERE pc.Fecha_PedCliCab >= '$desdeVentasSQL')
  UNION ALL
  SELECT x.raiz, x.nivel + 1, x.etapa, d.Regis_Arti, CAST(x.cant * d.Cantidad1_ForArtiD / f.base AS decimal(18,6)), d.Regis_ProdPro,
         CAST(x.ruta + '/' + CAST(d.Regis_ForArtiD AS varchar(12)) AS varchar(300))
  FROM X x JOIN F f ON f.Regis_Arti = x.comp JOIN FormulaArticuloDet d ON d.Regis_ForArtiC = f.Regis_ForArtiC
  WHERE x.nivel < 6
)
SELECT r.CodInternoArti, r.DescripcionArti, X.nivel, X.etapa, a.CodInternoArti, a.DescripcionArti, um.DescrUniMed, X.cant,
  CASE WHEN EXISTS (SELECT 1 FROM FormulaArticuloCab z WHERE z.Regis_Arti = X.comp) THEN 'SE' ELSE 'MP' END,
  pp.AbrevProdPro, X.ruta
FROM X
JOIN Articulo r ON r.Regis_Arti = X.raiz
JOIN Articulo a ON a.Regis_Arti = X.comp
LEFT JOIN UnidadMedida um ON um.Regis_UniMed = a.Regis_UniMedPri
LEFT JOIN ProduccionProcesos pp ON pp.Regis_ProdPro = X.prpro
ORDER BY r.CodInternoArti, X.etapa, X.nivel
OPTION (MAXRECURSION 10)
"@

  # Remitos y facturas a clientes de cada renglon de NV (opcionales: si fallan no frenan la subida). Tablas confirmadas en esquema.tsv (01-12-2026).
  $qRc = @"
SELECT rd.Regis_PedCliDet, CAST(rc.NroComprob_RtoCliCab AS bigint), rc.Fecha_RtoCliCab
FROM RemitoClteDet rd JOIN RemitoClteCab rc ON rc.Regis_RtoCliCab = rd.Regis_RtoCliCab
WHERE rd.Regis_PedCliDet IS NOT NULL AND rc.Fecha_RtoCliCab >= '$desdeVentasSQL'
"@
  $rcl = Leer 'remitos a clientes' $qRc $true
  $qFc = @"
SELECT DISTINCT COALESCE(m.Regis_PedCliDet, rd.Regis_PedCliDet),
 LTRIM(ISNULL(co.Abreviatura, '') + ' ' + ISNULL(co.Letra, '')), CAST(ct.NroComprob_CliTra AS bigint), ct.Fecha_CliTra
FROM ArticuloMovimientoDet m
JOIN ClienteTransaccion ct ON ct.Regis_CliTra = m.Regis_CliTra
LEFT JOIN RemitoClteDet rd ON rd.Regis_RtoCliDet = m.Regis_RtoCliDet
LEFT JOIN Comprobante co ON co.Regis_Com = ct.Regis_Com
WHERE COALESCE(m.Regis_PedCliDet, rd.Regis_PedCliDet) IS NOT NULL AND ct.Fecha_CliTra >= '$desdeVentasSQL' AND m.Fecha_MovArtiD >= '$desdeVentasSQL'
"@
  $fcl = Leer 'facturas a clientes' $qFc $true

  # Comisiones (01-12-2026, pedido de Ricardo): porcentaje de cada vendedor por grupo y comision calculada en cada comprobante. Opcionales.
  $qVc = @"
SELECT v.CodigVendedor, v.NombreVendedor, v.SenActivoVendedor, g.DescrGrupoComi, vc.ComisionVta,
 a1.NombreVendedor, vc.ComisionVtaAso1, a2.NombreVendedor, vc.ComisionVtaAso2
FROM Vendedor v
LEFT JOIN VendedorComision vc ON vc.Regis_Ven = v.Regis_Ven
LEFT JOIN GrupoComision g ON g.Regis_GrupoComi = vc.Regis_GrupoComi
LEFT JOIN Vendedor a1 ON a1.Regis_Ven = vc.Regis_VenAso1
LEFT JOIN Vendedor a2 ON a2.Regis_Ven = vc.Regis_VenAso2
ORDER BY v.NombreVendedor, g.DescrGrupoComi
"@
  $vco = Leer 'comisiones de vendedores' $qVc $true
  $qCf = @"
SELECT ct.Regis_CliTra, ct.Fecha_CliTra, LTRIM(ISNULL(co.Abreviatura, '') + ' ' + ISNULL(co.Letra, '')), CAST(ct.NroComprob_CliTra AS bigint),
 cl.CodigoCli, cl.RazonSocialCli, v.NombreVendedor, g.DescrGrupoComi, tc.BaseCalcu_TraComi, tc.BaseCalcuPes_TraComi,
 tc.Importe_TraComi, tc.ImportePes_TraComi, ct.MdaOper_CliTra, ct.CotizMda2_CliTra
FROM ClienteTransaComiGrupo tc
JOIN ClienteTransaccion ct ON ct.Regis_CliTra = tc.Regis_CliTra
LEFT JOIN Comprobante co ON co.Regis_Com = ct.Regis_Com
LEFT JOIN Cliente cl ON cl.Regis_Cli = ct.Regis_Cli
LEFT JOIN Vendedor v ON v.Regis_Ven = tc.Regis_Ven
LEFT JOIN GrupoComision g ON g.Regis_GrupoComi = tc.Regis_GrupoComi
WHERE ct.Fecha_CliTra >= '$desdeVentasSQL'
ORDER BY ct.Fecha_CliTra, ct.Regis_CliTra
"@
  $cfa = Leer 'comisiones por comprobante' $qCf $true
  # Cobro de cada comprobante con comision: total de sus vencimientos y lo imputado por recibos (01-12-2026). Opcional.
  $qCo = @"
SELECT t.Regis_CliTra,
 (SELECT SUM(v.ImportePes_CliVto) FROM ClienteVtoTransa v WHERE v.Regis_CliTra = t.Regis_CliTra),
 (SELECT SUM(v.ImporteMda1_CliVto) FROM ClienteVtoTransa v WHERE v.Regis_CliTra = t.Regis_CliTra),
 (SELECT SUM(v.ImporteMda2_CliVto) FROM ClienteVtoTransa v WHERE v.Regis_CliTra = t.Regis_CliTra),
 (SELECT SUM(i.ImportePes_ImpuCli) FROM ClienteImputacion i WHERE i.RegTraFC_ImpuCli = t.Regis_CliTra),
 (SELECT SUM(i.ImporteMda1_ImpuCli) FROM ClienteImputacion i WHERE i.RegTraFC_ImpuCli = t.Regis_CliTra),
 (SELECT SUM(i.ImporteMda2_ImpuCli) FROM ClienteImputacion i WHERE i.RegTraFC_ImpuCli = t.Regis_CliTra),
 (SELECT MAX(i.Fecha_ImpuCli) FROM ClienteImputacion i WHERE i.RegTraFC_ImpuCli = t.Regis_CliTra)
FROM (SELECT DISTINCT tc.Regis_CliTra FROM ClienteTransaComiGrupo tc JOIN ClienteTransaccion ct ON ct.Regis_CliTra = tc.Regis_CliTra
      WHERE ct.Fecha_CliTra >= '$desdeVentasSQL') t
"@
  $cob = Leer 'cobros de comprobantes con comision' $qCo $true

  # Estructura de la base (tablas y columnas): la usa Claude para armar consultas nuevas sin adivinar nombres. Opcional.
  $qEs = @"
SELECT c.TABLE_NAME, c.COLUMN_NAME, c.DATA_TYPE, c.ORDINAL_POSITION
FROM INFORMATION_SCHEMA.COLUMNS c
JOIN INFORMATION_SCHEMA.TABLES t ON t.TABLE_NAME = c.TABLE_NAME AND t.TABLE_SCHEMA = c.TABLE_SCHEMA
WHERE t.TABLE_TYPE = 'BASE TABLE'
ORDER BY c.TABLE_NAME, c.ORDINAL_POSITION
"@
  $es = Leer 'estructura de la base (tablas y columnas)' $qEs $true

  $script:cn.Close()
  return @{ nombre = $emp.nombre; sc = $sc; oc = $oc; rem = $rem; pr = $pr; vt = $vt; fl = $fl; es = $es; rcl = $rcl; fcl = $fcl; vco = $vco; cfa = $cfa; cob = $cob }
}

try {
  Write-Host ("Leyendo desde " + $desde.ToString('dd/MM/yyyy') + "...") -ForegroundColor Green
  $datosEmp = @()
  foreach ($e in $EMPRESAS) { $r = LeerEmpresa $e; if ($r) { $datosEmp += $r } }
  if ($datosEmp.Count -eq 0) { throw "No pude leer ninguna base." }

  $J = { param($s) [System.Web.HttpUtility]::JavaScriptStringEncode($s) }
  $partes = @()
  foreach ($d in $datosEmp) {
    $partes += ('{nombre: "' + (& $J $d.nombre) + '", sc: "' + (& $J $d.sc) + '", oc: "' + (& $J $d.oc) + '", rem: "' + (& $J $d.rem) + '", pr: "' + (& $J $d.pr) + '", vt: "' + (& $J $d.vt) + '", fl: "' + (& $J $d.fl) + '", rcl: "' + (& $J $d.rcl) + '", fcl: "' + (& $J $d.fcl) + '", vco: "' + (& $J $d.vco) + '", cfa: "' + (& $J $d.cfa) + '", cob: "' + (& $J $d.cob) + '"}')
  }
  $datos = 'window.DATOS_ERP = {' +
    'fecha: "' + (& $J (Get-Date).ToString('dd/MM/yyyy HH:mm')) + '", ' +
    'desde: "' + (& $J $desde.ToString('dd/MM/yyyy')) + '", ' +
    'err: "' + (& $J ($errores -join ' | ')) + '", ' +
    'emp: [' + ($partes -join ', ') + ']};'
  $html = [System.IO.File]::ReadAllText($plantilla, [System.Text.Encoding]::UTF8)
  $html = $html.Replace('<script>/*DATOS_ERP*/</script>', '<script>' + $datos + '</script>')
  [System.IO.File]::WriteAllText($salida, $html, (New-Object System.Text.UTF8Encoding($false)))
  Write-Host ""
  Write-Host "LISTO. Datos leidos." -ForegroundColor Green
  $abrioWeb = $false

  if ($SUBIR_REPO) {
    Write-Host ""
    Write-Host ("Subiendo copia al repositorio (rama " + $RAMA_DATOS + ")...") -ForegroundColor Cyan
    $subir = $true
    if ($errores.Count -gt 0) {
      Write-Host "Hubo errores de lectura: la copia del repositorio quedaria incompleta y reemplazaria la anterior." -ForegroundColor Yellow
      if ($AUTO) { $subir = $false; Write-Host "Modo automatico: no se sube (queda la copia anterior)." -ForegroundColor Yellow }
      else { $subir = (Read-Host "Subir igual? (s/n)") -match '^[sS]' }
    }
    if ($subir) {
      try {
        $u8 = New-Object System.Text.UTF8Encoding($false)
        $arch = [ordered]@{}
        $meta = @("# Datos del sistema (ERP) de ITT y Taval", "",
          "Generado por herramientas/erp/ACTUALIZAR.bat. Esta rama se reemplaza entera en cada subida: siempre tiene solo la ultima lectura.", "",
          ("- Leido: " + (Get-Date).ToString('dd-MM-yyyy HH:mm')),
          ("- SC, OC y remitos desde: " + $desde.ToString('dd-MM-yyyy') + " (" + $MESES_ATRAS + " meses)"),
          ("- Ventas (NV) desde: " + (Get-Date).AddMonths(-$MESES_VENTAS).ToString('dd-MM-yyyy') + " (" + $MESES_VENTAS + " meses)"),
          ("- Formulas: productos " + $FORMULAS + " y los vendidos en el periodo"),
          ("- PC: " + $env:COMPUTERNAME + " / usuario " + $env:USERNAME),
          ("- Errores: " + $(if ($errores.Count) { $errores -join ' | ' } else { 'ninguno' })),
          ("- Avisos (lecturas opcionales): " + $(if ($avisos.Count) { $avisos -join ' | ' } else { 'ninguno' })),
          ("- Modo: " + $(if ($AUTO) { 'automatico (tarea programada)' } else { 'manual' })), "",
          "| Empresa | Archivo | Filas |", "|---|---|---|")
        foreach ($d in $datosEmp) {
          foreach ($k in $BLOQUES.Keys) {
            $txt = ($BLOQUES[$k].enc -join "`t") + "`n" + $d[$k]
            $arch[$d.nombre + '/' + $BLOQUES[$k].arch] = $u8.GetBytes($txt)
            $meta += ('| ' + $d.nombre + ' | ' + $BLOQUES[$k].arch + ' | ' + ($d[$k].Split("`n").Where({ $_ -ne '' }).Count) + ' |')
          }
        }
        $arch['LEEME.md'] = $u8.GetBytes(($meta -join "`n") + "`n")
        $arch['Cruce SC-OC (sistema).html'] = [System.IO.File]::ReadAllBytes($salida)
        # GitHub Pages: index.html es la plantilla y carga los datos de datos.js (asi se puede cambiar la pagina sin volver a leer la base)
        $sello = (Get-Date).ToString('yyyyMMddHHmmss')
        $arch['datos.js'] = $u8.GetBytes($datos)
        $plant = [System.IO.File]::ReadAllText($plantilla, [System.Text.Encoding]::UTF8)
        $arch['index.html'] = $u8.GetBytes($plant.Replace('<script>/*DATOS_ERP*/</script>', '<script src="datos.js?v=' + $sello + '"></script>'))
        $arch['.nojekyll'] = [byte[]]@(10)
        SubirRepo $arch ("Datos ERP " + (Get-Date).ToString('dd-MM-yyyy HH:mm') + " (" + $env:COMPUTERNAME + ")")
        Write-Host "Copia subida al repositorio." -ForegroundColor Green
        # Esperar a que GitHub Pages publique la version nueva y abrir el link (en modo automatico, no)
        if ($AUTO) { $abrioWeb = $true } else {
        Write-Host ("Esperando que se publique la pagina web (" + $PAGINA_URL + ")...") -NoNewline
        $listo = $false
        for ($i = 0; $i -lt 24 -and -not $listo; $i++) {
          Start-Sleep -Seconds 10; Write-Host "." -NoNewline
          try { $c = [System.Text.Encoding]::UTF8.GetString((New-Object System.Net.WebClient).DownloadData($PAGINA_URL + '?t=' + (Get-Date).Ticks)); $listo = $c.Contains('datos.js?v=' + $sello) } catch {}
        }
        if ($listo) { Write-Host " publicada" -ForegroundColor Green } else { Write-Host " todavia no (puede tardar unos minutos mas; si ves datos viejos, recarga la pagina)" -ForegroundColor Yellow }
        Write-Host "Abriendo la pagina web..." -ForegroundColor Green
        Start-Process ($PAGINA_URL + '?v=' + $sello); $abrioWeb = $true
        }
      } catch {
        Write-Host ("No pude subir la copia al repositorio: " + $_.Exception.Message) -ForegroundColor Red
        $errores += ('Subida al repositorio: ' + $_.Exception.Message)
      }
    } else { Write-Host "No se subio la copia." -ForegroundColor Yellow }
  }

  # Si no se pudo subir, se abre la copia local como respaldo
  if (-not $abrioWeb -and -not $AUTO) { Write-Host "Abriendo la copia local (no se pudo usar la pagina web)..." -ForegroundColor Yellow; Start-Process $salida }

  if ($errores.Count -gt 0) {
    Write-Host ""
    Write-Host "Hubo errores (ver arriba). Copialos y mandaselos a Claude." -ForegroundColor Yellow
    if (-not $AUTO) { Read-Host "Enter para cerrar" }
  } elseif (-not $AUTO) { Start-Sleep -Seconds 3 }
  if ($avisos.Count) { Write-Host ("Avisos (no frenan): " + ($avisos -join ' | ')) -ForegroundColor Yellow }
} catch {
  Write-Host ("ERROR: " + $_.Exception.Message) -ForegroundColor Red
  if (-not $AUTO) { Read-Host "Enter para cerrar" }
}
if ($AUTO) { try { Stop-Transcript | Out-Null } catch {} }
