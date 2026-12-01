"""Historial diario de la base del sistema (ERP) y detección de cambios, sin IA.

    python herramientas/erp/historial.py [--remoto NOMBRE] [--sin-subir]

1. Baja la última lectura (rama datos-erp, la sube ACTUALIZAR.bat).
2. La compara con la foto anterior guardada en la rama erp-historial (carpeta ultima/).
3. Escribe los cambios en cambios/AAAA-MM-DD.json (fecha de la lectura) y reemplaza ultima/ por la lectura nueva.
4. Sube la rama erp-historial (commit normal: la historia de git guarda cada foto; los TSV en texto se comprimen bien).

Si la lectura ya estaba procesada (misma fecha y hora), no hace nada. La primera vez solo guarda la foto (no hay contra qué comparar).
Los renglones que dejan de aparecer porque salieron del período leído (12 meses de compras, 24 de ventas) no cuentan como bajas.
Reglas en herramientas/erp/LEEME.md, sección "Seguimiento".
"""
import csv, io, json, os, subprocess, sys, tempfile, time

AQUI = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(AQUI))
RAMA_DATOS, RAMA_HIST = 'datos-erp', 'erp-historial'
EMPRESAS = ['ITT', 'TAVAL']

# tabla: (clave, campos que se comparan, campo de fecha del documento, se reportan las bajas)
TABLAS = {
    'ventas_nv.tsv': (['Id_renglon'], ['Cantidad', 'Precio', 'Importe', 'Moneda', 'Entrega', 'Entregado', 'Vendedor', 'Descripcion'], 'Fecha', True),
    'solicitudes.tsv': (['Id_renglon'], ['Cant_pedida', 'Cant_autorizada', 'Cant_en_OC', 'Fecha_limite', 'Rechazado', 'Final', 'Baja', 'Usuario_autorizo'], 'Fecha', True),
    'ordenes_compra.tsv': (['Id_renglon'], ['Cantidad', 'Recibido', 'Final', 'Entrega', 'Precio', 'Importe', 'Moneda', 'Aut_tecnica', 'Proveedor'], 'Fecha', True),
    'remitos.tsv': (['Id_renglon_OC', 'N_remito'], [], 'Fecha', False),
    'remitos_clientes.tsv': (['Id_renglon_NV', 'N_remito'], [], 'Fecha', False),
    'facturas_clientes.tsv': (['Id_renglon_NV', 'Comprobante', 'Numero'], [], 'Fecha', False),
    'formulas.tsv': (['Producto', 'Ruta'], ['Componente', 'Cant_por_unidad'], None, True),
}
# datos que acompañan cada cambio para el informe y para vincularlo con la NV
CONTEXTO = {
    'ventas_nv.tsv': ['N_NV', 'Fecha', 'Cliente', 'Vendedor', 'Codigo', 'Descripcion'],
    'solicitudes.tsv': ['N_SC', 'Tipo', 'Tipo_desc', 'Fecha', 'Comentario', 'Centro_costo', 'Codigo', 'Descripcion'],
    'ordenes_compra.tsv': ['N_OC', 'Fecha', 'Proveedor', 'Comentario', 'Comentario_renglon', 'Centro_costo', 'Codigo', 'Descripcion'],
    'remitos.tsv': ['Fecha'], 'remitos_clientes.tsv': ['Fecha'], 'facturas_clientes.tsv': ['Fecha'],
    'formulas.tsv': ['Desc_producto', 'Componente', 'Desc_componente', 'Unidad'],
}


def git(*a, cwd=REPO, ok=False):
    r = subprocess.run(['git', *a], cwd=cwd, capture_output=True, text=True)
    if r.returncode and not ok:
        sys.exit('git ' + ' '.join(a) + ' falló:\n' + r.stderr)
    return r


def remoto_ricardo():
    for l in git('remote', '-v').stdout.splitlines():
        if 'ricardoalvarezu2-cyber/cotizador-itt-2.0' in l.lower():
            return l.split()[0]
    sys.exit('No hay remoto del repositorio de Ricardo: pasarlo con --remoto.')


def leer_tsv(texto):
    filas = list(csv.reader(io.StringIO(texto), delimiter='\t', quoting=csv.QUOTE_NONE))
    if not filas:
        return [], []
    enc = filas[0]
    return enc, [dict(zip(enc, f + [''] * (len(enc) - len(f)))) for f in filas[1:] if any(f)]


def num_o_txt(v):
    try:
        return round(float(v), 4)
    except ValueError:
        return (v or '').strip()


def desde_de(leeme, etiqueta):
    """Fecha AAAA-MM-DD de 'SC, OC y remitos desde: DD-MM-AAAA' o 'Ventas (NV) desde:' en el LEEME de la lectura."""
    for l in leeme.splitlines():
        if etiqueta in l:
            d = l.split(':', 1)[1].strip().split()[0]
            p = d.split('-')
            if len(p) == 3:
                return f'{p[2]}-{p[1]}-{p[0]}'
    return ''


