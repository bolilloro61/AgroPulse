# Manual básico de AgroPulse

## 1. Antes de empezar

La API, la aplicación web y Firebase deben estar configurados y en ejecución. Sigue primero [la guía reproducible](arquitectura.md). El catálogo de cultivos debe estar cargado en Firestore para poder crear parcelas.

## 2. Crear una cuenta e iniciar sesión

1. Abre la aplicación web y selecciona **Registro**.
2. Registra correo y contraseña de Firebase Authentication, nombre visible y uno de los roles disponibles:
   - **Gerente**: crea y administra fincas, parcelas y trabajadores.
   - **Trabajador**: registra mediciones en parcelas a las que el gerente le dio acceso.
3. Para registrarse como trabajador, solicita al gerente el código de seis dígitos de una finca e ingrésalo en el formulario.
4. Después del registro, inicia sesión con esas credenciales.

Los roles actuales se llaman `Gerente` y `Trabajador`; la guía de la asignatura utiliza otros nombres. No se crean cuentas de demostración automáticamente.

## 3. Configurar una finca y sus parcelas

Como gerente:

1. Abre el catálogo de fincas y crea una finca con nombre y ubicación.
2. Consulta el código de seis dígitos de la finca y compártelo solo con las personas que deban vincularse.
3. Agrega parcelas y selecciona el cultivo correspondiente. El cultivo aporta los umbrales usados por el motor.
4. Para vincular un trabajador ya registrado, abre la gestión de trabajadores de la finca y asígnale una o más parcelas.

Un trabajador puede ver los nombres de las parcelas de una finca vinculada, pero solo puede entrar a las que tiene asignadas.

## 4. Registrar y consultar mediciones

1. Abre una parcela autorizada y selecciona **Nueva medición**.
2. Ingresa fecha y hora, humedad del suelo (0 a 100), temperatura (−15 a 60 °C), situación y notas opcionales.
3. Guarda la medición. La API valida los valores, consulta el cultivo y devuelve una recomendación con su explicación.
4. Consulta el historial y las gráficas de humedad y temperatura de la parcela.

Los gerentes pueden editar y eliminar mediciones de sus fincas. Los trabajadores pueden crear y editar sus propias mediciones, pero no eliminarlas ni editar las de otra persona.

## 5. Importar CSV

Hay dos puntos de importación:

- En una finca, importar parcelas y, opcionalmente, sus mediciones.
- En una parcela, importar mediciones para esa parcela.

Los archivos deben usar UTF-8, coma como separador y fecha/hora local `YYYY-MM-DDTHH:mm:ss`. Usa punto decimal. Los errores se reportan por fila; la importación de varias filas puede tener resultados parciales si alguna solicitud al servidor falla.

Revisa los encabezados, ejemplos y reglas completas en [Formato CSV](formato-csv.md). Los ejemplos están en `evidencias/CSV/`.

## 6. Alertas y tareas

La recomendación de cada medición identifica el umbral o condición que la activó. Cuando una medición no es óptima, la API crea o actualiza una alerta activa persistida en Firestore. Una medición óptima resuelve la alerta y registra qué medición la resolvió.

Como gerente, asigna una alerta activa a un trabajador desde el dashboard. La asignación crea o actualiza una tarea persistente y da al trabajador acceso a la parcela correspondiente. El trabajador:

1. Abre la tarea pendiente y registra una medición en esa parcela.
2. Marca la tarea como completada al guardar la medición. La API solo acepta la confirmación del trabajador asignado, para esa finca/parcela y si la tarea sigue pendiente.

La resolución de la alerta y el cierre de la tarea son estados distintos: una lectura óptima resuelve la alerta, pero la tarea permanece pendiente hasta que el trabajador la confirme al guardar una medición. Si se registra una lectura no óptima, la alerta continúa activa y se actualiza con la recomendación más reciente.

**Límite actual:** cualquier medición que produzca una recomendación óptima resuelve la alerta; el flujo no requiere varias lecturas normales ni una observación obligatoria para confirmar la recuperación.

## 7. Cuidado con la eliminación

Eliminar una finca elimina sus mediciones asociadas y quita esa finca de los perfiles de trabajadores vinculados. Eliminar una parcela la quita de la finca y elimina sus asignaciones, pero las mediciones históricas no se borran automáticamente. Verifica los datos antes de confirmar estas acciones.

## 8. Problemas frecuentes

| Síntoma | Qué revisar |
| --- | --- |
| La web no puede conectar con la API | `NUXT_PUBLIC_API_BASE_URL`, API en ejecución y `FRONTEND_ORIGINS` correcto |
| Error de autenticación/API | Usuario existente en Firebase Authentication, token vigente y perfil creado |
| No aparecen cultivos | Firestore del proyecto configurado y script `scripts/seed_crops.py` ejecutado |
| No se puede crear parcela | Cultivo seleccionado presente en la colección `crops` |
| Trabajador no ve mediciones | Finca vinculada y parcela asignada por el gerente |
| Error de permisos Firestore | Acceso a datos debe pasar por la API; las reglas bloquean acceso directo desde el navegador |
