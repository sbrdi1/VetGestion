# Manual de usuario

VetGestión funciona en cualquier navegador actualizado (Chrome, Edge o Firefox)
desde una computadora con conexión a la red de la clínica. No requiere instalar
programas adicionales en el equipo del usuario.

---

## 1. Ingreso al sistema

1. Abra la dirección del sistema entregada por la clínica.
2. Escriba su usuario y contraseña.
3. Pulse **Ingresar al sistema**.

Si el usuario no existe, está inactivo o la contraseña es incorrecta, el sistema
muestra un aviso en rojo y no permite el acceso.

Para salir del sistema, pulse **Cerrar sesión** en el menú lateral. La sesión se cierra
completamente en el servidor.

## 2. Panel general

Al ingresar se muestra el **Panel general** con:

- **Citas de hoy**: listado de las citas agendadas para la fecha actual, con
  hora, mascota, motivo y profesional a cargo.
- **Vacunas por vencer** (veterinario y administrador): alertas de vacunas cuya próxima dosis vence en los
  próximos 30 días.
- **Indicadores**: mascotas activas, propietarios y citas/atenciones del período de 30 días anteriores y posteriores a hoy. Recepción no ve diagnósticos ni alertas de vacunas.

Desde el panel se accede a los atajos de las funciones más usadas.

## 3. Propietarios

Menú **Propietarios → Listar**.

- **Buscar**: escriba parte del nombre, apellido o RUT y pulse *Buscar*.
- **Registrar propietario**: complete RUT, nombres, apellidos, teléfono,
  correo y dirección. El RUT se valida con el dígito verificador; si el
  formato es incorrecto, el formulario lo rechaza e indica el error.
- **Consultar/editar**: la lista muestra contacto y cantidad de mascotas; el botón Editar permite actualizar los datos. Ejemplo de RUT válido: `12.345.678-5`.

## 4. Mascotas

Menú **Mascotas → Listar**.

- **Buscar**: el buscador encuentra por nombre de mascota **o** por nombre de
  su propietario, raza o microchip. Escriba al menos dos caracteres.
- **Registrar mascota**: seleccione el propietario, indique nombre, especie,
  raza, sexo, fecha de nacimiento, peso, color y microchip opcional.
- Las mascotas pueden quedar en estado **activa** o **inactiva**. Una mascota
  inactiva no admite nuevas citas ni atenciones, pero conserva su historial.

## 5. Agenda de citas

Menú **Agenda**.

### 5.1 Agendar una cita

1. Pulse **Agendar nueva cita**.
2. Seleccione la fecha en el calendario.
3. Elija profesional y hora. Desde el botón Agendar de un profesional, se propone el primer bloque libre de 30 minutos; el servidor valida la duración final (10 a 240 minutos).
4. Seleccione la hora, la mascota y el motivo de la consulta.
5. Pulse **Confirmar cita**.

Si el profesional ya tiene una cita en ese horario, el sistema lo informa y no
registra la cita. Cada cita queda registrada en la bitácora con el usuario que
la creó.

Al guardar se abre la agenda de la fecha seleccionada, incluso si es futura. Para reagendar use Editar y guarde una nueva fecha/hora libre. Para cancelar seleccione Cancelada y Cambiar estado: aparece **Confirmar cancelación**. **Volver sin cancelar** mantiene la cita; **Sí, cancelar cita** ejecuta el cambio. No basta con seleccionar el estado.

### 5.2 Confirmar o cancelar

Desde la agenda, cada cita muestra un menú de estado con las opciones:

| Estado | Significado |
| --- | --- |
| Agendada | Reserva recién creada. |
| Confirmada | El cliente confirmó la asistencia. |
| Atendida | La atención se realizó. |
| Cancelada | La cita se canceló. |
| No asistió | El cliente no se presentó. |

## 6. Ficha clínica

Menú **Mascotas → ficha** o pulse el nombre de la mascota.

La ficha muestra en una sola pantalla:

- **Datos generales**: especie, raza, sexo, nacimiento, edad calculada, peso y
  estado.
- **Historial de atenciones**: fecha, diagnóstico, tratamiento y observaciones de
  cada atención registrada.
- **Historial de vacunas**: nombre, lote, fecha de aplicación y
  próxima dosis.
- **Citas**: historial de reservas del animal.

Desde la ficha el veterinario puede registrar una atención o aplicar una
vacuna con los formularios **Registrar atención** y **Aplicar vacuna**.

## 7. Reportes

Menú **Reportes** (uso exclusivo del administrador).

- **Período**: indique fecha inicial/final (extremos inclusivos); sin fechas se incluye todo el historial.
- **Indicadores**: total de citas, atenciones, mascotas activas y número de
  mascotas por especie.
- **Tablas**: citas por estado, atenciones por profesional (ambas filtradas por período) y mascotas por especie (catálogo global).

Las mascotas y propietarios son totales globales; citas, atenciones y vacunas se filtran por fecha. Puede imprimir con la función del navegador. No hay botón de exportación Excel.

## 8. Usuarios y roles

Menú **Usuarios** (solo administrador).

Permite cambiar el rol (Recepción, Veterinario o Administrador), activar/desactivar y **crear usuarios** con Nuevo usuario. Complete nombre de usuario, rol y las dos contraseñas; los errores de duplicado, longitud o debilidad se muestran en el formulario. Las contraseñas se guardan como hash. El rol veterinario crea automáticamente su perfil profesional; las cuentas no reciben privilegios de superusuario.

Por seguridad, el administrador **no puede modificar su propia cuenta**: la
interfaz deshabilita sus controles y el servidor rechaza el cambio aunque se
intente por otro medio, para evitar que la clínica quede sin acceso.

> Un usuario inactivo no puede iniciar sesión, pero sus registros históricos se
> conservan intactos.

## 9. Bitácora de auditoría

Menú **Auditoría** (solo administrador).

Registro automático de las operaciones críticas: creación de citas, cambios de
estado, atenciones registradas, vacunas aplicadas y cambios de rol de usuarios.
Cada fila muestra la fecha y hora, la operación, el detalle y el usuario
responsable.

También quedan registrados los **intentos de acceso rechazados por rol**
(acción `DENEGAR`), que indican qué usuario intentó abrir una sección que no le
corresponde. El detalle de esas filas describe la petición y nunca incluye
contraseñas ni información clínica de las mascotas.

## 10. Preguntas frecuentes

| Situación | Qué hacer |
| --- | --- |
| No aparece el menú de Reportes | El usuario no es administrador. |
| El sistema responde «403 Forbidden» | El rol no tiene permiso para esa sección. Recepción no accede a ficha clínica, reportes, usuarios ni auditoría. |
| El sistema no deja agendar un horario | El profesional ya tiene una cita que se superpone. |
| No puedo registrar una atención | La mascota está inactiva o el usuario no es veterinario o administrador. |
| RUT rechazado | El dígito verificador no corresponde a los números escritos. |
| No puedo cambiar mi propio rol | Por seguridad el administrador no puede modificar su propia cuenta. |
| No aparece el enlace «Ficha» en la agenda o en mascotas | Recepción no accede a la ficha clínica; use el menú Agenda para gestionar la cita. |
| Se olvidó la contraseña | Un administrador puede desactivar el usuario y crear uno nuevo. |
