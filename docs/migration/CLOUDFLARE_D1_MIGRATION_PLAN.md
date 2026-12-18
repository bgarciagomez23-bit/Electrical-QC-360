# ELECTRICAL QC 360 — Diseño de migración paralela a Cloudflare

Estado: diseño inicial; NO desplegado y NO conectado a producción.
Rama: migration/cloudflare-d1-design

## Objetivo y reglas de protección

- Sustituir gradualmente Firestore como almacén operativo por Cloudflare Workers + D1.
- Mantener GitHub Pages como interfaz mientras sea adecuado.
- Mantener Firebase (Authentication, Firestore y enlaces compartidos) intacto durante toda la migración y el periodo de validación.
- No borrar, limpiar, renombrar ni sobrescribir documentos Firebase.
- No cambiar el frontend de producción ni redirigir escrituras a D1 hasta superar los criterios de aceptación.
- No usar una sincronización bidireccional automática entre Firebase y D1 al inicio: se evita el riesgo de conflictos y bucles de escritura.

## Hallazgos del código actual

La aplicación está concentrada en `index.html` y persiste el estado local en `localStorage` bajo `eqc360`. La sincronización Firebase actual guarda un snapshot dividido en documentos `qc360_data/global_part_NNNN` y publica el índice en `qc360_data/global`. Existen enlaces compartidos bajo `qc360_shares` con documentos y subcolección `parts`.

El estado incluye, como mínimo, estas colecciones/áreas detectadas en el código: `areas`, `equipmentSurvey`, `inspections`, `tests`, `ncs`, `dailyReports`, `materials`, `projects`, `releases`, `weeklyActivities`, `measurements`, `customChecklists`, `reminders`; y mapas/estado como `checkstate`. El objeto completo debe inventariarse desde una exportación JSON real antes de migrar. No asumir que esta lista es exhaustiva.

## Arquitectura objetivo

1. Frontend: GitHub Pages, sin cambiar la URL pública durante la primera fase.
2. API: Cloudflare Worker, único componente autorizado a leer/escribir D1 y R2.
3. Datos estructurados: Cloudflare D1 (SQLite).
4. Fotografías y adjuntos: Cloudflare R2; D1 almacena únicamente metadatos y claves de objeto.
5. Autenticación/autorización: definir antes de habilitar escrituras. Requisito: identidad verificable y roles explícitos `owner/editor` (solo propietario modifica) y `viewer` (solo consulta). No confiar en un UID anónimo ni en un rol enviado libremente desde el navegador.
6. Observabilidad: registrar errores, versión, cursor de sincronización, filas leídas/escritas y tamaño de adjuntos. Alertas y límites presupuestarios antes de pasar a producción.

## Modelo de datos inicial

Para conservar el esquema flexible existente y evitar una conversión destructiva, la primera versión usa almacenamiento por registro:
- `records`: una fila por elemento, con `collection`, `record_id`, `payload_json`, `revision`, `updated_at`, `deleted_at`.
- `app_state`: mapas y configuraciones que no son listas (por ejemplo, estados globales de checklist) preservados como JSON.
- `sync_changes`: log incremental para que cada dispositivo descargue solo cambios posteriores a su cursor.
- `users`: identidad y rol autorizado, gestionados exclusivamente por el servidor.
- `share_links`: metadatos de enlaces compartidos; los payloads grandes se almacenan en R2.
- `attachments`: metadatos de fotos/archivos, checksum, MIME, tamaño y clave R2.

No mover imágenes/base64 a D1. Primero auditar el JSON para identificar fotos, blobs y datos sensibles; después migrar archivos a R2 con checksum y conteo de verificación.

## Sincronización y conflictos

- Cada dispositivo envía solo registros modificados (upsert/delete lógico) y su revisión base.
- Worker valida usuario/rol y revisión; si hay conflicto, devuelve conflicto explícito, no aplica “última escritura gana” silenciosamente.
- Worker guarda cambios en una transacción D1 y añade entradas a `sync_changes`.
- Los clientes consultan cambios desde un cursor; no descargan snapshots completos cada 15 segundos.
- Las escrituras se agrupan en lotes pequeños y se deduplican por idempotency key.
- El cliente conserva localStorage y un outbox local hasta recibir confirmación del servidor.
- Borrados son lógicos durante la migración; no se purgan registros ni archivos en esta etapa.

## Migración de datos (solo lectura desde Firebase)

1. Desde el equipo que conserva los datos completos, descargar respaldo JSON desde la aplicación y conservar una copia independiente.
2. Exportar los documentos de Firebase sin editarlos; comparar conteos y versiones.
3. Inventariar claves, IDs, referencias entre áreas/equipos/checklists, fotografías, tamaños y duplicados.
4. Transformar una copia del JSON al formato de importación D1; conservar el original inmutable y calcular SHA-256 del archivo fuente y del manifiesto.
5. Importar a una base D1 de staging, no producción.
6. Comparar por colección: conteos, IDs, campos requeridos, estados, observaciones, adjuntos y checksums.
7. Ejecutar pruebas de lectura y escritura con cuentas de prueba; confirmar que viewer no puede modificar.
8. Validar PC, tablet y celular; probar reconexión, duplicados, conflictos y modo sin conexión.
9. Abrir PR separado para integración; solo después de autorización explícita cambiar el endpoint de producción.
10. Mantener Firebase intacto como rollback de solo lectura durante un periodo acordado.

## Cuotas y costos: advertencia importante

D1 también tiene límites en el plan gratuito: la documentación vigente publica 5 millones de filas leídas/día, 100,000 filas escritas/día y límites de almacenamiento; si se exceden, las consultas gratuitas pueden fallar hasta el reinicio diario. Por tanto, Cloudflare reduce ampliamente el margen frente al límite de escrituras que alcanzó Firebase, pero el plan gratuito tampoco es ilimitado. Antes de producción se debe medir el uso real y decidir entre Free con alertas o Workers Paid con costos controlados. No prometer “sin límites” ni costos cero.

## Criterios obligatorios de aceptación

- 100% de coincidencia de conteos e IDs migrados por colección.
- 100% de adjuntos migrados verificados por tamaño y SHA-256.
- Cero escrituras de migración en Firebase.
- Usuario propietario puede crear/editar; viewer solo consulta (pruebas negativas incluidas).
- Sin pérdida al cerrar/abrir navegador o cambiar de dispositivo.
- Sin duplicados tras reintentar solicitudes.
- Conflictos detectados y mostrados; sin sobrescritura silenciosa.
- Prueba de recuperación desde respaldo y rollback documentada.
- Ningún cambio a la URL ni al frontend productivo hasta aprobación final.

## Próximas tareas

1. Obtener y preservar un respaldo JSON completo actual.
2. Auditar el respaldo y producir manifiesto (colecciones, conteos, IDs, adjuntos, tamaños).
3. Aprobar el proveedor de identidad/roles y crear cuenta/recursos Cloudflare bajo control del propietario.
4. Implementar Worker y D1 en staging, no en producción.
5. Crear importador idempotente y suite de comparación.
6. Realizar pruebas paralelas de lectura; después pruebas controladas de escritura en staging.
