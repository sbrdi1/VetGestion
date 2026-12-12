# VetGestión — Sistema de gestión de la Clínica Veterinaria 5 de Abril

**Proyecto:** TIHI42 · Unidad 2 · Ingeniería de Software
**Autor:** Sebastián Bardi · Analista Programador
**Docente:** Patricio Araya
**Cliente:** Marita Muñoz (encargada de la clínica)
**Entrega ES4:** 12/12/2026

## Estado de cierre ES4

La aplicación se comprobó localmente con **129 pruebas automáticas** (102 previas + 27 nuevas), base independiente y navegador Chromium. Resultados vigentes: [`docs/10_cierre_es4.md`](docs/10_cierre_es4.md) y `pruebas/es4/`. La evidencia anterior de 46 pruebas se conserva como histórica. Se comprobó además una carrera de dos conexiones PostgreSQL: solo una reserva del mismo bloque persistió.

**Cris debe realizar el despliegue:** [`deploy/README_DESPLIEGUE.md`](deploy/README_DESPLIEGUE.md). No existe todavía una URL VPS verificada. Informe actualizado en `informes/Informe_Evaluacion_Sumativa_4_VetGestion.docx` y `.pdf`; la versión anterior se conserva en `informes/anteriores/`.

---

## 1. Propósito

VetGestión reemplaza el cuaderno de anotaciones y las planillas sueltas de la
Clínica Veterinaria 5 de Abril por un sistema web que ordena el ciclo completo
de la atención: registro de propietarios y mascotas, agenda de citas, ficha
clínica con atenciones y vacunas, reportes administrativos y bitácora de
auditoría.

## 2. Roles y permisos

| Rol | Puede hacer |
| --- | --- |
| Recepción | Registrar y buscar propietarios y mascotas, agendar, confirmar y cancelar citas, cambiar estados de una cita. |
| Veterinario | Todo lo anterior más registrar atenciones clínicas, aplicar vacunas y consultar la ficha clínica. |
| Administrador | Acceso total: ficha clínica, reportes, administración de usuarios y auditoría. |

Ninguna vista expone una operación de borrado. El detalle completo de la matriz
está en [`SEGURIDAD.md`](SEGURIDAD.md) y su fuente de verdad es
`app/vetgestion/permisos.py`.

Los permisos se aplican en tres niveles: control de sesión y de rol en la vista,
ocultamiento de opciones según el rol en las plantillas y base de datos, donde el
rol `vetgestion_app` no tiene permiso de creación ni modificación del esquema y
solo ejecuta las rutinas que se declaran en `bd/04_permisos.sql`.

## 3. Estructura de la entrega

```
VetGestion_U2/
├── app/                     Código fuente Django
│   ├── vetgestion_project/  Configuración del proyecto (settings, urls)
│   ├── vetgestion/          Aplicación de dominio
│   │   ├── models.py        Modelos (mapeo de la base de datos)
│   │   ├── servicios.py     Capa de servicios y acceso a procedimientos
│   │   ├── permisos.py      Matriz de roles y decoradores de autorización
│   │   ├── forms.py         Formularios y validaciones
│   │   ├── views.py         Controladores y control de acceso
│   │   ├── templates/       Interfaces HTML con Bootstrap 5
│   │   ├── static/          Bootstrap 5 y hoja de estilos propia
│   │   ├── tests/           Pruebas automáticas (129 casos)
│   │   └── migrations/      Migraciones del esquema
│   ├── .env                 Configuración local (no se entrega)
│   └── requirements.txt     Dependencias de Python
├── bd/                      Scripts SQL ejecutables en orden
│   ├── 00_creacion_base.sql
│   ├── 01_esquema.sql
│   ├── 02_datos_prueba.sql
│   ├── 03_procedimientos_almacenados.sql
│   └── 04_permisos.sql
├── diagramas/               Fuentes PlantUML (.puml) y PNG de las figuras
├── docs/                    Documentación técnica y manual de usuario
├── pruebas/                 Evidencia de ejecución de pruebas
├── capturas/app/            Capturas reales de la aplicación
├── informes/                Informes ES1, ES3 y ES4
├── plantillas/              Plantillas oficiales de la institución
└── SEGURIDAD.md             Estándares de seguridad, matriz y riesgos abiertos
```

## 4. Puesta en marcha rápida

```powershell
cd app
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env      # ajustar credenciales
python manage.py inicializar_bd --demo  # SOLO sobre una base nueva y vacía
python manage.py runserver 127.0.0.1:8001
```

`inicializar_bd` instala esquema SQL, migraciones `--fake-initial`, relaciones internas, rutinas y catálogos. Rechaza bases con tablas y no borra objetos. El indicador `--demo` es exclusivo de desarrollo. Para bases existentes use `migrate`, con respaldo previo. El procedimiento VPS completo está en [`deploy/INSTALACION_VPS.md`](deploy/INSTALACION_VPS.md).

La aplicación queda disponible en <http://127.0.0.1:8001/>.

> El puerto 8001 es el que se usó en esta máquina porque el 8000 ya estaba
> ocupado por otro servidor local. Para volver al puerto por defecto:
> `python manage.py runserver` y cambie las dos URLs por
> <http://127.0.0.1:8000/>.

