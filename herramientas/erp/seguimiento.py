"""Seguimiento de NV del sistema (ERP): vínculos de cada NV y su informe diario, sin IA.

    python herramientas/erp/seguimiento.py json --salida erp.json
        Arma el archivo de datos de la página de seguimiento con la última lectura (rama datos-erp).
    python herramientas/erp/seguimiento.py informe --config config.json --salida informe.json [--fecha AAAA-MM-DD]
        Cruza los cambios del día (rama erp-historial, cambios/<fecha>.json) con las NV seguidas
        (config.json = {"nvs": ["ITT|471", "TAVAL|1234", ...]}, lo que guarda la página) y arma el informe.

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
        'rcl': 'remitos_clientes.tsv', 'fcl': 'facturas_clientes.tsv', 'fl': 'formulas.tsv', 'pr': 'precios.tsv'}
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


def scs_citadas(texto):
    """Números de SC o NV citados ("SC 2693", "SC 2693, 94 y 95"), como scsDe de la planilla."""
    out = set()
    for m in re.finditer(r'(?:SC|NV)\s*([\d\s,y\-]+)', texto or '', re.I):
        base = None
        for n in re.findall(r'\d+', m.group(1)):
            if len(n) == 4 and n[0] == '2':
                base = n; out.add(n)
            elif len(n) == 2 and base and int(base[:2] + n) > int(base):
                out.add(base[:2] + n)
            elif len(n) == 4:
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
                scs_n.add(str(int(r['N_SC'] or 0)))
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
                que = {'alta': 'SC nueva', 'baja': 'SC dada de baja', 'cambio': 'Cambió la SC'}[c['tipo']]
                items.append({'tipo': 'SC', 'vinculo': v, 'nivel': nivel('solicitudes.tsv', c),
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
        out['nvs'].append({'clave': clave, 'emp': emp, 'nv': V['nv'], 'cliente': V['cliente'], 'vendedor': V['vendedor'],
                           'titulo': f"{emp} · NV {V['nv']} · {V['cliente']}", 'items': items,
                           'vinculados': {'sc': len(V['sc']), 'oc': len(V['oc'])}})
    n = sum(len(x['items']) for x in out['nvs'])
    a = sum(1 for x in out['nvs'] for i in x['items'] if i['nivel'] == 'atencion')
    out['resumen'] = (f"{n} novedad(es) en {sum(1 for x in out['nvs'] if x['items'])} de {len(out['nvs'])} NV seguidas"
                      + (f"; {a} para mirar hoy" if a else '') + '.') if n else f"Sin novedades en las {len(out['nvs'])} NV seguidas."
    return out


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
    if not a or a[0] not in ('json', 'informe'):
        sys.exit(__doc__)
    if a[0] == 'json':
        return exportar_json(op('--salida', 'erp.json'))
    config = json.load(open(op('--config'), encoding='utf-8'))
    r = remoto()
    git('fetch', '-q', r, 'erp-historial')
    hist = git('rev-parse', 'FETCH_HEAD').stdout.strip()
    fecha = op('--fecha') or max((l.split('/')[-1][:-5] for l in git('ls-tree', '--name-only', hist, 'cambios/', ok=True).stdout.split()), default='')
    if not fecha:
        sys.exit('Todavía no hay cambios registrados (hace falta una segunda lectura).')
    cambios = json.loads(git('show', f'{hist}:cambios/{fecha}.json').stdout)
    inf = informe(config, cambios, cargar(hist, 'ultima/'))
    json.dump(inf, open(op('--salida', 'informe.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(inf['resumen'])


if __name__ == '__main__':
    main()
