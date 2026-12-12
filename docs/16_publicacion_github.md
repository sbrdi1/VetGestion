# Publicación privada en GitHub

Destino autorizado: **https://github.com/sbrdi1/VetGestion.git**.

Se verificó la identidad del repositorio y se configuró su visibilidad como privada antes de publicar. El destino estaba vacío. La publicación se prepara como un commit inicial limpio de la versión actual, porque los dos commits del historial anterior contienen valores coincidentes con credenciales del entorno local. No se transfiere ese historial al repositorio nuevo ni se modifica el remoto anterior `VetGestion-U2`.

## Archivos de la publicación

- Código Django, plantillas y estáticos de origen.
- README, dependencias y migraciones 0001–0003.
- Scripts SQL y carpeta deploy con instrucciones para Cris.
- Documentación, informes y evidencias existentes que superan la revisión de secretos.
- Solo los ejemplos `app/.env.example` y `deploy/.env.production.example`, con marcadores sin valores privados.

`.gitignore` excluye los entornos reales (incluidos migrations.env y vetgestion.env), claves privadas, archivos de credenciales, bases SQLite, dumps, respaldos, clúster PostgreSQL, entornos virtuales, cachés y ZIP generados. Los scripts SQL de origen se conservan: no son volcados de la base operacional. Los datos de demostración y contraseñas de fixtures son sintéticos y no deben instalarse en producción.

La comprobación compara archivos e historial con los secretos locales y patrones de tokens, conexiones autenticadas y claves privadas. Los valores encontrados no se imprimen ni se incluyen en los documentos de revisión. Los archivos DOCX/PDF también se inspeccionan mediante extracción de texto. La copia publicada se verifica por separado antes del commit y del push.

## Acceso y despliegue de Cris

El propietario debe otorgar a la cuenta GitHub de Cris el acceso que corresponda. No se agregaron colaboradores ni se inventó un nombre de usuario.

```bash
git clone https://github.com/sbrdi1/VetGestion.git
```

Después de clonar, comenzar por `deploy/README_DESPLIEGUE.md` y seguir `deploy/INSTALACION_VPS.md`. Crear los secretos fuera del repositorio; no reutilizar las credenciales del historial anterior. Los archivos `.env` de la estación local no se cambian durante esta publicación.

Publicar el código no equivale a desplegar la aplicación: VPS, DNS, HTTPS y verificación de operación siguen siendo tareas de Cris.
