"""Seguimiento de NV del sistema (ERP): vínculos de cada NV y su informe diario, sin IA.

    python herramientas/erp/seguimiento.py json --salida erp.json
        Arma el archivo de datos de la página de seguimiento con la última lectura (rama datos-erp).
    python herramientas/erp/seguimiento.py informe --config config.json --salida informe.json [--fecha AAAA-MM-DD]
        Cruza los cambios del día (rama erp-historial, cambios/<fecha>.json) con las NV seguidas
        (config.json = lo que guarda la página en seguimiento/config: {"nvs": ["ITT|471", ...], "dejar_completadas": bool, "envio": {...}})
        y arma el informe: una sección por NV con una introducción corta y después solo los cambios; las NV con más cambios
        primero y "Sin cambios" en las demás. Con dejar_completadas, lista en "dejar_de_seguir" las NV completadas
        (todo entregado y facturado) para que la tarea las saque de la configuración.
    python herramientas/erp/seguimiento.py informe --config config.json --base erp_anterior.json [--previo informe_de_hoy.json] --salida informe.json
        Así lo usa la tarea diaria: compara la última lectura (rama datos-erp) contra la foto anterior, que es el erp.json publicado
        en la página; con --previo suma los cambios al informe ya guardado hoy (corrida manual y después la programada).
    python herramientas/erp/seguimiento.py mail --informe informe.json --salida mail  → mail.txt y mail.html para el envío diario.

Vínculo de una SC u OC con la NV n (mismas reglas que la página, función `vinculos` de pagina.html):
  1. "centro de costo": el centro de costo empieza con "n-" (en ITT es NV-OP, p. ej. 471-1218).
  2. "comentario": el comentario de la SC, de la OC o del renglón nombra "NV n".
  3. "OP": el comentario nombra una OP de la NV (la OP sale del centro de costo de la regla 1).
  4. "SC": la OC cita una SC vinculada ("SC 2693").
  5. "material de la fórmula" (posible): el código es un material de la fórmula de la NV y el documento es
     de la fecha de la NV en adelante. Es un vínculo débil: el mismo material puede ser de otra obra.
Remitos y facturas a clientes: por el renglón de la NV. Remitos de proveedor: por el renglón de la OC vinculada.
"""
import csv, io, json, os, re, subprocess, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(AQUI))
EMPRESAS = ['ITT', 'TAVAL']
ARCH = {'vt': 'ventas_nv.tsv', 'sc': 'solicitudes.tsv', 'oc': 'ordenes_compra.tsv', 'rem': 'remitos.tsv',
        'rcl': 'remitos_clientes.tsv', 'fcl': 'facturas_clientes.tsv', 'fl': 'formulas.tsv', 'pr': 'precios.tsv',
        'vco': 'vendedores_comision.tsv', 'cfa': 'comisiones_facturas.tsv', 'cob': 'cobros_facturas.tsv'}  # comisiones, 01-12-2026
FUERTES = ('centro de costo', 'comentario', 'OP', 'SC')


def git(*a, ok=False):
    r = subprocess.run(['git', *a], cwd=REPO, capture_output=True, text=True)
    if r.returncode and not ok:
        sys.exit('git ' + ' '.join(a) + ' falló:\n' + r.stderr)
    return r


def remoto():
    for l in git('remote', '-v').stdout.splitlines():
        if 'ricardoalvarezu2-cyber/cotizador-itt-2.0' in l.lower():
            return l.split()[0]
    return 'origin'


def leer_tsv(texto):
    filas = list(csv.reader(io.StringIO(texto), delimiter='\t', quoting=csv.QUOTE_NONE))
    if not filas:
        return []
    enc = filas[0]
    return [dict(zip(enc, f + [''] * (len(enc) - len(f)))) for f in filas[1:] if any(f)]


def cargar(ref, prefijo=''):
    """Tablas de una lectura guardada en git (ref = rama o commit; prefijo = 'ultima/' en erp-historial)."""
    d = {}
    for emp in EMPRESAS:
        d[emp] = {}
        for k, a in ARCH.items():
            r = git('show', f'{ref}:{prefijo}{emp}/{a}', ok=True)
            d[emp][k] = leer_tsv(r.stdout) if r.returncode == 0 else []
    return d


