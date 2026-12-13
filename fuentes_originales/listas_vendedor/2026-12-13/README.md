# Drive de precios — revisión del 13-12-2026

Archivo nuevo en la subcarpeta **"Ensayos No Destructivos"** (creada el 26-11-2026):

| Archivo en Drive | Qué es | En el repo |
|---|---|---|
| Ensayos No Destructivos/COTIZACION ITT ensayos No Destructuvos.pdf | Presupuesto de **DB NDT** (empresa de servicios en ensayos no destructivos) a ITT, sin número, del 16-11-2026. En pesos, columna VALOR sin IVA (IVA 21% aparte) | `dbndt_cotizacion_sn_2026-11-16.pdf` |

Precios (sin IVA), pasados a USD con el promedio BNA venta de nov-2026 (1.585,17; `dolar_mensual.csv`), cargados en `conocimiento/precios/servicios_extraidos.csv` → catálogo de servicios:

| Concepto | $ sin IVA | USD |
|---|---|---|
| Servicio de líquidos penetrantes | 420.000,00 | 264,96 |
| Servicio de Rx | 670.000,00 | 422,67 |
| Placa radiográfica corta | 10.000,00 | 6,31 |
| Placa radiográfica larga | 12.000,00 | 7,57 |

Nota del documento: de 2" a 6" lleva 3 placas cortas; de 8" a 12", 3 placas largas; de 14" a 18", 4 placas largas.
Criterio de uso: skill `cotizar-skids-equipos` §4 (servicio por jornada, 40 juntas radiografiadas por jornada, LP 1 jornada por equipo). Cargado también en `conocimiento/costos/tarifas.csv` (DB NDT 2026-11), que es lo que usa `precotizar.py`.
