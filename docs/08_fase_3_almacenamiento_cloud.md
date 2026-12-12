# Fase 3 · Elegir el servicio correcto de almacenamiento cloud

**Proyecto:** VetGestión — Sistema de gestión de la Clínica Veterinaria 5 de Abril
**Asignatura:** Taller de Diseño y Desarrollo de Soluciones · TIHI42
**Fase:** 3 de la Ruta de Aprendizaje — Elegir el servicio correcto
**Autor:** Sebastián Bardi · Analista Programador
**Docente:** Patricio Araya
**Fecha:** 30/10/2026
**Estado:** Decisión documentada. La Fase 3.1 no se ejecutó.

---

## 1. Resumen ejecutivo

VetGestión necesita un PostgreSQL gestionado para una eventual puesta en
producción. La base local funciona, pero no existe todavía una cuenta cloud, una
migración de datos ni un cambio de configuración. Esta fase compara cinco
proveedores y deja una decisión trazable para una implementación posterior.

La recomendación es **Neon Free, en la región AWS São Paulo (`aws-sa-east-1`),
con PostgreSQL 17**, para el contexto actual: una clínica pequeña, una base de
datos de decenas de megabytes, uno a tres usuarios concurrentes y un presupuesto
inicial cercano a cero. Neon ofrece compatibilidad PostgreSQL, una región cercana
a Chile, pooling incluido, ramas de base de datos y un plan gratuito permanente
con 1 GB de almacenamiento y 100 CU-horas por proyecto [S1][S2][S3][S8].

La recomendación tiene condiciones. Neon Free **no incluye SLA**, su ventana de
recuperación es de 6 horas con 1 GB de historial, permite un solo snapshot
manual y se suspende por inactividad; por eso el respaldo externo con `pg_dump`
sigue siendo obligatorio [S1]. Si la clínica exige un SLA contractual, Multi-AZ,
PITR de varios días o cumplimiento HIPAA, la alternativa correcta es **AWS RDS
para PostgreSQL Multi-AZ**, no Neon Free [S7][S18][S30].

| Resultado | Proveedor | Puntaje ponderado |
| --- | --- | ---: |
| 1 | **Neon** | **4,37 / 5** |
| 2 | AWS RDS | 3,98 / 5 |
| 3 | Railway | 3,85 / 5 |
| 4 | Supabase | 3,60 / 5 |
| 5 | Render | 3,52 / 5 |

Los puntajes son una ayuda de decisión, no una medición absoluta. La matriz, los
pesos y el análisis de sensibilidad se explican en la sección 4.

---

## 2. Contexto y alcance

### 2.1 Situación actual

| Elemento | Estado |
| --- | --- |
| Aplicación | Django 5.2.17, HTML renderizado en servidor, Bootstrap 5 local. |
| Motor local | PostgreSQL 17 en `127.0.0.1:5433`. |
| Base de datos | `vetgestion`; rol de aplicación `vetgestion_app`. |
| Objetos | 12 tablas, 2 vistas, 10 índices, 6 funciones PL/pgSQL, 2 disparadores y 1 rol de aplicación. |
| Auditoría | Tabla `bitacora` de solo agregado; el disparador lee `current_setting('vetgestion.usuario_id', TRUE)`. |
| Pruebas | Base plantilla `template_vetgestion`; la suite existente se ejecuta contra el esquema real. |
| Volumen actual | Orden de decenas de megabytes; se usará ~40 MB como estimación de trabajo, no como medición de esta fase. |

La aplicación y la base siguen ejecutándose en el equipo local. No hay una
instancia cloud, no se ha creado una cuenta y no se ha ejecutado una migración.
La Fase 3 solo selecciona el servicio de almacenamiento; no implementa el
despliegue.

### 2.2 Requisitos de la base de datos

| ID | Requisito | Por qué |
| --- | --- | --- |
| R1 | PostgreSQL compatible con PL/pgSQL, vistas, índices, disparadores y roles. | El esquema y las reglas de negocio ya están escritos para PostgreSQL. |
| R2 | Conexión TLS y compatibilidad con Django/psycopg. | La aplicación no debe enviar credenciales ni datos clínicos en claro. |
| R3 | Pooling o gestión de conexiones adecuada para una aplicación web. | Django abre conexiones por proceso; el proveedor debe evitar el agotamiento. |
| R4 | Región cercana a Chile. | Reducir latencia entre la aplicación y la base. |
| R5 | Respaldo y recuperación documentados. | La ficha clínica y la bitácora no pueden depender de un único volumen. |
| R6 | Costo inicial cercano a cero y crecimiento gradual. | El proyecto es académico y la clínica no justifica un gasto alto desde el inicio. |
| R7 | Baja carga operativa. | El equipo es de una persona; no se justifica administrar un servidor PostgreSQL completo. |
| R8 | Portabilidad mediante `pg_dump`/`pg_restore`. | Evitar una dependencia difícil de revertir. |

### 2.3 Fuera de alcance

Esta fase **no** incluye:

- crear una cuenta en Neon, Supabase, Railway, Render o AWS;
- migrar datos locales a la nube;
- modificar `app/vetgestion_project/settings.py`, `app/.env` o `app/.env.example`;
- ejecutar SQL contra un servicio cloud;
- cambiar PostgreSQL local ni el puerto 8001;
- crear scripts SQL, archivos Python, DOCX, configuraciones o credenciales;
- implementar la Fase 3.1.

La implementación queda documentada como plan futuro en la sección 7. No se
modifica `docs/01_instalacion.md`.

### 2.4 Criterios de evaluación

Se usan once criterios, con pesos acordados para este proyecto. La escala va de
1 a 5: 5 cumple sin mitigación, 4 cumple con configuración menor, 3 cumple con
límites o mitigaciones, 2 cumple parcialmente y 1 no cumple.

| # | Criterio | Peso | Justificación |
| --- | --- | ---: | --- |
| C1 | Compatibilidad con PostgreSQL 17 | 15 % | El esquema, las funciones y los disparadores deben ejecutarse sin reescritura. |
| C2 | Conexión Django/psycopg y pooling | 15 % | Es la frontera real entre la aplicación y el servicio. |
| C3 | Plan gratuito y costo inicial | 15 % | El proyecto no tiene presupuesto cloud aprobado. |
| C4 | Capacidad incluida | 10 % | Debe cubrir la base actual y el crecimiento estimado. |
| C5 | Límites, pausa y expiración | 10 % | Un plan gratuito que expira o se pausa no sirve para operación real. |
| C6 | Respaldo, PITR y recuperación | 10 % | La información clínica exige una estrategia de recuperación. |
| C7 | Seguridad y cumplimiento | 10 % | TLS, cifrado, roles y certificaciones condicionan el uso de datos reales. |
| C8 | Región y latencia hacia Chile | 5 % | La clínica opera desde Chile; la latencia importa, pero no es el único factor. |
| C9 | Operación y mantenimiento | 5 % | El equipo no puede dedicar horas a administrar el motor. |
| C10 | Escalabilidad | 3 % | El crecimiento esperado es bajo, pero debe existir una salida. |
| C11 | Portabilidad y dependencia | 2 % | PostgreSQL estándar y `pg_dump` reducen el encierro. |