def tipo_sc(r):
    """SC o SCE (compras del exterior), según el comprobante de la solicitud (columna Tipo, desde el 01-12-2026)."""
    return 'SCE' if re.search(r'SCE|EXT|IMPO', (r.get('Tipo') or '') + ' ' + (r.get('Tipo_desc') or ''), re.I) else 'SC'


def clave_sc(r):
    """Las SCE se numeran aparte: su clave es "SCE n"; la de una SC es solo el número."""
    n = str(int(float(r.get('N_SC') or 0)))
    return 'SCE ' + n if tipo_sc(r) == 'SCE' else n


def scs_citadas(texto):
    """SC o NV citadas ("SC 2693", "SC 2693, 94 y 95", "SCE 45"), como scsDe de la planilla."""
    out = set()
    for m in re.finditer(r'(SCE|SC|NV)\s*([\d\s,y\-]+)', texto or '', re.I):
        if m.group(1).upper() == 'SCE':
            out.update('SCE ' + str(int(n)) for n in re.findall(r'\d+', m.group(2)))
            continue
        base = None
        for n in re.findall(r'\d+', m.group(2)):
            if (len(n) == 4 and n[0] == '2') or len(n) == 5:  # ITT: 4 dígitos con 2; Taval: 5 dígitos
                base = n; out.add(n)
            elif len(n) == 2 and base and int(base[:-2] + n) > int(base):
                out.add(base[:-2] + n)
            elif len(n) >= 4:
                break
    return out


def vinculos(d, emp, nv):
    """Todo lo que cuelga de la NV `nv` (texto, sin ceros a la izquierda) de la empresa `emp`."""
    D = d[emp]
    nv = str(int(nv))
    ren = [r for r in D['vt'] if str(int(r['N_NV'] or 0)) == nv]
    fecha = min((r['Fecha'] for r in ren if r['Fecha']), default='')
    productos = {r['Codigo'].upper() for r in ren if r['Codigo']}
    fl = [r for r in D['fl'] if r['Producto'].upper() in productos]
    componentes = {r['Componente'].upper() for r in fl}
    rx_cc = re.compile(r'^0*' + nv + r'\s*-')
    rx_nv = re.compile(r'\bNV\s*0*' + nv + r'\b', re.I)
    ops = {m.group(1) for r in D['sc'] + D['oc'] for m in [re.match(r'^0*' + nv + r'\s*-\s*(\d{3,5})', r.get('Centro_costo', ''))] if m}
    rx_op = re.compile(r'\bOP\b[^A-Za-z]{0,30}?\b(' + '|'.join(sorted(ops)) + r')\b', re.I) if ops else None

    def por(r, textos):
        if rx_cc.match(r.get('Centro_costo', '') or ''):
            return 'centro de costo'
        t = ' '.join(textos)
        if rx_nv.search(t):
            return 'comentario'
        if rx_op and rx_op.search(t):
            return 'OP'
        return ''

    sc, scs_n = {}, set()
    for r in D['sc']:
        v = por(r, [r['Comentario']])
        if not v and r['Codigo'].upper() in componentes and r['Fecha'] >= fecha:
            v = 'material de la fórmula'
        if v:
            sc[r['Id_renglon']] = v
            if v in FUERTES:
                scs_n.add(clave_sc(r))
    oc = {}
    for r in D['oc']:
        v = por(r, [r['Comentario'], r['Comentario_renglon']])
        if not v and scs_n & scs_citadas(r['Comentario'] + ' ' + r['Comentario_renglon']):
            v = 'SC'
        if not v and r['Codigo'].upper() in componentes and r['Fecha'] >= fecha:
            v = 'material de la fórmula'
        if v:
            oc[r['Id_renglon']] = v
    ids_nv = {r['Id_renglon'] for r in ren}
    return {'emp': emp, 'nv': nv, 'fecha': fecha, 'renglones': ids_nv, 'productos': productos, 'componentes': componentes,
            'ops': ops, 'sc': sc, 'oc': oc,
            'cliente': next((r['Cliente'] for r in ren if r['Cliente']), ''), 'vendedor': next((r['Vendedor'] for r in ren if r['Vendedor']), '')}


def fmt_fecha(f):
    p = (f or '').split('-')
    return f'{p[2]}-{p[1]}-{p[0]}' if len(p) == 3 else (f or '')


