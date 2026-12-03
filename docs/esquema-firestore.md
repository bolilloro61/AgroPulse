# Esquema de Firebase Cloud Firestore

El backend accede a Firestore mediante Firebase Admin. Los nombres de campos respetan la forma que usa la API (camelCase cuando corresponde). Los campos `id` de fincas, mediciones y perfiles suelen ser el ID del documento y no necesariamente se repiten dentro de sus datos.

## Colecciones actuales

### `users/{uid}`

Perfil vinculado al UID de Firebase Authentication.

```json
{
  "email": "persona@example.test",
  "displayName": "Nombre de prueba",
  "role": "Gerente",
  "farmIds": [],
  "plotAssignments": {},
  "createdAt": "2026-12-01T10:00:00+00:00"
}
```

- `role`: `Gerente` o `Trabajador`.
- `farmIds`: fincas vinculadas al trabajador.
- `plotAssignments`: mapa de ID de finca a lista de IDs de parcela asignados.
- El gerente es propietario de las fincas que referencian su UID en `farms.userId`.

### `farms/{farmId}`

```json
{
  "name": "Finca Norte",
  "location": "Valle",
  "userId": "firebase-auth-uid",
  "workerCode": "314159",
  "plots": [
    {
      "id": "uuid-hex",
      "name": "Parcela A",
      "cropId": "tomate-saladette",
      "cropType": "Tomate Saladette",
      "cropIcon": "🍅",
      "thresholds": {
        "temperature": {
          "min": 18,
          "max": 27,
          "minLetal": 2,
          "maxCrit": 32
        },
        "humidity": {
          "min": 60,
          "max": 80,
          "minCrit": 45,
          "maxCrit": 85
        }
      },
      "createdAt": "2026-12-01T10:00:00+00:00"
    }
  ],
  "createdAt": "2026-12-01T10:00:00+00:00"
}
```

Las parcelas se almacenan actualmente como objetos dentro del arreglo `plots` de la finca, no como una colección raíz `plots`.

### `workerCodes/{code}`

```json
{
  "farmId": "firestore-farm-document-id"
}
```

El ID del documento es el código de seis dígitos utilizado para localizar una finca.

### `crops/{cropId}`

```json
{
  "id": "tomate-saladette",
  "name": "Tomate Saladette",
  "scientificName": "Solanum lycopersicum",
  "category": "Hortaliza / Solanácea",
  "icon": "🍅",
  "description": "Cultivo de demostración",
  "thresholds": {
    "temperature": {
      "min": 18,
      "max": 27,
      "minLetal": 2,
      "maxCrit": 32
    },
    "humidity": {
      "min": 60,
      "max": 80,
      "minCrit": 45,
      "maxCrit": 85
    }
  },
  "updatedAt": "2026-12-01T10:00:00+00:00"
}
```

El catálogo de cinco cultivos se carga con `scripts/seed_crops.py`. Los umbrales incluidos son datos de demostración; deben validarse agronómicamente antes de cualquier uso real.

### `measurements/{measurementId}`

```json
{
  "userId": "firebase-auth-uid",
  "createdById": "firebase-auth-uid",
  "createdByName": "Nombre de prueba",
  "farmId": "farm-document-id",
  "plotId": "uuid-hex",
  "farmName": "Finca Norte",
  "plotName": "Parcela A",
  "cropType": "Tomate Saladette",
  "date": "2026-12-01T10:00:00",
  "humidity": 68,
  "temperature": 23.5,
  "situation": "Condición estable",
  "notes": "",
  "recommendation": {
    "nivel": "Condición Óptima",
    "tipo": "optimo",
    "badgeColor": "border-emerald-500 bg-emerald-50 text-emerald-800",
    "badgeBg": "bg-emerald-600",
    "badgeText": "text-white",
    "accion": "Mantener esquema de monitoreo estándar.",
    "explicacion": "Explicación generada por las reglas del cultivo."
  },
  "createdAt": "2026-12-01T10:01:00+00:00"
}
```

La recomendación queda guardada dentro de la medición que la originó. La fecha `date` representa la lectura indicada por el usuario; `createdAt` registra cuándo se guardó.

### `alerts/{alertId}`

Representa la condición activa detectada en una parcela. La API busca una alerta activa de esa parcela para actualizarla con la medición/recomendación más reciente; si no encuentra una, crea un documento. Al normalizarse la condición, resuelve las alertas activas encontradas.

```json
{
  "farmId": "farm-document-id",
  "farmName": "Finca Norte",
  "plotId": "uuid-hex",
  "plotName": "Parcela A",
  "status": "active",
  "tipo": "critico",
  "nivel": "Crítico por Estrés Hídrico",
  "accion": "Revisar el riego de la parcela.",
  "explicacion": "Humedad por debajo del umbral configurado.",
  "measurementId": "measurement-document-id",
  "assignedWorkerId": "firebase-auth-uid",
  "assignedWorkerName": "Nombre de prueba",
  "taskId": "task-document-id",
  "createdAt": "2026-12-01T10:01:00+00:00",
  "updatedAt": "2026-12-01T10:01:00+00:00",
  "resolvedAt": null,
  "resolvedByMeasurementId": null
}
```

`assignedWorkerId`, `assignedWorkerName` y `taskId` quedan vacíos hasta asignar la alerta. Al resolverla, `status` pasa a `resolved`, y se rellenan `resolvedAt` y `resolvedByMeasurementId`.

### `tasks/{taskId}`

Trabajo que el gerente asigna para atender una alerta. Una reasignación actualiza la tarea existente asociada a esa alerta.

```json
{
  "farmId": "farm-document-id",
  "farmName": "Finca Norte",
  "plotId": "uuid-hex",
  "plotName": "Parcela A",
  "workerId": "firebase-auth-uid",
  "workerName": "Nombre de prueba",
  "alertId": "alert-document-id",
  "title": "Crítico por Estrés Hídrico · Parcela A",
  "description": "Revisar el riego de la parcela.",
  "status": "pending",
  "createdAt": "2026-12-01T10:05:00+00:00",
  "updatedAt": "2026-12-01T10:05:00+00:00",
  "resolvedAt": null,
  "resolvedByMeasurementId": null
}
```

El trabajador confirma una tarea pendiente enviando su ID en `completeTaskIds` junto con una nueva medición. La API valida que esa tarea esté asignada al usuario y corresponda a la misma finca y parcela; luego guarda `status: resolved`, `resolvedAt` y `resolvedByMeasurementId`.

## Autenticación y acceso

- Firebase Authentication mantiene las credenciales de acceso; no se guardan contraseñas en Firestore.
- `users/{uid}` guarda el perfil de aplicación y la API también asigna el custom claim `role`.
- La API valida el token ID de Firebase y comprueba propiedad de finca, rol y asignaciones de parcela.
- [firestore.rules](../firestore.rules) niega todas las lecturas y escrituras desde clientes. El Admin SDK del backend opera con su identidad de servicio y no está limitado por estas reglas; protege esa identidad.

## Datos que no son colecciones actuales

No hay colecciones raíz `plots` ni `recommendations`. Las parcelas están embebidas en `farms.plots`; las recomendaciones viven en cada documento de `measurements`. Las alertas y tareas sí se almacenan en sus colecciones.

## Índices

El código actual usa filtros por igualdad o `array_contains` individual y no declara índices compuestos. Si se agregan consultas con varios filtros/ordenamientos, crea y versiona los índices requeridos antes de desplegar.