def comparar(tabla, viejo, nuevo, desde):
    clave, campos, cfecha, bajas = TABLAS[tabla]
    k = lambda r: '|'.join(r.get(c, '') for c in clave)
    a, b = {k(r): r for r in viejo}, {k(r): r for r in nuevo}
    ctx = lambda r: {c: r.get(c, '') for c in CONTEXTO[tabla] if r.get(c, '')}
    out = []
    for key, r in b.items():
        if key not in a:
            out.append({'tipo': 'alta', 'clave': key, **ctx(r)})
            continue
        dif = {c: [a[key].get(c, ''), r.get(c, '')] for c in campos if num_o_txt(a[key].get(c, '')) != num_o_txt(r.get(c, ''))}
        if dif:
            out.append({'tipo': 'cambio', 'clave': key, 'campos': dif, **ctx(r)})
    if bajas:
        for key, r in a.items():
            if key in b:
                continue
            if cfecha and desde and r.get(cfecha, '') and r[cfecha] < desde:
                continue  # salió del período leído: no es una baja
            out.append({'tipo': 'baja', 'clave': key, **ctx(r)})
    return out


def main():
    args = sys.argv[1:]
    remoto = args[args.index('--remoto') + 1] if '--remoto' in args else remoto_ricardo()
    subir = '--sin-subir' not in args
    git('fetch', '-q', remoto, RAMA_DATOS)
    datos = git('rev-parse', 'FETCH_HEAD').stdout.strip()
    leeme = git('show', f'{datos}:LEEME.md').stdout
    leido = next((l.split(':', 1)[1].strip() for l in leeme.splitlines() if l.startswith('- Leido:')), '')
    if not leido:
        sys.exit('La lectura no dice cuándo se hizo (LEEME.md de datos-erp).')
    d, h = leido.split()[0].split('-'), leido.split()[1]
    fecha = f'{d[2]}-{d[1]}-{d[0]}'
    desde_c, desde_v = desde_de(leeme, 'SC, OC y remitos desde'), desde_de(leeme, 'Ventas (NV) desde')

    hay_hist = git('fetch', '-q', remoto, RAMA_HIST, ok=True).returncode == 0
    tmp = tempfile.mkdtemp(prefix='erp-hist-')
    if hay_hist:
        git('worktree', 'add', '-q', '-B', RAMA_HIST, tmp, 'FETCH_HEAD')
    else:
        git('worktree', 'add', '-q', '--detach', tmp)
        git('checkout', '-q', '--orphan', RAMA_HIST, cwd=tmp)
        git('rm', '-rqf', '.', cwd=tmp, ok=True)
    try:
        estado_p = os.path.join(tmp, 'ultima', 'leido.txt')
        anterior = open(estado_p, encoding='utf-8').read().strip() if os.path.exists(estado_p) else ''
        if anterior == leido:
            print(f'Lectura {leido} ya procesada: sin cambios nuevos.')
            return
        resumen, cambios = {}, {}
        for emp in EMPRESAS:
            for tabla in TABLAS:
                r = git('show', f'{datos}:{emp}/{tabla}', ok=True)
                if r.returncode:
                    continue  # tabla opcional que esa corrida no trajo
                nuevo_txt = r.stdout
                p = os.path.join(tmp, 'ultima', emp, tabla)
                if os.path.exists(p) and anterior:
                    desde = desde_v if tabla in ('ventas_nv.tsv', 'remitos_clientes.tsv', 'facturas_clientes.tsv') else desde_c
                    cs = comparar(tabla, leer_tsv(open(p, encoding='utf-8').read())[1], leer_tsv(nuevo_txt)[1], desde)
                    if cs:
                        cambios.setdefault(emp, {})[tabla] = cs
                        resumen[f'{emp}/{tabla}'] = {t: sum(1 for c in cs if c['tipo'] == t) for t in ('alta', 'cambio', 'baja')}
                os.makedirs(os.path.dirname(p), exist_ok=True)
                open(p, 'w', encoding='utf-8', newline='').write(nuevo_txt)
        open(estado_p, 'w', encoding='utf-8').write(leido + '\n')
        if anterior:
            os.makedirs(os.path.join(tmp, 'cambios'), exist_ok=True)
            salida = {'fecha': fecha, 'leido': leido, 'anterior': anterior, 'desde_compras': desde_c, 'desde_ventas': desde_v,
                      'resumen': resumen, 'cambios': cambios}
            json.dump(salida, open(os.path.join(tmp, 'cambios', fecha + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            print(f'Cambios del {fecha} ({anterior} → {leido}):', json.dumps(resumen, ensure_ascii=False) if resumen else 'ninguno')
        else:
            print(f'Primera foto guardada ({leido}): desde la próxima lectura se registran los cambios.')
        open(os.path.join(tmp, 'LEEME.md'), 'w', encoding='utf-8').write(
            '# Historial de la base del sistema (ERP)\n\nLo arma `herramientas/erp/historial.py` (rama main). `ultima/` es la última lectura '
            'procesada; `cambios/AAAA-MM-DD.json`, lo que cambió ese día contra la lectura anterior. La historia de git guarda cada foto.\n')
        git('add', '-A', cwd=tmp)
        if git('status', '--porcelain', cwd=tmp).stdout.strip():
            git('-c', 'user.name=historial-erp', '-c', 'user.email=historial-erp@localhost', 'commit', '-q', '-m', f'Lectura {leido}', cwd=tmp)
            if subir:
                git('-c', 'push.negotiate=true', 'push', '-q', remoto, f'HEAD:refs/heads/{RAMA_HIST}', cwd=tmp)
                print('Historial subido a la rama', RAMA_HIST)
    finally:
        git('worktree', 'remove', '--force', tmp)
        if not hay_hist:
            git('branch', '-q', '-D', RAMA_HIST, ok=True)


if __name__ == '__main__':
    main()