def num(v):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return v or ''
    e, f = f'{abs(x):,.2f}'.split('.')
    t = e.replace(',', '.') + (',' + f if f != '00' else '')
    return ('-' if x < 0 else '') + t


NOMBRE_CAMPO = {'Cantidad': 'cantidad', 'Precio': 'precio', 'Importe': 'importe', 'Entrega': 'fecha de entrega', 'Entregado': 'entregado',
                'Vendedor': 'vendedor', 'Descripcion': 'descripción', 'Moneda': 'moneda', 'Cant_pedida': 'cantidad pedida',
                'Cant_autorizada': 'cantidad autorizada', 'Cant_en_OC': 'cantidad en OC', 'Fecha_limite': 'fecha límite',
                'Rechazado': 'rechazado', 'Final': 'cerrado', 'Baja': 'baja', 'Usuario_autorizo': 'autorizó', 'Recibido': 'recibido',
                'Aut_tecnica': 'autorización', 'Proveedor': 'proveedor', 'Componente': 'componente', 'Cant_por_unidad': 'cantidad por unidad'}


def texto_campos(c):
    out = []
    for k, (a, b) in c.get('campos', {}).items():
        es_f = k in ('Entrega', 'Fecha_limite')
        a2, b2 = (fmt_fecha(a), fmt_fecha(b)) if es_f else (num(a), num(b))
        out.append(f"{NOMBRE_CAMPO.get(k, k)}: {a2 or '(vacío)'} → {b2 or '(vacío)'}")
    return '; '.join(out)


def nivel(tabla, c):
    """atencion: lo que conviene mirar hoy; info: el resto."""
    campos = c.get('campos', {})
    if c['tipo'] == 'baja':
        return 'atencion'
    if tabla == 'ordenes_compra.tsv' and 'Entrega' in campos:
        a, b = campos['Entrega']
        return 'atencion' if b and a and b > a else 'info'
    if tabla == 'ventas_nv.tsv' and set(campos) & {'Cantidad', 'Precio', 'Importe', 'Entrega'}:
        return 'atencion'
    if tabla == 'solicitudes.tsv' and campos.get('Rechazado', ['', ''])[1] == '1':
        return 'atencion'
    return 'info'


def intro(d, emp, V):
    """Datos básicos del proyecto para el encabezado de la NV en el informe (no los cambios)."""
    ren = [r for r in d[emp]['vt'] if r['Id_renglon'] in V['renglones']]
    rem = {r['Id_renglon_NV'] for r in d[emp]['rcl']}
    fac = {r['Id_renglon_NV'] for r in d[emp]['fcl']}
    cant = sum(float(r['Cantidad'] or 0) for r in ren)
    ent = sum(min(float(r['Entregado'] or 0), float(r['Cantidad'] or 0)) for r in ren)
    importes = {}
    for r in ren:
        importes[r['Moneda'] or 'sin moneda'] = importes.get(r['Moneda'] or 'sin moneda', 0) + float(r['Importe'] or 0)
    equipos = []
    for r in ren:
        t = (r['Descripcion'] or r['Codigo']).strip()
        if t and t not in equipos:
            equipos.append(t)
    facturados = sum(1 for r in ren if r['Id_renglon'] in fac)
    entrega = 'sin cantidad' if not cant else 'entregada' if ent >= cant else 'entrega parcial' if ent else 'pendiente de entrega'
    return {'fecha': V['fecha'], 'cliente': V['cliente'], 'vendedor': V['vendedor'],
            'oc_cliente': sorted({r['OC_cliente'] for r in ren if r['OC_cliente']}),
            'equipos': equipos[:4], 'mas_equipos': max(0, len(equipos) - 4), 'renglones': len(ren),
            'entrega': entrega, 'entregado': f'{num(ent)} de {num(cant)}', 'remitos': sum(1 for r in ren if r['Id_renglon'] in rem),
            'facturados': f'{facturados} de {len(ren)} renglones', 'importe': {k: round(v, 2) for k, v in importes.items()},
            'sc': len(V['sc']), 'oc': len(V['oc']),
            'completada': bool(ren) and ent >= cant > 0 and facturados == len(ren)}


