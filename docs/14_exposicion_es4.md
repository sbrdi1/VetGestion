# Exposición de resultados ES4

## Guion sugerido (10 minutos)

1. **Problema y objetivo (1 min):** reemplazar anotaciones dispersas por propietarios, mascotas, agenda e historial con roles.
2. **Arquitectura (1 min):** presentar cinco capas, MVT y PostgreSQL. Distinguir capas internas del modelo de vistas 4+1 del informe inicial.
3. **Demostración recepción (2 min):** buscar propietario, mascota, crear cita futura, mostrar agenda de esa fecha, reagendar y cancelar primero volviendo sin confirmar y luego confirmando. Intentar ficha: acceso denegado.
4. **Demostración veterinario (1 min):** ficha, diagnóstico obligatorio, vacuna y alerta próxima dosis. El profesional se vincula a la sesión.
5. **Demostración administrador (1 min):** crear usuario, reporte por período y auditoría. No mostrar contraseñas en diapositivas.
6. **Calidad (2 min):** abrir `pruebas/es4/final.txt` con 129 casos; explicar que la suite anterior tenía 102 y la evidencia histórica 46. Mostrar un caso negativo, la carrera de dos conexiones con una sola reserva persistida y la matriz de 30 criterios.
7. **Operación y cierre (2 min):** scripts de instalación/backup, restauración local, mantención y carpeta deploy para Cris. Explicar que VPS/Neon/HTTPS público siguen pendientes hasta contar con URL y evidencia.

## Respuestas que deben apoyarse en evidencia

- ¿Cómo se protege recepción? Decoradores, ocultamiento de enlaces/datos y pruebas HTTP 403/CSRF.
- ¿Cómo se sabe que una cita futura se ve? Prueba de redirección y captura real `cita_futura_visible.png`.
- ¿Se probó recuperación? Sí, en otra base local vacía; no se atribuye al VPS.
- ¿Cumple tres segundos de búsqueda? Medición local con tres sesiones concurrentes y 20 repeticiones por rol; no extrapolar capacidad a producción.
- ¿Está desplegado? No; Cris debe confirmar infraestructura, DNS, TLS y entregar URL funcional.

## Aceptación pendiente

La revisión técnica y las capturas no equivalen a aceptación formal de la clienta ni a exposición ya realizada. Reservar campos para fecha, asistentes, observaciones y firma. No completar estos datos sin que ocurra la actividad.

Fecha de exposición: ____ Asistentes: ____ Observaciones del docente: ____ Aceptación de la clínica: ____.