**Supuestos de dimensionamiento:** se marcan como pendientes de confirmación en
la sección 9.2. No se presentan como hechos.

---

## 3. Metodología

### 3.1 Proveedores evaluados

Se comparan cinco alternativas de PostgreSQL gestionado:

1. **Neon**: PostgreSQL serverless con ramas, scale-to-zero y pooling.
2. **Supabase**: plataforma PostgreSQL con servicios adicionales, plan Free y Pro.
3. **Railway**: plataforma de despliegue con PostgreSQL gestionado y backups opcionales.
4. **Render**: plataforma de aplicaciones con PostgreSQL gestionado y PITR en planes pagados.
5. **AWS RDS**: servicio administrado de AWS, con Multi-AZ, PITR y SLA.

No se evalúan bases NoSQL, SQLite, almacenamiento de objetos ni un PostgreSQL
autoadministrado en un VPS. La aplicación ya está escrita para PostgreSQL y el
objetivo es reducir operación, no cambiar el motor.

### 3.2 Procedimiento

1. Se levantó el inventario técnico del proyecto: tablas, vistas, rutinas,
   disparadores, roles, configuración de Django y pruebas.
2. Se identificaron los requisitos R1–R8 y los once criterios C1–C11.
3. Se consultaron las páginas oficiales de cada proveedor y se registraron URL,
   dato respaldado y fecha de consulta en la sección 11.
4. Se asignaron puntajes de 1 a 5 y se calcularon los promedios ponderados.
5. Se contrastó el resultado con un análisis de sensibilidad y con las
   condiciones de revisión de la sección 5.3.

### 3.3 Limitaciones

- No se creó ninguna cuenta ni se ejecutó una prueba de carga.
- No se midió latencia real desde Chile; la evaluación de región es documental.
- Los precios y límites corresponden al 30/10/2026 y pueden cambiar.
- Los puntajes son una síntesis razonada, no un benchmark.
- No se probó la restauración de un respaldo en cada proveedor.
- No se evaluó el costo total de mover también la aplicación; esta fase solo
  compara el almacenamiento.

---

## 4. Comparativa

### 4.1 Comparativa técnica

| Criterio | Neon | Supabase | Railway | Render | AWS RDS |
| --- | --- | --- | --- | --- | --- |
| **C1. PostgreSQL 17** | PG 14–18; PL/pgSQL, vistas, funciones y disparadores; sin superusuario real, con `neon_superuser` [S3] | PG 17 disponible; PostgreSQL gestionado estándar [S14] | PG 14–18; imagen PostgreSQL estándar [S19] | PG 13–18; PostgreSQL gestionado [S23] | RDS for PostgreSQL; versión 17 seleccionable [S36] |
| **C2. Django/psycopg** | `psycopg3`; TLS; `DISABLE_SERVER_SIDE_CURSORS`; `CONN_HEALTH_CHECKS`; pooling PgBouncer [S5][S8] | Pooler en modo transacción; conexión directa para migraciones y `pg_dump`; cuidado con IPv6 [S12] | Conexión estándar; pooling y red privada disponibles [S17] | PgBouncer en modo transacción; pooling solo en planes pagados [S25] | Conexión estándar; `rds_superuser`; TLS y VPC [S29][S32] |
| **C3. Plan gratuito y costo** | Free permanente $0; Launch pago por uso; ~$20/mes si 0,25 CU 24/7 + 1 GB (estimación) [S1] | Free $0; Pro desde $25/mes [S9] | Free $0 con $1 de crédito mensual; Hobby $5/mes con $5 de consumo incluido [S15] | Free Postgres $0 pero expira a los 30 días; pagado $6/mes (256 MB) o $19/mes (1 GB) [S20][S21] | Free plan 6 meses para cuentas nuevas; legacy 12 meses; luego pago por uso; ~$15–30/mes single-AZ micro (estimación) [S26][S27][S28] |
| **C4. Capacidad incluida** | 1 GB/proyecto y 20 GB por cuenta; 100 CU-h/proyecto/mes; 5 GB egress [S1] | 500 MB; CPU compartida y 500 MB RAM; 5 GB egress [S9] | Free: 1 vCPU, 0,5 GB RAM y 0,5 GB de volumen; Hobby: hasta 5 GB de volumen [S15] | 1 GB de almacenamiento, 256 MB RAM y 100 conexiones [S20] | db.t3.micro o db.t4g.micro en Free plan; almacenamiento y respaldos según configuración [S27] |
| **C5. Límites, pausa o expiración** | Scale-to-zero a los 5 min; al agotar 100 CU-h o 5 GB de egress se suspende el compute; al superar 1 GB se bloquean escrituras; no borra datos [S1] | Free se pausa tras 7 días de inactividad; 2 proyectos activos; se puede restaurar hasta 1 año [S9][S10] | Free limitado a $1 de crédito mensual y 0,5 GB de volumen; datos eliminados 30 días después del vencimiento [S15] | Free Postgres expira a los 30 días, con 14 días de gracia; después se elimina; un solo Free DB por workspace [S20] | Free plan 6 meses; legacy 12 meses; después se cobra tarifa estándar [S27][S28] |
| **C6. Respaldo/PITR** | Free: historial de 6 h con 1 GB y 1 snapshot manual; Launch: hasta 7 días de historial y snapshots programados [S1] | Free sin backups; Pro: backups diarios 7 días; PITR como add-on; Team: 14 días [S9][S13] | Backups de volumen opcionales: diarios 6 días, semanales 27 días, mensuales 89 días; PITR ~4 semanas [S17][S18] | Free sin backups; pagado: PITR 3 días en Hobby y 7 días en Pro [S24] | Backups automatizados y PITR con retención configurable; Multi-AZ disponible [S30][S31] |
| **C7. Seguridad/cumplimiento** | TLS 1.2/1.3, AES-256, proxy, sin superusuario; SOC 2/ISO 27001 a nivel de compañía; Free sin SLA; HIPAA en Scale [S1][S6][S7] | TLS y cifrado; SOC 2/ISO 27001 desde Team; Free y Pro sin esas certificaciones [S9] | TLS 1.2/1.3, AES-256, SOC 2 Type II; HIPAA en Enterprise [S18] | TLS, SOC 2 Type II e ISO 27001; HIPAA en Scale [S21] | KMS, TLS, VPC y amplio catálogo de cumplimiento; SLA RDS, con exclusión de instancias Micro [S30][S32] |
| **C8. Región/latencia** | AWS São Paulo `aws-sa-east-1` [S2] | São Paulo `sa-east-1` [S11] | EE. UU., Europa y Singapur; sin Sudamérica [S16] | Oregón, Ohio, Virginia, Frankfurt y Singapur; sin Sudamérica [S22] | AWS São Paulo disponible [S35] |
| **C9. Operación** | Consola, CLI, API, ramas y métricas; Free con retención de monitoreo de 1 día [S1] | Dashboard, ramas en planes pagos y logs de 1 día en Free [S9] | Dashboard, red privada, backups/PITR opcionales; más piezas de plataforma [S17][S18] | Dashboard, PITR y pooling integrados; fácil para app + base [S21][S25] | Máximo control, pero también máxima carga de administración [S29][S31] |
| **C10. Escalabilidad** | Free hasta 2 CU; Launch hasta 16 CU; almacenamiento pagado [S1] | Add-ons de compute y disco; Pro/Team [S9] | Hobby hasta 48 GB RAM/48 vCPU; Pro hasta 1 TB de volumen [S15] | Múltiples planes de Postgres hasta instancias grandes [S21] | Clases de instancia, Multi-AZ y réplicas de lectura [S26] |
| **C11. Portabilidad** | PostgreSQL estándar; `pg_dump`; región fija por proyecto [S2][S8] | PostgreSQL estándar; dump directo; pooling propietario [S12] | PostgreSQL estándar; volumen y PITR dependen de la plataforma [S17] | PostgreSQL estándar; PITR y pooling del proveedor [S24][S25] | RDS PostgreSQL; roles y backups con nombres propios de AWS [S29][S31] |