def informe(config, cambios, d):
    """Informe del día para las NV seguidas: {fecha, leido, anterior, nvs:[{clave, titulo, items:[{nivel, tipo, texto, vinculo}]}], resumen}."""
    out = {'fecha': cambios.get('fecha', ''), 'leido': cambios.get('leido', ''), 'anterior': cambios.get('anterior', ''), 'nvs': []}
    for clave in config.get('nvs', []):
        emp, nv = clave.split('|', 1)
        if emp not in d:
            continue
        V = vinculos(d, emp, nv)
        C = cambios.get('cambios', {}).get(emp, {})
        items = []
        for c in C.get('ventas_nv.tsv', []):
            if str(int(c.get('N_NV') or 0)) == V['nv'] or c['clave'] in V['renglones']:
                que = {'alta': 'Renglón nuevo', 'baja': 'Renglón dado de baja', 'cambio': 'Cambió'}[c['tipo']]
                items.append({'tipo': 'NV', 'texto': f"{que}: {c.get('Codigo', '')} {c.get('Descripcion', '')}" + (f" — {texto_campos(c)}" if c['tipo'] == 'cambio' else ''), 'nivel': nivel('ventas_nv.tsv', c)})
        for c in C.get('solicitudes.tsv', []):
            v = V['sc'].get(c['clave'])
            if v:
                t = tipo_sc(c)
                que = {'alta': f'{t} nueva', 'baja': f'{t} dada de baja', 'cambio': f'Cambió la {t}'}[c['tipo']]
                items.append({'tipo': t, 'vinculo': v, 'nivel': nivel('solicitudes.tsv', c),
                              'texto': f"{que} {c.get('N_SC', '')}: {c.get('Codigo', '')} {c.get('Descripcion', '')}" + (f" — {texto_campos(c)}" if c['tipo'] == 'cambio' else '')})
        for c in C.get('ordenes_compra.tsv', []):
            v = V['oc'].get(c['clave'])
            if v:
                que = {'alta': 'OC nueva', 'baja': 'OC dada de baja', 'cambio': 'Cambió la OC'}[c['tipo']]
                items.append({'tipo': 'OC', 'vinculo': v, 'nivel': nivel('ordenes_compra.tsv', c),
                              'texto': f"{que} {c.get('N_OC', '')} ({c.get('Proveedor', '')}): {c.get('Codigo', '')} {c.get('Descripcion', '')}" + (f" — {texto_campos(c)}" if c['tipo'] == 'cambio' else '')})
        for c in C.get('remitos.tsv', []):
            id_oc = c['clave'].split('|')[0]
            if id_oc in V['oc']:
                r = next((x for x in d[emp]['oc'] if x['Id_renglon'] == id_oc), {})
                items.append({'tipo': 'Recepción', 'vinculo': V['oc'][id_oc], 'nivel': 'info',
                              'texto': f"Llegó material de la OC {r.get('N_OC', '')} ({r.get('Proveedor', '')}): remito {c['clave'].split('|')[1]} del {fmt_fecha(c.get('Fecha', ''))} — {r.get('Codigo', '')} {r.get('Descripcion', '')}"})
        for tabla, que in (('remitos_clientes.tsv', 'Remito al cliente'), ('facturas_clientes.tsv', 'Factura')):
            for c in C.get(tabla, []):
                partes = c['clave'].split('|')
                if partes[0] in V['renglones']:
                    r = next((x for x in d[emp]['vt'] if x['Id_renglon'] == partes[0]), {})
                    items.append({'tipo': 'Entrega' if tabla.startswith('remitos') else 'Factura', 'nivel': 'info',
                                  'texto': f"{que} {' '.join(partes[1:])} del {fmt_fecha(c.get('Fecha', ''))} — {r.get('Codigo', '')} {r.get('Descripcion', '')}"})
        for c in C.get('formulas.tsv', []):
            prod = c['clave'].split('|')[0].upper()
            if prod in V['productos']:
                que = {'alta': 'Material agregado a la fórmula', 'baja': 'Material sacado de la fórmula', 'cambio': 'Cambió la fórmula'}[c['tipo']]
                items.append({'tipo': 'Fórmula', 'nivel': 'atencion' if c['tipo'] != 'cambio' else 'info',
                              'texto': f"{que} {prod}: {c.get('Componente', '')} {c.get('Desc_componente', '')}" + (f" — {texto_campos(c)}" if c['tipo'] == 'cambio' else '')})
        items.sort(key=lambda x: (x['nivel'] != 'atencion', x['tipo']))
        it = intro(d, emp, V)
        out['nvs'].append({'clave': clave, 'emp': emp, 'nv': V['nv'], 'cliente': V['cliente'], 'vendedor': V['vendedor'],
                           'titulo': f"{emp} · NV {V['nv']} · {V['cliente']}", 'intro': it, 'items': items,
                           'sin_cambios': not items, 'atencion': sum(1 for i in items if i['nivel'] == 'atencion')})
    # primero las NV con más cambios (y, a igualdad, con más cosas para mirar hoy)
    out['nvs'].sort(key=lambda x: (-len(x['items']), -x['atencion'], x['emp'], int(x['nv'])))
    n = sum(len(x['items']) for x in out['nvs'])
    a = sum(x['atencion'] for x in out['nvs'])
    out['resumen'] = (f"{n} cambio(s) en {sum(1 for x in out['nvs'] if x['items'])} de {len(out['nvs'])} NV seguidas"
                      + (f"; {a} para mirar hoy" if a else '') + '.') if n else f"Sin cambios en las {len(out['nvs'])} NV seguidas."
    if config.get('dejar_completadas'):
        out['dejar_de_seguir'] = [x['clave'] for x in out['nvs'] if x['intro']['completada']]
        if out['dejar_de_seguir']:
            out['resumen'] += f" Se dejan de seguir {len(out['dejar_de_seguir'])} NV completadas (entregadas y facturadas): {', '.join(out['dejar_de_seguir'])}."
    return out


