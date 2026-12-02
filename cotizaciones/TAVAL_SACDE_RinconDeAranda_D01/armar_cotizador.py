import re, shutil, os, sys
from xml.sax.saxutils import escape
X='x'
p=X+'/xl/worksheets/sheet1.xml'
s=open(p).read()
rows=dict(re.findall(r'<row r="(\d+)"[^>]*>(.*?)</row>',s,re.S))
r7=rows['7']
def cell(rowxml,col):
    m=re.search(r'<c r="%s\d+"[^>]*?(?:/>|>.*?</c>)'%col,rowxml,re.S); return m.group(0)
tpl={c:cell(r7,c) for c in 'GHJLNQ'}
def fr(c,r):  # template cell with row number r
    x=tpl[c].replace('7&amp;','%d&amp;'%r)
    x=re.sub(r'([A-Z])7([^0-9])',lambda m:m.group(1)+str(r)+m.group(2),x)
    return x
def num(c,r,v,st): return '<c r="%s%d" s="%s"><v>%s</v></c>'%(c,r,st,v)
def txt(c,r,v,st): return '<c r="%s%d" s="%s" t="inlineStr"><is><t>%s</t></is></c>'%(c,r,st,escape(v))
def val(c,r,v,st):
    if v is None or v=='': return '<c r="%s%d" s="%s"/>'%(c,r,st)
    return num(c,r,v,st) if isinstance(v,(int,float)) else txt(c,r,v,st)