### 4.2 Costos estimados

Los valores son una referencia de trabajo al 30/10/2026. No incluyen impuestos,
tráfico adicional ni el costo de mover la aplicación. La estimación de AWS es de
orden de magnitud y **no es una cotización**: debe validarse en la calculadora
oficial antes de contratar [S26].

| Proveedor | Opción gratuita | Opción paga de entrada | Estimación para VetGestión | Fuente |
| --- | --- | --- | --- | --- |
| **Neon** | Free permanente: $0; 1 GB y 100 CU-h/proyecto/mes | Launch: $0,106/CU-h + $0,35/GB-mes | $0 si se mantiene dentro de 1 GB y 100 CU-h; ~$20/mes si 0,25 CU funciona 24/7 y se usa 1 GB (estimación propia) | [S1] |
| **Supabase** | Free: $0; 500 MB; 2 proyectos activos | Pro: $25/mes; 8 GB; backups 7 días | $0 en Free; $25/mes si se requiere Pro | [S9] |
| **Railway** | Free: $0/mes con $1 de crédito mensual | Hobby: $5/mes con $5 de consumo incluido | Desde $5/mes; el consumo puede superar el crédito | [S15] |
| **Render** | Free Postgres: $0, pero expira a los 30 días | $6/mes (256 MB) o $19/mes (1 GB) | $6–$19/mes para una base persistente | [S20][S21] |
| **AWS RDS** | Free plan 6 meses; legacy 12 meses | Pago por uso | ~$15–30/mes single-AZ micro; Multi-AZ ~duplica (estimación de orden de magnitud) | [S26][S27][S28] |

**Estimación de consumo de Neon Free.** A 0,25 CU y 10 horas diarias durante 22
días hábiles se consumen ~55 CU-horas; durante 30 días, ~75 CU-horas. Ambos
valores caben en las 100 CU-horas del plan. Si el compute escala a 0,5 CU, el
consumo sería de 110–150 CU-horas y superaría el límite; en ese caso correspondería
evaluar Launch o reducir la ventana de uso [S1]. Esta estimación depende de los
supuestos pendientes de la sección 9.2.

### 4.3 Análisis por proveedor

#### Neon

Neon es la opción que mejor combina compatibilidad, región y costo inicial. Su
plan Free es permanente, no un trial, y permite 1 GB de almacenamiento, 100
CU-horas por proyecto y 10 ramas [S1]. La región de São Paulo está disponible y
se fija al crear el proyecto [S2]. El pooling con PgBouncer está incluido y
permite hasta 10 000 conexiones de cliente; las migraciones y `pg_dump` deben usar
la conexión directa [S8].

Los límites son reales: el compute se suspende a los 5 minutos de inactividad,
el historial de recuperación es de 6 horas con 1 GB y solo hay un snapshot manual
en Free [S1]. No hay SLA en Free y la base no tiene superusuario PostgreSQL; se
trabaja con `neon_superuser` para administración y con un rol de aplicación
limitado [S3][S4][S7]. Para VetGestión esto es aceptable si se complementa con
un `pg_dump` diario y se acepta que el plan gratuito es para una etapa inicial,
no para una operación crítica sin respaldo externo.

#### Supabase

Supabase ofrece una plataforma muy completa y una región en São Paulo [S11]. Su
plan Free incluye 500 MB, dos proyectos activos y 5 GB de egress, pero pausa los
proyectos tras 7 días de inactividad y no incluye backups [S9][S10]. El plan Pro
cuesta $25/mes, incluye 8 GB y backups diarios de 7 días; PITR es un add-on
aparte [S9][S13].

Es una buena alternativa si la clínica necesita el ecosistema Supabase
(autenticación, almacenamiento, APIs) o si se acepta pagar Pro desde el inicio.
Para este proyecto, el 500 MB de Free y la pausa por inactividad son un riesgo
operativo; además, las certificaciones SOC 2/ISO 27001 aparecen desde Team, no en
Free ni Pro [S9]. La conexión directa usa IPv6 por defecto, lo que puede exigir
el add-on IPv4 o el pooler en redes IPv4 [S12].

#### Railway

Railway es atractivo si la aplicación y la base se despliegan en la misma
plataforma. El plan Free incluye $1 de crédito mensual; Hobby cuesta $5/mes e
incluye $5 de consumo [S15]. Ofrece PostgreSQL estándar, backups de volumen y
PITR opcionales, y una red privada útil para conectar app y base [S17][S18].

No tiene región en Sudamérica: las opciones son EE. UU., Europa y Singapur
[S16]. El Free limita el volumen a 0,5 GB y el crédito de $1 es muy bajo para una
base que debe estar disponible; además, los datos se eliminan 30 días después
del vencimiento [S15]. Para VetGestión no es la primera opción si el único
objetivo es almacenamiento, pero sí una alternativa razonable si más adelante se
mueve también la aplicación y se acepta Hobby con backups.

#### Render

Render simplifica el despliegue de la aplicación y ofrece PostgreSQL gestionado
con PITR en planes pagados. Su Free Postgres tiene 1 GB, 256 MB de RAM y 100
conexiones, pero **expira a los 30 días**, no tiene backups ni pooling y solo se
permite una base Free por workspace [S20]. El plan pagado parte en $6/mes por
256 MB y $19/mes por 1 GB; PITR es de 3 días en Hobby y 7 días en Pro [S21][S24].