def mail(inf):
    """Texto y HTML del mail diario (mismo contenido que la pestaña Informes)."""
    f = fmt_fecha(inf.get('fecha', ''))
    n2 = lambda v: f'{v:,.2f}'.replace(',', 'X').replace('.', ',').replace('X', '.')
    imp = lambda d: ' · '.join(f'{n2(v)} {k}' for k, v in d.items()) or '—'
    txt = [f"Seguimiento de NV · informe del {f}", f"Lectura del sistema del {inf.get('leido', '')} (anterior: {inf.get('anterior', '')}).", '']
    if inf.get('texto'):
        txt += [inf['texto'], '']
    txt += [inf.get('resumen', ''), '']
    E = lambda t: str(t).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    h = [f"<div style=\"font-family:Arial,Helvetica,sans-serif;font-size:14px;color:#1d2327;max-width:760px\">",
         f"<h2 style=\"margin:0 0 4px\">Seguimiento de NV · {E(f)}</h2>",
         f"<p style=\"color:#5b6670;margin:0 0 12px\">Lectura del sistema del {E(inf.get('leido', ''))} (anterior: {E(inf.get('anterior', ''))}).</p>"]
    if inf.get('texto'):
        h.append(f"<p style=\"white-space:pre-wrap\">{E(inf['texto'])}</p>")
    h.append(f"<p><b>{E(inf.get('resumen', ''))}</b></p>")
    for x in inf.get('nvs', []):
        it = x.get('intro', {})
        datos = (f"Cliente: {it.get('cliente', '')} · Vendedor: {it.get('vendedor', '')} · NV del {fmt_fecha(it.get('fecha', ''))}"
                 + (f" · OC cliente: {', '.join(it.get('oc_cliente', []))}" if it.get('oc_cliente') else '')
                 + f"\nEquipos: {'; '.join(it.get('equipos', []))}" + (f" y {it['mas_equipos']} más" if it.get('mas_equipos') else '')
                 + f"\nEntrega: {it.get('entrega', '')} ({it.get('entregado', '')}) · Facturado: {it.get('facturados', '')} · Importe: {imp(it.get('importe', {}))}")
        txt += ['=' * 60, x['titulo'] + (' — SIN CAMBIOS' if not x['items'] else f" — {len(x['items'])} cambio(s)"), datos, '']
        txt += [f"  [{'MIRAR HOY' if i['nivel'] == 'atencion' else 'novedad'}] {i['tipo']}: {i['texto']}" + (' (vínculo posible)' if i.get('vinculo') == 'material de la fórmula' else '') for i in x['items']]
        txt.append('')
        h.append(f"<div style=\"border-top:1px solid #d9dcd7;padding-top:10px;margin-top:12px\"><h3 style=\"margin:0 0 4px;font-size:16px\">{E(x['titulo'])}"
                 + (' <span style=\"color:#5b6670;font-weight:normal\">· sin cambios</span>' if not x['items'] else f" <span style=\"color:#5b6670;font-weight:normal\">· {len(x['items'])} cambio(s)</span>") + '</h3>'
                 + f"<p style=\"color:#5b6670;margin:0 0 8px;white-space:pre-wrap;font-size:13px\">{E(datos)}</p>")
        if x['items']:
            h.append('<ul style=\"margin:0;padding-left:18px\">' + ''.join(
                f"<li style=\"margin:3px 0\"><b style=\"color:{'#8a5a00' if i['nivel'] == 'atencion' else '#1f5f7a'}\">{'Mirar hoy' if i['nivel'] == 'atencion' else 'Novedad'} · {E(i['tipo'])}:</b> {E(i['texto'])}"
                + (' <i style=\"color:#5b6670\">(vínculo posible)</i>' if i.get('vinculo') == 'material de la fórmula' else '') + '</li>' for i in x['items']) + '</ul>')
        h.append('</div>')
    txt.append('Página: https://claude.ai/artifact/8fDmPLRJ4DkhvCTQWe1w2L')
    h.append('<p style=\"margin-top:16px;color:#5b6670;font-size:12px\">Página de seguimiento: https://claude.ai/artifact/8fDmPLRJ4DkhvCTQWe1w2L</p></div>')
    return '\n'.join(txt), ''.join(h)