Detalle completo en [`docs/01_instalacion.md`](docs/01_instalacion.md).

## 5. Base de datos

PostgreSQL 17 con el script `bd/01_esquema.sql` normalizado hasta tercera forma
normal: 12 tablas del dominio, 2 vistas de apoyo, 10 índices propios, 6
procedimientos almacenados y 3 disparadores (el tercero protege la agenda en ES4).

- Procedimientos: agenda de citas, disponibilidad del profesional, historial de
  mascota, resumen clínico, vacunas por vencer y búsqueda de mascotas.
- Disparadores: bitácora de citas, mascota activa al registrar atención e integridad
  de agenda con bloqueo por profesional. Esta última protege también edición,
  reactivación y reservas simultáneas. Las fechas clínicas usan America/Santiago.
- Seguridad: la aplicación accede con el rol `vetgestion_app`, que no tiene
  permiso de creación ni modificación del esquema. Puede leer y escribir en las
  tablas del dominio y ejecutar las rutinas declaradas, sin acceso a otras bases
  de datos ni a los objetos del sistema. La tabla `bitacora` es de solo agregado:
  la aplicación inserta cada movimiento, pero no puede modificarlo ni borrarlo.

Detalle en [`docs/03_base_de_datos.md`](docs/03_base_de_datos.md).

## 6. Pruebas

129 pruebas automáticas cubren esquema, procedimientos, disparadores, permisos
por rol, formularios, flujos completos y los controles de seguridad.

```powershell
python tools/preparar_qa.py
python tools/es4_checks.py final
```

Resultado ES4: **129 ejecutadas, 129 aprobadas, 0 fallidas, 0 errores y 0 omitidas**, ver [`pruebas/es4/final.txt`](pruebas/es4/final.txt). `tools/preparar_qa.py` requiere rol local de QA con CREATEDB; no concederlo al rol de ejecución VPS.
Detalle en [`docs/04_pruebas.md`](docs/04_pruebas.md).

## 7. Documentación

| Documento | Contenido |
| --- | --- |
| [`SEGURIDAD.md`](SEGURIDAD.md) | Estándares de seguridad: matriz de roles, validaciones, riesgos abiertos. |
| [`docs/01_instalacion.md`](docs/01_instalacion.md) | Instalación local, despliegue en la nube y variables de entorno. |
| [`docs/02_manual_usuario.md`](docs/02_manual_usuario.md) | Manual de usuario por rol. |
| [`docs/03_base_de_datos.md`](docs/03_base_de_datos.md) | Modelo de datos, normalización, procedimientos y permisos. |
| [`docs/04_pruebas.md`](docs/04_pruebas.md) | Plan de pruebas, estrategia y resultados. |
| [`docs/05_mantencion.md`](docs/05_mantencion.md) | Plan de mantención y protocolos. |
| [`docs/06_arquitectura.md`](docs/06_arquitectura.md) | Clases del proyecto y decisiones técnicas. |
| [`docs/07_fase_1_arquitectura.md`](docs/07_fase_1_arquitectura.md) | Fase 1: patrones de arquitectura (capas, MVT, cliente-servidor). |
| [`docs/08_fase_3_almacenamiento_cloud.md`](docs/08_fase_3_almacenamiento_cloud.md) | Fase 3: selección del almacenamiento cloud (Neon Free, PostgreSQL 17). |
| [`docs/09_fase_4_plan_pruebas.md`](docs/09_fase_4_plan_pruebas.md) | Fase 4: plan de pruebas, matriz de trazabilidad, estrategias y hallazgos. |
| [`docs/10_cierre_es4.md`](docs/10_cierre_es4.md) | Resultados vigentes, defectos corregidos y límites de verificación. |
| [`docs/11_trazabilidad_es4.md`](docs/11_trazabilidad_es4.md) | 10 historias y 30 criterios con prueba/evidencia. |
| [`docs/12_documentacion_tecnica_es4.md`](docs/12_documentacion_tecnica_es4.md) | Inventario actual de clases, campos, servicios y permisos. |
| [`docs/13_mantencion_es4.md`](docs/13_mantencion_es4.md) | Cuatro tipos de mantención y protocolo de modificaciones. |
| [`docs/14_exposicion_es4.md`](docs/14_exposicion_es4.md) | Guion de exposición y aceptación pendiente. |
| [`docs/15_registro_avance_es4.md`](docs/15_registro_avance_es4.md) | Avance por fases y estado de la instancia local habitual. |
| [`deploy/README_DESPLIEGUE.md`](deploy/README_DESPLIEGUE.md) | Punto de entrada para Cris y manual VPS de 17 pasos. |

Los PDF complementarios están en `docs/pdf/`. Los dos paquetes finales están en `dist/`, junto con SHA-256 y `VERIFICACION_ENTREGABLES.json`.

## 8. Cuentas de demostración

| Rol | Usuario | Contraseña |
| --- | --- | --- |
| Recepción | `recepcion` | `Recepcion2026*` |
| Veterinario | `veterinario` | `Veterinario2026*` |
| Administrador | `admin` | `Admin2026*` |

En producción estas cuentas deben eliminarse y crearse usuarios reales.