Tampoco tiene región en Sudamérica [S22]. Es una opción cómoda para un prototipo
o para una app ya alojada en Render, pero el Free no sirve como base de
producción y el costo de una base persistente es mayor que Neon para el mismo
tamaño. Queda como alternativa, no como recomendación.

#### AWS RDS

RDS es la opción con mayor control, SLA y madurez operativa. Ofrece PostgreSQL,
Multi-AZ, backups automatizados y PITR, KMS, VPC y un SLA de 99,95 % para
Multi-AZ y 99,5 % para Single-AZ [S30][S31][S32]. La región de São Paulo está
disponible [S35]. Para una clínica que exija continuidad contractual, es la
alternativa más sólida.

El costo y la carga operativa son mayores. El Free plan para cuentas nuevas dura
hasta 6 meses; las cuentas legacy conservan 12 meses [S27][S28]. Después se paga
por uso, con una estimación de orden de magnitud de $15–30/mes para una instancia
micro single-AZ, sin contar Multi-AZ ni almacenamiento adicional [S26]. Además,
el SLA de RDS **excluye las clases Micro**, por lo que el tramo gratuito no debe
presentarse como si tuviera SLA [S30]. Si se elige RDS para producción, debe ser
una instancia no micro y, preferentemente, Multi-AZ.

### 4.4 Matriz ponderada

La columna “Puntaje” usa la escala 1–5. La columna “Aporte” es el puntaje
multiplicado por el peso; la suma da el resultado final.

| Criterio | Peso | Neon | Aporte | Supabase | Aporte | Railway | Aporte | Render | Aporte | RDS | Aporte |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| C1. Compatibilidad PostgreSQL 17 | 15 % | 5 | 0,75 | 5 | 0,75 | 5 | 0,75 | 5 | 0,75 | 5 | 0,75 |
| C2. Django/psycopg y pooling | 15 % | 4 | 0,60 | 4 | 0,60 | 4 | 0,60 | 4 | 0,60 | 4 | 0,60 |
| C3. Plan gratuito y costo inicial | 15 % | 5 | 0,75 | 4 | 0,60 | 4 | 0,60 | 4 | 0,60 | 2 | 0,30 |
| C4. Capacidad incluida | 10 % | 5 | 0,50 | 3 | 0,30 | 3 | 0,30 | 3 | 0,30 | 4 | 0,40 |
| C5. Límites, pausa y expiración | 10 % | 4 | 0,40 | 2 | 0,20 | 3 | 0,30 | 1 | 0,10 | 4 | 0,40 |
| C6. Respaldo, PITR y recuperación | 10 % | 3 | 0,30 | 2 | 0,20 | 3 | 0,30 | 2 | 0,20 | 4 | 0,40 |
| C7. Seguridad y cumplimiento | 10 % | 4 | 0,40 | 3 | 0,30 | 5 | 0,50 | 5 | 0,50 | 5 | 0,50 |
| C8. Región y latencia hacia Chile | 5 % | 5 | 0,25 | 5 | 0,25 | 2 | 0,10 | 2 | 0,10 | 5 | 0,25 |
| C9. Operación y mantenimiento | 5 % | 4 | 0,20 | 4 | 0,20 | 4 | 0,20 | 4 | 0,20 | 3 | 0,15 |
| C10. Escalabilidad | 3 % | 4 | 0,12 | 4 | 0,12 | 4 | 0,12 | 3 | 0,09 | 5 | 0,15 |
| C11. Portabilidad | 2 % | 5 | 0,10 | 4 | 0,08 | 4 | 0,08 | 4 | 0,08 | 4 | 0,08 |
| **Total** | **100 %** |  | **4,37** |  | **3,60** |  | **3,85** |  | **3,52** |  | **3,98** |

### 4.5 Análisis de sensibilidad

La recomendación de Neon depende de que el costo inicial y la región pesen más
que el SLA y los respaldos. Si se sube el peso de respaldos/PITR a 20 % y se baja
el de costo a 5 %, Neon queda en 4,17 y RDS en 4,18: RDS pasa al primer lugar por
un margen mínimo. Si la clínica exige SLA contractual, HIPAA o PITR de 35 días,
la decisión debe cambiar a RDS Multi-AZ sin depender de la matriz.

También existen escenarios donde Supabase o Railway suben. Si se necesita el
ecosistema Supabase y se paga Pro, el 500 MB y la pausa dejan de ser un problema;
si la aplicación ya está en Railway, el costo de Hobby y la red privada pueden
compensar la falta de región. Ninguno de esos escenarios corresponde al alcance
actual de VetGestión.

---

## 5. Recomendación

### 5.1 Decisión

**Adoptar Neon Free, PostgreSQL 17, región AWS São Paulo (`aws-sa-east-1`), como
servicio de almacenamiento para la Fase 3.1, complementado con `pg_dump` diario
a un almacenamiento externo.**

La decisión es de **documentación y selección**. No se crea la cuenta ni se
migra la base en esta fase.

### 5.2 Justificación

| Motivo | Evidencia |
| --- | --- |
| Compatibilidad real con el esquema | Neon soporta PostgreSQL 14–18, PL/pgSQL, vistas, funciones y disparadores; el proyecto puede usar PG 17 [S3]. |
| Región cercana | São Paulo está disponible y se elige al crear el proyecto [S2]. |
| Costo inicial | Free permanente con 1 GB y 100 CU-horas; no es un trial [S1]. |
| Pooling y conexión Django | PgBouncer incluido; la configuración de Django recomendada usa `CONN_HEALTH_CHECKS` y `DISABLE_SERVER_SIDE_CURSORS` [S5][S8]. |
| Operación baja | El motor lo administra Neon; el equipo no mantiene un servidor PostgreSQL [S1]. |
| Salida | PostgreSQL estándar y `pg_dump` permiten migrar a otro proveedor [S8]. |
| Riesgo controlable | La falta de SLA y la ventana de 6 h se compensan con respaldo externo y una revisión temprana [S1]. |

### 5.3 Condiciones de revisión

La decisión debe revisarse si ocurre cualquiera de estos eventos:

| Disparador | Acción |
| --- | --- |
| La base supera 1 GB o 100 CU-horas/mes de forma sostenida. | Evaluar Neon Launch o RDS; medir costo real. |
| Se exige SLA contractual, Multi-AZ o PITR de más de 7 días. | Migrar a RDS Multi-AZ con instancia no micro. |
| Se exige HIPAA o una certificación contractual. | Neon Scale con BAA o RDS con el acuerdo correspondiente; no usar Free. |
| Se superan 10 usuarios concurrentes o la latencia desde Chile es insuficiente. | Medir; evaluar RDS São Paulo o réplica/región alternativa. |
| La clínica adopta el ecosistema Supabase. | Reevaluar Supabase Pro; no usar Free por la pausa y la falta de backups. |
| La aplicación se despliega en Railway o Render. | Reevaluar el proveedor conjunto; comparar costo total, no solo la base. |
| Neon cambia límites o precios. | Recalcular con las fuentes oficiales y actualizar este documento. |