# ---------------------------------------------------------------- cambios contra la foto anterior publicada en la página
# La tarea diaria no puede subir al repositorio (sus sesiones no tienen permiso de escritura), así que la foto del día anterior
# es el erp.json publicado junto a la página: se baja, se compara con la lectura nueva (rama datos-erp) y, después del informe,
# se publica el erp.json nuevo, que queda como foto para la próxima corrida. Mismas reglas de comparación que historial.py.
CLAVE_HIST = {'vt': 'ventas_nv.tsv', 'sc': 'solicitudes.tsv', 'oc': 'ordenes_compra.tsv', 'rem': 'remitos.tsv',
              'rcl': 'remitos_clientes.tsv', 'fcl': 'facturas_clientes.tsv', 'fl': 'formulas.tsv'}


def filas_json(t):
    enc = t.get('enc', [])
    return [dict(zip(enc, l.split('\t') + [''] * (len(enc) - len(l.split('\t'))))) for l in t.get('tsv', '').split('\n') if l]


def cambios_contra_base(base, ref):
    """{fecha, leido, anterior, cambios} de la lectura `ref` (datos-erp) contra la foto `base` (erp.json publicado)."""
    sys.path.insert(0, AQUI)
    import historial as H
    leeme = git('show', f'{ref}:LEEME.md').stdout
    leido = next((l.split(':', 1)[1].strip() for l in leeme.splitlines() if l.startswith('- Leido:')), '')
    out = {'leido': leido, 'anterior': base.get('leido', ''), 'cambios': {}, 'resumen_cambios': {}}
    if not base.get('emp') or base.get('leido') == leido:
        return out
    dc, dv = H.desde_de(leeme, 'SC, OC y remitos desde'), H.desde_de(leeme, 'Ventas (NV) desde')
    for emp in EMPRESAS:
        for k, tabla in CLAVE_HIST.items():
            viejo = base['emp'].get(emp, {}).get(k)
            r = git('show', f'{ref}:{emp}/{ARCH[k]}', ok=True)
            if viejo is None or r.returncode:
                continue  # tabla que alguna de las dos lecturas no trae: no se compara
            nuevo = leer_tsv(r.stdout)
            cs = H.comparar(tabla, filas_json(viejo), nuevo, dv if k in ('vt', 'rcl', 'fcl') else dc)
            if cs:
                out['cambios'].setdefault(emp, {})[tabla] = cs
                out['resumen_cambios'][f'{emp}/{tabla}'] = {t: sum(1 for c in cs if c['tipo'] == t) for t in ('alta', 'cambio', 'baja')}
    return out