GA="DESVÍO (requiere aprobación): cuerpo ASTM A-105 → ASTM A-216 WCB (Lista 30 de 900# solo en WCB); asientos integrales HARDBRONZE® → asientos blandos Nylon (código …N_); sin recubrimiento ENP 35 µm ni nitrurado/aporte de cromo en esfera (a cotizar con fábrica si se exige). Fire safe, antiestática y vástago inexpulsable s/API 6D: a confirmar con fábrica. Pintura estándar TAVAL; RAL 7034 s/ET 1046-RDA-P-ET-105: a confirmar."
TR8="Traba candado incorporada a la caja, sin costo adicional."
TR50="Incluye extra traba candado u$s 50 neto, sin descuento."
NOP="NO ESTÁ EN LISTA 30 (no hay {x}): sin precio, a cotizar con fábrica. No suma al total."
items=[
 # item, tipo, diam, serie, mat, trim, qty, extra, aclaracion
 (1,'ESFERICA PT GUIADA','12 c/caja',900,'WCB','N/A',8,0,GA+" "+TR8),
 (2,'ESFERICA PT GUIADA','10 c/caja',900,'WCB','N/A',18,0,GA+" "+TR8),
 (3,'ESFERICA PT GUIADA','6 c/caja',900,'WCB','N/A',104,50,GA+" "+TR50+" (a confirmar: si la caja de 6\" ya trae traba, se quita el extra)."),
 (4,'ESFERICA PT GUIADA','4 c/caja',900,'WCB','N/A',18,50,GA+" "+TR50+" (a confirmar: si la caja de 4\" ya trae traba, se quita el extra)."),
 (5,'ESFERICA PT GUIADA','3 c/caja',2500,'WCB','N/A',1,0,NOP.format(x='serie 2500# RTJ')),
 (6,'ESFERICA PT GUIADA','2 c/caja',900,'WCB','N/A',10,50,GA+" Accionamiento a palanca → caja de engranajes (la PT guiada 2\" 900# de lista viene c/caja). "+TR50),
 (7,'ESFERICA PT GUIADA',1,900,'WCB','N/A',48,0,NOP.format(x='esférica 1\" 900# RF')),
 (8,'RETENCION',12,900,'WCB',12,8,0,"DESVÍO (requiere aprobación): Trim 16 → Trim 12 (Trim 16 no está en Lista 30; precio de Trim 12, a confirmar con fábrica). Clapeta, tapa abulonada. Pintura RAL 7034 s/ET: a confirmar."),
 (9,'RETENCION',6,900,'WCB',12,40,0,"DESVÍO (requiere aprobación): Trim 16 → Trim 12 (Trim 16 no está en Lista 30; precio de Trim 12, a confirmar con fábrica). Clapeta, tapa abulonada. Pintura RAL 7034 s/ET: a confirmar."),
 (10,'WAFER',3,2500,'WCB',10,1,0,NOP.format(x='wafer duo check 2500# RTJ')),
 (11,'GLOBO',2,900,'WCB',12,10,0,"DESVÍO (requiere aprobación): Trim 16 → Trim 12 (Trim 16 no está en Lista 30; precio de Trim 12, a confirmar con fábrica). Packing John Crane 387I o similar: a confirmar. Pintura RAL 7034 s/ET: a confirmar."),
 (12,'GLOBO',1,900,'A105','N/A',50,0,NOP.format(x='globo 1\" 900# RF A105; la única globo 1\" A105 de lista es API 602 800# (u$s 109,04 lista), no equivale')),
 (13,'ESFERICA PT GUIADA','1 1/2',900,'WCB','N/A',50,0,NOP.format(x='esférica 1½\" 900# RF')),
 (14,'ESFERICA PT FLOT-NPT FORJADAS','1/2','5000 PSI','A105','N/A',360,50,"DESVÍO (requiere aprobación): clase 6000# WOG → 5000 PSI WOG (máxima de lista; 5000 psi > 153,1 bar = 2.220 psi del rating 900#). Asiento metal c/inserto PTFE (o Delrin) → asiento estándar TAVAL, a confirmar. Fire safe/antiestática a confirmar. "+TR50),
 (15,'ESFERICA PT FLOT-NPT FORJADAS','3/4','5000 PSI','A105','N/A',110,50,"DESVÍO (requiere aprobación): clase 6000# WOG → 5000 PSI WOG (máxima de lista; 5000 psi > 153,1 bar = 2.220 psi del rating 900#). Asiento metal c/inserto PTFE (o Delrin) → asiento estándar TAVAL, a confirmar. Fire safe/antiestática a confirmar. "+TR50),
]
newrows={}
extras=[]
for i in range(20):
    r=6+i
    if i<len(items):
        it,tp,d,se,ma,trm,q,ex,ac=items[i]
        L=fr('L',r)
        if ex:
            old='J%d*(1-N(K%d))),&quot;&quot;)</f>'%(r,r); assert L.count(old)==1
            L=L.replace(old,'J%d*(1-N(K%d)))+%d,&quot;&quot;)</f>'%(r,r,ex))
            extras.append((r,ex))
        c=[num('A',r,it,19),txt('B',r,tp,20),val('C',r,d,22),val('D',r,se,22),txt('E',r,ma,22),val('F',r,trm,22),
           fr('G',r),fr('H',r),num('I',r,0.35,26),fr('J',r),num('K',r,0.1,26),L,num('M',r,q,27),fr('N',r),
           txt('O',r,'A confirmar (sin consulta de stock DRILL STOCK)',28),txt('P',r,ac,28),fr('Q',r)]
    else:
        c=[num('A',r,i+1,19),val('B',r,None,30)]+[val(x,r,None,22) for x in 'CDEF']+[fr('G',r),fr('H',r),val('I',r,None,26),fr('J',r),val('K',r,None,26),fr('L',r),val('M',r,None,27),fr('N',r),val('O',r,None,28),val('P',r,None,28),fr('Q',r)]
    newrows[r]=''.join(c)
def rep(m):
    r=int(m.group(1))
    if r in newrows: return '<row r="%d"%s>%s</row>'%(r,m.group(2),newrows[r])
    return m.group(0)
s=re.sub(r'<row r="(\d+)"([^>]*)>(.*?)</row>',rep,s,flags=re.S)
# I1, I2
s=s.replace('<c r="I1" s="4"/>','<c r="I1" s="4" t="inlineStr"><is><t>%s</t></is></c>'%escape('SACDE / Pampa Energía – IC-IBE CPF Rincón de Aranda – Planilla de Cotización (15 ítems), clase D01 doc. 1029-SCH-P-ET-001 rev. 0 – Desc. 35% + 10%'))
s=s.replace('<c r="I2" s="13"/>','<c r="I2" s="13" t="inlineStr"><is><t>02-12-2026</t></is></c>')
ext='+'.join('%d*M%d'%(e,r) for r,e in extras)
s=s.replace('*IF(M6:M25=&quot;&quot;,1,M6:M25))</f>','*IF(M6:M25=&quot;&quot;,1,M6:M25))+%s</f>'%ext)
open(p,'w').write(s)