### 5.4 Alternativas descartadas

| Alternativa | Motivo del descarte |
| --- | --- |
| **Supabase Free** | 500 MB, pausa a los 7 días y sin backups; no es una base de operación [S9][S10]. |
| **Supabase Pro** | $25/mes y ecosistema más amplio del necesario; buena opción si se requiere el resto de la plataforma [S9]. |
| **Railway Free** | $1 de crédito y 0,5 GB de volumen; sin región en Sudamérica [S15][S16]. |
| **Railway Hobby** | Viable si la app también vive en Railway, pero el objetivo actual es solo la base [S15]. |
| **Render Free** | Expira a los 30 días y no tiene backups ni pooling [S20]. |
| **Render pagado** | $6–$19/mes y sin región en Sudamérica; no supera a Neon en este contexto [S21][S22]. |
| **AWS RDS micro** | El SLA excluye las clases Micro; el Free es temporal [S27][S30]. |
| **AWS RDS Multi-AZ** | Es la mejor opción si se exige SLA, pero su costo y operación son mayores [S26][S30]. |
| **PostgreSQL en un VPS** | Requiere administrar sistema operativo, parches, backups y alta disponibilidad; no reduce la carga operativa [S33]. |
| **SQLite o almacenamiento de objetos** | No reemplazan las funciones PL/pgSQL, los disparadores ni las transacciones del dominio. |

---

## 6. Arquitectura objetivo

### 6.1 Diagrama

**Figura 1. Almacenamiento cloud propuesto para VetGestión.**

![Navegador y servidor Django conectados por TLS a Neon en São Paulo, con pooler, conexión directa para migraciones y respaldo externo con pg_dump](../diagramas/almacenamiento_cloud.png)

La figura muestra la aplicación en el equipo de la clínica, la conexión pooled
hacia Neon y la conexión directa reservada para migraciones y `pg_dump`. También
deja explícito que la rama de pruebas no se crea en esta fase y que el respaldo
externo es parte de la arquitectura, no un accesorio.

### 6.2 Componentes

| Componente | Responsabilidad | Estado |
| --- | --- | --- |
| Navegador | Presenta la interfaz y envía las peticiones HTTP. | Actual. |
| Servidor Django | Ejecuta la aplicación, aplica permisos y abre conexiones a la base. | Actual, en `127.0.0.1:8001`. |
| Pooler de Neon | PgBouncer en modo transacción; reutiliza conexiones de la aplicación. | Futuro, incluido en Neon. |
| PostgreSQL 17 | Tablas, vistas, funciones, disparadores y datos. | Futuro, en Neon São Paulo. |
| Rama de pruebas | Clon lógico para pruebas sin tocar producción. | Futura; no creada en Fase 3. |
| Respaldo externo | `pg_dump -Fc` diario fuera de Neon. | Futuro; obligatorio antes de usar datos reales. |

### 6.3 Flujo de conexión

1. El usuario abre la aplicación en el navegador de la clínica.
2. Django recibe la petición y abre una conexión TLS al host pooled de Neon.
3. PgBouncer entrega una conexión del pool a PostgreSQL.
4. Para registrar una cita, `servicios.py` ejecuta `set_config('vetgestion.usuario_id', ..., TRUE)`
   dentro de `transaction.atomic()`; el tercer argumento hace que el valor sea
   local a la transacción [S5].
5. El procedimiento `sp_registrar_cita` valida y escribe; el disparador
   `auditoria_cita` lee `current_setting` y registra la bitácora.
6. La transacción confirma y la conexión vuelve al pool.
7. Las migraciones, `pg_dump` y `pg_restore` usan la conexión directa, no el
   pooler, porque requieren estado de sesión [S8][S12].
8. Un proceso programado ejecuta `pg_dump -Fc` y copia el archivo a un
   almacenamiento externo; la restauración se prueba mensualmente.

### 6.4 Seguridad y roles

| Control | Implementación prevista | Fuente |
| --- | --- | --- |
| Cifrado en tránsito | TLS 1.2/1.3; `sslmode=require` o `verify-full` con CA del proveedor. | [S6][S37] |
| Cifrado en reposo | AES-256 gestionado por el proveedor. | [S6] |
| Rol de aplicación | `vetgestion_app` con DML sobre las tablas del dominio, `SELECT` en vistas y `EXECUTE` en las rutinas; sin `CREATE` sobre el esquema. | [S4][S34] |
| Rol administrativo | Un rol de administración para DDL y migraciones; no se usa en la aplicación. | [S4] |
| Superusuario | Neon no expone el superusuario PostgreSQL; se usa `neon_superuser` para tareas administrativas. | [S3][S4] |
| Bitácora | `INSERT` permitido y `UPDATE`/`DELETE` revocados para `vetgestion_app`. | [S34] |
| Secretos | Variables de entorno; `.env` fuera del repositorio. | [S33] |
| Red | TLS y contraseña fuerte; IP Allow/PrivateLink no forman parte de Free. | [S1][S6] |
| Auditoría | Bitácora de la aplicación y logs del proveedor; retención limitada en Free. | [S1] |

**Configuración prevista para Fase 3.1, no aplicada ahora:**

| Variable/opción | Valor previsto | Motivo |
| --- | --- | --- |
| `POSTGRES_HOST` | Host pooled de Neon | Tráfico normal de la aplicación. |
| `POSTGRES_PORT` | Puerto indicado por Neon | No se asume 5432. |
| `POSTGRES_DB` | Base creada para VetGestión | Evitar usar una base compartida. |
| `POSTGRES_USER` | `vetgestion_app` | Mínimo privilegio. |
| `POSTGRES_PASSWORD` | Secreto generado y rotado | No se versiona. |
| `OPTIONS` | `sslmode: require` o `verify-full` | Cifrado y verificación. |
| `DISABLE_SERVER_SIDE_CURSORS` | `True` | Compatibilidad con PgBouncer en modo transacción. |
| `CONN_HEALTH_CHECKS` | `True` | Evitar conexiones muertas tras scale-to-zero. |
| `CONN_MAX_AGE` | `60` o `0` | La guía de Neon acepta 0 o un valor con health checks [S5]. |

> Esta tabla es una especificación futura. No se modificó `settings.py` ni
> ningún archivo `.env` en esta fase.

### 6.5 Respaldos y recuperación

| Proveedor | Respaldo incluido | Recuperación | Complemento necesario |
| --- | --- | --- | --- |
| Neon Free | Historial de 6 h/1 GB; 1 snapshot manual | Restauración dentro de la ventana | `pg_dump` diario externo [S1] |
| Neon Launch | Historial hasta 7 días; snapshots programados | PITR dentro de la ventana | Copia externa para retención larga [S1] |
| Supabase Free | Sin backups | Exportación manual | `pg_dump`/CLI [S9][S13] |
| Supabase Pro | Backups diarios 7 días | Restauración diaria; PITR add-on | PITR si se exige RPO bajo [S9][S13] |
| Railway | Backups de volumen 6/27/89 días; PITR ~4 semanas | Restauración según ventana | Copia externa [S17][S18] |
| Render | Free sin backups; pagado PITR 3/7 días | PITR en planes pagados | Copia externa [S24] |
| AWS RDS | Backups automatizados y PITR | Restauración a un punto | Copia externa y Multi-AZ [S31] |

