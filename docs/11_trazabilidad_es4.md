# Matriz de trazabilidad ES4 — 10 historias / 30 criterios

Fuente: tablas de criterios del plan anterior, basadas en la Sumativa 1. Se mantiene el inventario original; RF02/usuarios y auditoría se registran como requisitos adicionales, no como historias nuevas.

| ID | Criterio | Prueba o método | Resultado técnico | Evidencia |
| --- | --- | --- | --- | --- |
| HU01-CA1 | Rechaza credenciales incorrectas | test_credenciales_invalidas_no_inician_sesion | Verificado localmente | Suite |
| HU01-CA2 | Usuario válido accede al panel | test_sesion_iniciada_llega_al_panel | Verificado localmente | Suite/navegador |
| HU01-CA3 | Logout bloquea pantallas privadas | test_hu01_ca3_logout_bloquea_acceso | Verificado localmente | Suite/navegador |
| HU02-CA1 | Nombre y teléfono obligatorios | test_hu02_ca1_campos_obligatorios | Verificado localmente | Suite/formularios |
| HU02-CA2 | Formato de correo y teléfono | test_hu02_ca2_correo_y_telefono_invalidos | Verificado localmente | Suite |
| HU02-CA3 | Consultar y actualizar propietario | test_hu02_ca3_actualiza_y_consulta | Verificado localmente | Suite |
| HU03-CA1 | Propietario existente | test_hu03_ca1_rechaza_propietario_inexistente | Verificado localmente | Suite |
| HU03-CA2 | Nombre, especie y propietario obligatorios | test_hu03_ca2_campos_obligatorios | Verificado localmente | Suite/formularios |
| HU03-CA3 | Editar sin perder historial | test_hu03_ca3_edicion_conserva_historial | Verificado localmente | Suite |
| HU04-CA1 | Buscar por nombre, propietario o microchip | test_hu04_ca1_busqueda_nombre_propietario_microchip | Verificado localmente | Suite |
| HU04-CA2 | Respuesta en máximo tres segundos | 60 búsquedas, 3 sesiones concurrentes; 20 por rol | Verificado localmente | navegador.json, alcance local |
| HU04-CA3 | Abrir ficha desde resultado | test_hu04_ca3_enlace_resultado_abre_ficha | Verificado localmente | Suite; rol autorizado |
| HU05-CA1 | Mascota, profesional, fecha, hora y motivo | test_hu05_ca1_rechaza_campos_faltantes / test_agenda_una_cita_disponible | Verificado localmente | Suite |
| HU05-CA2 | Evita horarios solapados | test_rechaza_una_cita_con_horario_solapado y dos conexiones competidoras | Verificado localmente | Suite/concurrencia.json |
| HU05-CA3 | Cita futura visible al guardar | test_hu05_ca3_cita_futura_visible_inmediatamente | Verificado localmente | Suite/cita_futura_visible.png |
| HU06-CA1 | Reagendar a un bloque libre | test_hu06_ca1_reagenda_y_libera_bloque_anterior | Verificado localmente | Suite |
| HU06-CA2 | Confirmación antes de cancelar | test_hu06_ca2_ca3_cancelacion_exige_confirmacion_y_muestra_estado | Verificado localmente | Suite/navegador |
| HU06-CA3 | Nuevo estado visible en agenda | test_hu06_ca2_ca3_cancelacion_exige_confirmacion_y_muestra_estado | Verificado localmente | Suite/navegador |
| HU07-CA1 | Historial desde atención más reciente | test_historial_consolida_atenciones_y_vacunas | Verificado localmente | Suite |
| HU07-CA2 | Diagnóstico y fecha obligatorios | test_hu07_ca2_diagnostico_y_fecha_obligatorios | Verificado localmente | Suite/formularios |
| HU07-CA3 | Vínculo a mascota y profesional | test_la_atencion_se_guarda_en_la_mascota_de_la_url / test_el_veterinario_no_puede_registrar_a_nombre_de_otro_profesional | Verificado localmente | Suite |
| HU08-CA1 | Vacuna, aplicación y próxima dosis | test_registra_una_vacuna_con_proxima_dosis | Verificado localmente | Suite |
| HU08-CA2 | Vacuna concreta visible en ficha | test_hu08_ca2_datos_vacuna_en_ficha | Verificado localmente | Suite |
| HU08-CA3 | Alertas en límites 0, 30 y 31 días | test_hu08_ca3_limites_cero_treinta_treintayuno | Verificado localmente | Suite |
| HU09-CA1 | Filtrar período inclusivo | test_hu09_ca1_ca2_periodo_y_totales_controlados | Verificado localmente | Suite |
| HU09-CA2 | Totales de mascotas y atenciones | test_hu09_ca1_ca2_periodo_y_totales_controlados | Verificado localmente | Suite |
| HU09-CA3 | Reportes solo con permiso | test_recepcion_no_accede_a_los_reportes / PruebaAutorizacionPorRol | Verificado localmente | Suite 403 |
| HU10-CA1 | Funciones principales desde 360 px | 40 verificaciones de ancho; 360, 390, 768 y 1440 px | Verificado localmente | navegador.json/capturas |
| HU10-CA2 | Obligatorios y errores visibles | 6 formularios renderizados con envío inválido | Verificado localmente | formularios.json/errores_usuario.png |
| HU10-CA3 | Menús, botones y colores consistentes | Inspección visual de capturas, base y patrón Bootstrap compartidos | Verificado localmente | contacto_pantallas.jpg y capturas originales |

Resultado: 30 criterios con verificación técnica local. Esto no equivale a aceptación firmada de la clienta, certificación de concurrencia ni validación VPS. HU04-CA2 se limita al dataset/medición descritos en el cierre; HU10 se verificó en Chromium, no en todos los navegadores. La consistencia visual se acompaña de capturas que deben revisarse antes de publicar.

RF02: alta administrativa, contraseña robusta/duplicados, hash, perfil veterinario y denegación a otros roles, probados en test_es4.py. Auditoría y CSRF: test_seguridad.py y test_servicios.py.