def unir(previo, nuevo):
    """Suma al informe ya guardado hoy (`previo`) los cambios del nuevo, sin repetir; el resto lo toma del nuevo."""
    viejos = {x['clave']: x for x in previo.get('nvs', [])}
    for x in nuevo['nvs']:
        p = viejos.get(x['clave'])
        if not p:
            continue
        vistos = {i['texto'] for i in x['items']}
        x['items'] = [i for i in p.get('items', []) if i['texto'] not in vistos] + x['items']
        x['items'].sort(key=lambda i: (i['nivel'] != 'atencion', i['tipo']))
        x['sin_cambios'] = not x['items']
        x['atencion'] = sum(1 for i in x['items'] if i['nivel'] == 'atencion')
    nuevo['nvs'].sort(key=lambda x: (-len(x['items']), -x['atencion'], x['emp'], int(x['nv'])))
    n = sum(len(x['items']) for x in nuevo['nvs'])
    a = sum(x['atencion'] for x in nuevo['nvs'])
    nuevo['resumen'] = (f"{n} cambio(s) en {sum(1 for x in nuevo['nvs'] if x['items'])} de {len(nuevo['nvs'])} NV seguidas"
                        + (f"; {a} para mirar hoy" if a else '') + '.') if n else f"Sin cambios en las {len(nuevo['nvs'])} NV seguidas."
    if previo.get('anterior'):
        nuevo['anterior'] = previo['anterior']
    return nuevo


def exportar_json(salida):
    git('fetch', '-q', remoto(), 'datos-erp')
    ref = git('rev-parse', 'FETCH_HEAD').stdout.strip()
    leeme = git('show', f'{ref}:LEEME.md').stdout
    out = {'leido': next((l.split(':', 1)[1].strip() for l in leeme.splitlines() if l.startswith('- Leido:')), ''), 'emp': {}}
    for emp in EMPRESAS:
        out['emp'][emp] = {}
        for k, a in ARCH.items():
            r = git('show', f'{ref}:{emp}/{a}', ok=True)
            if r.returncode:
                continue
            enc, _, cuerpo = r.stdout.partition('\n')
            out['emp'][emp][k] = {'enc': enc.split('\t'), 'tsv': cuerpo}
    json.dump(out, open(salida, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('Datos para la página:', salida, f'({os.path.getsize(salida) / 1e6:.1f} MB, lectura {out["leido"]})')


def main():
    a = sys.argv[1:]
    op = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    if a and a[0] == 'mail':
        t, h = mail(json.load(open(op('--informe'), encoding='utf-8')))
        base = op('--salida', 'mail')
        open(base + '.txt', 'w', encoding='utf-8').write(t)
        open(base + '.html', 'w', encoding='utf-8').write(h)
        return print('Mail:', base + '.txt', base + '.html')
    if not a or a[0] not in ('json', 'informe'):
        sys.exit(__doc__)
    if a[0] == 'json':
        return exportar_json(op('--salida', 'erp.json'))
    config = json.load(open(op('--config'), encoding='utf-8'))
    import datetime
    hoy = op('--hoy') or (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=3)).strftime('%Y-%m-%d')
    r = remoto()
    git('fetch', '-q', r, 'datos-erp')
    ref = git('rev-parse', 'FETCH_HEAD').stdout.strip()
    base = json.load(open(op('--base'), encoding='utf-8')) if op('--base') else {}
    cambios = cambios_contra_base(base, ref)
    cambios['fecha'] = hoy
    aviso = ''
    if not base.get('emp'):
        aviso = f"Primera lectura guardada ({cambios['leido']}): los cambios se informan desde la próxima."
    elif cambios['leido'] == cambios['anterior']:
        aviso = (f"No llegó una lectura nueva del sistema desde la última corrida (la última es del {cambios['leido']}). "
                 "Si dura más de un día, revisar que la PC esté prendida y la tarea «Cotizador ITT - Actualizar ERP».")
    inf = informe(config, cambios, cargar(ref))
    if op('--previo'):
        try:
            inf = unir(json.load(open(op('--previo'), encoding='utf-8')), inf)
        except (OSError, ValueError):
            pass
    if aviso:
        inf['aviso'] = aviso
        inf['resumen'] = aviso + ' ' + inf['resumen']
    json.dump(inf, open(op('--salida', 'informe.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(inf['resumen'])


if __name__ == '__main__':
    main()