**Objetivo de VetGestión:** respaldo completo diario con `pg_dump -Fc`, retención
local de 7 días y copia semanal externa, siguiendo el plan de mantención
existente. La ventana de 6 h de Neon Free mejora la recuperación reciente, pero
no reemplaza la retención de 7 días ni la copia externa.

| Parámetro | Valor de trabajo | Estado |
| --- | --- | --- |
| RPO | ≤ 24 horas | **Pendiente de confirmación** |
| RTO | ≤ 4 horas | **Pendiente de confirmación** |
| Retención local | 7 días | Propuesta basada en `docs/05_mantencion.md` |
| Copia externa | Semanal | Propuesta basada en `docs/05_mantencion.md` |
| Prueba de restauración | Mensual | Propuesta basada en `docs/05_mantencion.md` |

### 6.6 Operación y monitoreo

| Aspecto | Práctica propuesta |
| --- | --- |
| Almacenamiento | Revisar semanalmente el consumo; alertar al 70 % de 1 GB. |
| Compute | Revisar CU-horas; si se acerca a 100, evaluar Launch o reducir uso. |
| Conexiones | Revisar conexiones activas y esperas del pooler; ajustar `CONN_MAX_AGE`. |
| Errores | Revisar logs de Django y del proveedor; no exponer errores técnicos al usuario. |
| Respaldos | Verificar que el `pg_dump` diario exista; probar restauración mensual. |
| Seguridad | Rotar la contraseña de `vetgestion_app`; no compartir credenciales. |
| Costos | Revisar límites y precios antes de contratar; no asumir que el Free es permanente en el largo plazo. |
| Mantenimiento | Aplicar cambios de esquema con scripts versionados y probar en una rama antes de producción. |

---

## 7. Plan futuro de implementación (Fase 3.1)

> **Estado: no ejecutado.** Esta sección describe lo que se haría después de
> aprobar la Fase 3. No se creó ninguna cuenta ni se ejecutó ningún comando
> contra la nube.

### 7.1 Actividades

| # | Actividad | Resultado esperado | Estado |
| --- | --- | --- | --- |
| 1 | Crear el proyecto Neon en São Paulo con PostgreSQL 17. | Proyecto y base disponibles. | Pendiente |
| 2 | Crear la base `vetgestion` y los roles administrativos. | Base separada de otros proyectos. | Pendiente |
| 3 | Crear `vetgestion_app` con mínimo privilegio. | Rol sin `CREATE` y sin superusuario. | Pendiente |
| 4 | Exportar la base local con `pg_dump -Fc`. | Respaldo restaurable. | Pendiente |
| 5 | Restaurar en Neon usando conexión directa. | Datos y esquema completos. | Pendiente |
| 6 | Aplicar `bd/04_permisos.sql` y verificar privilegios. | Permisos equivalentes a los locales. | Pendiente |
| 7 | Configurar variables de entorno en el equipo de la aplicación. | Django conectado a Neon. | Pendiente |
| 8 | Ejecutar la suite completa de pruebas. | Suite en `OK`. | Pendiente |
| 9 | Medir una restauración y documentar RPO/RTO reales. | Tiempos verificados. | Pendiente |
| 10 | Definir ventana de corte y rollback. | Plan de reversión probado. | Pendiente |

### 7.2 Criterios de aceptación

| Criterio | Verificación |
| --- | --- |
| Esquema completo | 12 tablas, 2 vistas, 10 índices, 6 funciones y 2 disparadores. |
| Rol de aplicación | `vetgestion_app` no puede crear objetos en `public`; la bitácora no admite `UPDATE` ni `DELETE`. |
| Conexión pooled | Django funciona con el host pooled y `DISABLE_SERVER_SIDE_CURSORS=True`. |
| Conexión directa | `pg_dump` y las migraciones funcionan por la conexión directa. |
| Auditoría | Una cita registrada deja el usuario correcto en `bitacora`. |
| Pruebas | La suite existente termina en `OK` contra la base cloud. |
| Respaldo | Un `pg_dump` se restaura en una base de prueba. |
| Seguridad | No hay credenciales en el repositorio; TLS está activo. |
| Rollback | La base local sigue disponible y el corte puede revertirse. |

### 7.3 Rollback

Antes del corte se conserva la base local y un `pg_dump` verificado. Si la
restauración o las pruebas fallan, la aplicación vuelve a `127.0.0.1:5433` sin
cambiar el código de dominio. El rollback no requiere borrar la base cloud; se
desactiva el uso y se conserva como evidencia hasta cerrar la incidencia.

### 7.4 Lo que no se hará en Fase 3.1 sin una nueva aprobación

- mover la aplicación a un proveedor cloud;
- crear una rama de pruebas permanente;
- activar PITR pagado;
- contratar un plan de pago;
- cambiar el dominio o el puerto 8001;
- modificar `docs/01_instalacion.md` o los scripts SQL existentes.

---

## 8. Riesgos y mitigaciones

| Riesgo | Probabilidad | Impacto | Mitigación |
| --- | --- | --- | --- |
| El plan Free supera 1 GB o 100 CU-horas. | Media | Alto | Monitorear consumo; evaluar Launch; archivar datos históricos si corresponde. |
| Scale-to-zero cierra conexiones y Django reutiliza una conexión muerta. | Media | Medio | `CONN_HEALTH_CHECKS=True`; `CONN_MAX_AGE=60` o `0`; reintento controlado [S5]. |
| PgBouncer en modo transacción pierde estado de sesión. | Media | Alto | `set_config(..., TRUE)` dentro de la transacción; conexión directa para migraciones y `pg_dump` [S8]. |
| El pooler no soporta `SET` de sesión ni cursores con hold. | Media | Medio | No usar estado de sesión; `DISABLE_SERVER_SIDE_CURSORS=True` [S5][S8]. |
| La ventana de recuperación de 6 h es insuficiente. | Media | Alto | `pg_dump` diario externo; probar restauración; evaluar Launch si se exige PITR. |
| No hay superusuario PostgreSQL. | Alta | Medio | Usar `neon_superuser` para administración y un rol de aplicación limitado [S3][S4]. |
| El SLA no está incluido en Free. | Alta | Alto | Aceptar para etapa inicial; migrar a RDS Multi-AZ si se exige contrato [S30]. |
| La región no se puede cambiar después de crear el proyecto. | Alta | Medio | Elegir São Paulo desde el inicio; migrar con dump si cambia [S2]. |
| Dependencia del proveedor. | Media | Medio | PostgreSQL estándar, `pg_dump` y scripts versionados; evitar funciones propietarias [S8]. |
| `TEST.TEMPLATE` no existe en el cloud. | Alta | Medio | Crear una base o rama de pruebas separada en Fase 3.1; no ejecutar tests contra producción. |
| La auditoría pierde el usuario si `set_config` no es transaccional. | Baja | Alto | Mantener `transaction.atomic()` y probar el valor en `bitacora` [S5]. |
| Credenciales expuestas. | Baja | Alto | `.env` fuera del repositorio; rotación; no incluir secretos en capturas ni documentos [S33]. |
| Costo sorpresa al escalar. | Media | Medio | Revisar precios; definir umbral; no habilitar pagos automáticos sin aprobación. |
| Datos clínicos sensibles en un plan sin certificación contractual. | Media | Alto | No usar datos reales hasta confirmar requisitos; evaluar RDS/Neon Scale con acuerdos [S7]. |

---

## 9. Decisiones y supuestos

### 9.1 Decisiones registradas

| ID | Decisión | Justificación |
| --- | --- | --- |
| D1 | Usar PostgreSQL gestionado, no SQLite ni almacenamiento de objetos. | El dominio depende de PL/pgSQL, disparadores y transacciones. |
| D2 | Recomendar Neon Free para la etapa inicial. | Mejor relación compatibilidad/costo/región en el contexto actual [S1][S2]. |
| D3 | Usar la región AWS São Paulo. | Menor latencia hacia Chile y región disponible [S2]. |
| D4 | Usar PostgreSQL 17. | Es la versión local y está soportada por Neon [S3]. |
| D5 | Usar conexión pooled para la aplicación y directa para migraciones/`pg_dump`. | Evita el agotamiento de conexiones y respeta las limitaciones de PgBouncer [S8]. |
| D6 | Mantener un `pg_dump` diario externo. | La ventana de 6 h de Neon Free no cubre la retención requerida [S1]. |
| D7 | Crear `vetgestion_app` con mínimo privilegio. | Reduce el impacto de una inyección o de una credencial comprometida [S34]. |
| D8 | No implementar nada en la Fase 3. | El alcance es seleccionar y documentar, no migrar [según instrucción del proyecto]. |
| D9 | No modificar `settings.py`, `.env`, SQL ni la base local. | La implementación corresponde a la Fase 3.1. |
| D10 | Reevaluar RDS si se exige SLA, Multi-AZ o PITR extendido. | Es la alternativa con mayor garantía operativa [S30][S31]. |

### 9.2 Supuestos pendientes de confirmación

Estos supuestos se usaron para dimensionar y comparar. **No están confirmados por
la clínica** y deben validarse antes de la Fase 3.1.

| ID | Supuesto | Valor de trabajo | Estado | Impacto si cambia |
| --- | --- | --- | --- | --- |
| A1 | Crecimiento de la base | < 250 MB en 5 años | **Pendiente** | Si supera 1 GB, Neon Free no alcanza; evaluar Launch o RDS. |
| A2 | Usuarios concurrentes | 1–3 | **Pendiente** | Si son más de 10, revisar conexiones, compute y plan. |
| A3 | Horario de uso | 09:00–19:00 | **Pendiente** | Si es 24/7, el consumo de CU-horas y la disponibilidad cambian. |
| A4 | RPO/RTO | RPO ≤ 24 h; RTO ≤ 4 h | **Pendiente** | Si se exige RPO de minutos, evaluar PITR pagado o RDS. |

También se usa ~40 MB como volumen actual estimado. No se midió en esta fase y
no debe tratarse como un dato definitivo.

---

## 10. Alcance documental y archivos

### 10.1 Archivos creados

| Archivo | Propósito |
| --- | --- |
| `docs/08_fase_3_almacenamiento_cloud.md` | Este documento de selección y decisión. |
| `diagramas/almacenamiento_cloud.puml` | Fuente PlantUML del diagrama objetivo. |
| `diagramas/almacenamiento_cloud.png` | Diagrama renderizado y revisado visualmente. |

### 10.2 Archivos modificados

| Archivo | Cambio |
| --- | --- |
| `README.md` | Se agregó el enlace a la Fase 3 en la tabla de documentación. |

### 10.3 Archivos no modificados

No se modificaron `docs/01_instalacion.md`, `SEGURIDAD.md`, `docs/02` a `docs/07`,
`app/vetgestion_project/settings.py`, `app/.env`, `app/.env.example`, archivos
Python, scripts SQL, plantillas DOCX, informes, capturas, pruebas ni credenciales.

Tampoco se creó una cuenta cloud, no se ejecutó SQL contra un servicio cloud y no
se alteró PostgreSQL local ni el puerto 8001.

---

## 11. Fuentes oficiales

Todas las consultas se realizaron el **30/10/2026**. Los precios y límites pueden
cambiar; deben verificarse antes de contratar.

| ID | Proveedor | URL | Dato respaldado | Fecha |
| --- | --- | --- | --- | --- |
| S1 | Neon | https://neon.com/pricing | Free $0; 1 GB/proyecto y 20 GB por cuenta; 100 CU-h/proyecto/mes; 10 ramas; 5 GB egress; historial 6 h/1 GB; 1 snapshot manual; Launch $0,106/CU-h y $0,35/GB-mes; SLA solo Scale. | 30/10/2026 |
| S2 | Neon | https://neon.com/docs/introduction/regions | AWS São Paulo `aws-sa-east-1`; la región se fija al crear el proyecto. | 30/10/2026 |
| S3 | Neon | https://neon.com/docs/reference/compatibility | PostgreSQL 14–18; sin superusuario; `neon_superuser`; el contexto de sesión se pierde al suspenderse el compute. | 30/10/2026 |
| S4 | Neon | https://neon.com/docs/manage/roles | Roles; privilegios de `neon_superuser`; roles creados por SQL no reciben esa membresía automáticamente. | 30/10/2026 |
| S5 | Neon | https://neon.com/docs/guides/django | `psycopg3`; `sslmode`; `DISABLE_SERVER_SIDE_CURSORS`; `CONN_HEALTH_CHECKS`; `CONN_MAX_AGE`. | 30/10/2026 |
| S6 | Neon | https://neon.com/docs/security/security-overview | TLS 1.2/1.3; AES-256 en reposo; `verify-full`; proxy; sin superusuario. | 30/10/2026 |
| S7 | Neon | https://neon.com/docs/security/compliance | SOC 2 Type 1/2, SOC 3, ISO 27001 e ISO 27701; HIPAA en Scale; no PCI DSS. | 30/10/2026 |
| S8 | Neon | https://neon.com/docs/connect/connection-pooling | PgBouncer en modo transacción; 10 000 conexiones de cliente; conexión directa para migraciones y `pg_dump`; límites de estado de sesión. | 30/10/2026 |
| S9 | Supabase | https://supabase.com/pricing | Free: 500 MB, 2 proyectos activos, pausa tras 7 días, 5 GB egress, sin backups; Pro $25/mes, 8 GB, backups 7 días; SOC 2/ISO desde Team. | 30/10/2026 |
| S10 | Supabase | https://supabase.com/docs/guides/platform/free-project-pausing | Pausa por inactividad de 7 días; restauración hasta 1 año. | 30/10/2026 |
| S11 | Supabase | https://supabase.com/docs/guides/platform/regions | Región São Paulo `sa-east-1`. | 30/10/2026 |
| S12 | Supabase | https://supabase.com/docs/guides/database/connecting-to-postgres | Pooler en modo transacción; conexión directa para migraciones/`pg_dump`; IPv6 por defecto y add-on IPv4. | 30/10/2026 |
| S13 | Supabase | https://supabase.com/docs/guides/platform/backups | Backups diarios en Pro/Team/Enterprise; Free sin backups; PITR como add-on. | 30/10/2026 |
| S14 | Supabase | https://supabase.com/docs/guides/platform/migrating-and-upgrading-projects | Proyectos y actualización a PostgreSQL 17. | 30/10/2026 |
| S15 | Railway | https://docs.railway.com/pricing/plans | Free $0/mes con $1 de crédito; Hobby $5/mes con $5 de consumo incluido; Free 0,5 GB de volumen; Hobby 5 GB; datos eliminados 30 días después del vencimiento. | 30/10/2026 |
| S16 | Railway | https://docs.railway.com/deployments/regions | Regiones EE. UU., Europa y Singapur; sin Sudamérica. | 30/10/2026 |
| S17 | Railway | https://docs.railway.com/databases/postgresql | PostgreSQL gestionado; backups y PITR opcionales; pooling. | 30/10/2026 |
| S18 | Railway | https://docs.railway.com/enterprise/security | TLS 1.2/1.3; AES-256; SOC 2 Type II; backups 6/27/89 días; PITR ~4 semanas; HIPAA en Enterprise. | 30/10/2026 |
| S19 | Railway | https://docs.railway.com/databases/postgresql-ha | Versiones soportadas de PostgreSQL 14–18. | 30/10/2026 |
| S20 | Render | https://render.com/docs/free | Free Postgres 1 GB, 256 MB RAM, 100 conexiones; expira a los 30 días; 14 días de gracia; sin backups ni pooling; una base Free por workspace. | 30/10/2026 |
| S21 | Render | https://render.com/pricing | Postgres pagado $6/mes (256 MB) y $19/mes (1 GB); PITR 3/7 días; SOC 2/ISO; SLA contractual en Enterprise. | 30/10/2026 |
| S22 | Render | https://render.com/docs/regions | Regiones Oregón, Ohio, Virginia, Frankfurt y Singapur; sin Sudamérica. | 30/10/2026 |
| S23 | Render | https://render.com/docs/postgresql-upgrading | PostgreSQL 13–18 con soporte completo. | 30/10/2026 |
| S24 | Render | https://render.com/docs/postgresql-backups | PITR solo en bases pagadas; 3 días Hobby y 7 días Pro; Free sin backups lógicos. | 30/10/2026 |
| S25 | Render | https://render.com/docs/postgresql-connection-pooling | PgBouncer en modo transacción; pooling no disponible en Free. | 30/10/2026 |
| S26 | AWS | https://aws.amazon.com/rds/postgresql/pricing/ | Precios on-demand de RDS for PostgreSQL. | 30/10/2026 |
| S27 | AWS | https://aws.amazon.com/rds/free/ | Free plan para cuentas nuevas: $100 + hasta $100 de créditos y hasta 6 meses; db.t3.micro y db.t4g.micro. | 30/10/2026 |
| S28 | AWS | https://aws.amazon.com/free/legacy/ | Free Tier legacy de 12 meses. | 30/10/2026 |
| S29 | AWS | https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/Appendix.PostgreSQL.CommonDBATasks.Roles.rds_superuser.html | Rol `rds_superuser`; el usuario `postgres` es `NOSUPERUSER` con `CREATEDB` y `CREATEROLE`. | 30/10/2026 |
| S30 | AWS | https://aws.amazon.com/rds/sla/ | SLA Multi-AZ 99,95 % y Single-AZ 99,5 %; las clases Micro quedan excluidas. | 30/10/2026 |
| S31 | AWS | https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_WorkingWithAutomatedBackups.html | Backups automatizados y PITR con retención configurable. | 30/10/2026 |
| S32 | AWS | https://aws.amazon.com/rds/faqs/ | Cifrado, KMS, TLS, VPC y características de seguridad de RDS. | 30/10/2026 |
| S33 | Django | https://docs.djangoproject.com/en/5.2/ref/databases/ | `CONN_MAX_AGE`, `CONN_HEALTH_CHECKS` y cursores del lado del servidor. | 30/10/2026 |
| S34 | PostgreSQL | https://www.postgresql.org/docs/current/sql-createrole.html | Atributos y privilegios de los roles PostgreSQL. | 30/10/2026 |
| S35 | AWS | https://aws.amazon.com/about-aws/global-infrastructure/regions_az/ | Región AWS São Paulo disponible. | 30/10/2026 |
| S36 | AWS | https://aws.amazon.com/rds/postgresql/ | RDS for PostgreSQL y versiones disponibles. | 30/10/2026 |
| S37 | Neon | https://neon.com/docs/connect/connect-securely | Conexión segura con `verify-full` y CA. | 30/10/2026 |

### 11.1 Documentos internos consultados

- `README.md`: estructura, alcance y estado del proyecto.
- `docs/03_base_de_datos.md`: tablas, vistas, índices, funciones y permisos.
- `docs/05_mantencion.md`: respaldo diario, copia semanal y prueba mensual.
- `docs/07_fase_1_arquitectura.md`: capas, MVT y estilo documental.
- `SEGURIDAD.md`: controles y riesgos abiertos.
- `bd/03_procedimientos_almacenados.sql` y `bd/04_permisos.sql`: rutinas,
  disparadores y privilegios.
- `app/vetgestion_project/settings.py` y `app/vetgestion/servicios.py`: conexión
  y uso de `set_config`.
- `diagramas/almacenamiento_cloud.puml` y `.png`: diagrama de esta fase.

---

## 12. Retroalimentación del docente

> **Sección pendiente.** Se completa después de la revisión de esta fase.

| Fecha | Retroalimentación | Respuesta o cambio realizado |
| --- | --- | --- |
| | | |
| | | |

---

## 13. Control de cambios

| Fecha | Versión | Cambio | Autor |
| --- | --- | --- | --- |
| 30/10/2026 | 1.0 | Creación del documento de selección de almacenamiento cloud, comparativa, recomendación, arquitectura objetivo y fuentes oficiales. | Sebastián Bardi |
