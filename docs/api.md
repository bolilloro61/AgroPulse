# Referencia HTTP de AgroPulse API

La API FastAPI se ejecuta localmente en `http://localhost:8000`. Abre `/docs` para explorar y probar el esquema OpenAPI generado. Las rutas privadas requieren un token ID válido de Firebase Authentication:

```http
Authorization: Bearer <firebase-id-token>
```

Los cuerpos JSON usan los nombres de propiedades que se muestran en las tablas. FastAPI devuelve `422` cuando falla la validación del cuerpo o de sus campos.

## Salud, catálogo y recomendaciones

| Método | Ruta | Acceso | Uso |
| --- | --- | --- | --- |
| `GET` | `/` | Público | Estado y versión del servicio |
| `GET` | `/health` | Público | Comprobación de salud |
| `GET` | `/api/crops` | Público | Lista el catálogo |
| `POST` | `/api/recommendations/evaluate` | Público | Evalúa una lectura sin guardarla |
| `GET` | `/api/dashboard/manager` | Gerente | Consulta resumen, alertas activas y tareas de sus fincas |
| `GET` | `/api/dashboard/worker` | Trabajador | Consulta alertas asignadas y tareas propias |
| `POST` | `/api/alerts/{alert_id}/assign` | Gerente propietario | Asigna/reasigna alerta activa y crea/actualiza su tarea |

Ejemplo de recomendación:

```json
{
  "cropId": "tomate-saladette",
  "humidity": 42,
  "temperature": 23,
  "situation": "Condición estable"
}
```

La respuesta contiene `nivel`, `tipo`, `accion` y `explicacion`, además de los campos de presentación. La recomendación de una lectura persistida se calcula en la ruta de creación/edición de mediciones.

## Cuenta y fincas

| Método | Ruta | Acceso | Uso |
| --- | --- | --- | --- |
| `POST` | `/api/auth/register` | ID token | Crea perfil y asigna rol |
| `GET` | `/api/auth/profile` | ID token | Devuelve perfil y rol |
| `GET` | `/api/farms` | Autenticado | Lista fincas visibles |
| `POST` | `/api/farms` | Gerente | Crea finca |
| `PUT` | `/api/farms/{farm_id}` | Gerente propietario | Edita finca |
| `DELETE` | `/api/farms/{farm_id}` | Gerente propietario | Elimina finca y mediciones asociadas |
| `GET` | `/api/farms/{farm_id}/worker-code` | Gerente propietario | Obtiene o crea código de seis dígitos |
| `POST` | `/api/workers/farms` | Trabajador | Vincula finca mediante `workerCode` |
| `GET` | `/api/farms/{farm_id}/workers` | Gerente propietario | Lista trabajadores vinculados |
| `PUT` | `/api/farms/{farm_id}/workers/{worker_id}/assignments` | Gerente propietario | Reemplaza `plotIds` asignados |

Ejemplo de creación de finca:

```json
{
  "name": "Finca Norte",
  "location": "Valle"
}
```

## Parcelas y mediciones

| Método | Ruta | Acceso | Uso |
| --- | --- | --- | --- |
| `POST` | `/api/farms/{farm_id}/plots` | Gerente propietario | Crea parcela |
| `PUT` | `/api/farms/{farm_id}/plots/{plot_id}` | Gerente propietario | Edita parcela |
| `DELETE` | `/api/farms/{farm_id}/plots/{plot_id}` | Gerente propietario | Elimina parcela y asignaciones |
| `GET` | `/api/farms/{farm_id}/plots/{plot_id}` | Gerente propietario o trabajador asignado | Consulta parcela |
| `GET` | `/api/farms/{farm_id}/plots/{plot_id}/measurements` | Gerente propietario o trabajador asignado | Lista mediciones |
| `POST` | `/api/farms/{farm_id}/plots/{plot_id}/measurements` | Gerente propietario o trabajador asignado | Crea medición |
| `PUT` | `/api/farms/{farm_id}/plots/{plot_id}/measurements/{measurement_id}` | Gerente propietario o autor trabajador | Edita medición |
| `DELETE` | `/api/measurements/{measurement_id}` | Gerente propietario | Elimina medición |

Crear o editar parcela:

```json
{
  "name": "Parcela A",
  "cropId": "tomate-saladette"
}
```

Crear o editar medición:

```json
{
  "date": "2026-12-01T10:00:00",
  "humidity": 68,
  "temperature": 23.5,
  "situation": "Condición estable",
  "notes": "Sensor revisado"
}
```

El cuerpo de creación de medición también admite `completeTaskIds`, una lista opcional de tareas pendientes que el trabajador confirma al guardar la lectura:

```json
{
  "date": "2026-12-01T11:00:00",
  "humidity": 68,
  "temperature": 23.5,
  "situation": "Condición estable",
  "notes": "Seguimiento de tarea",
  "completeTaskIds": ["task-document-id"]
}
```

Solo el trabajador propietario de la tarea puede completarla desde la misma finca y parcela. La recomendación óptima resuelve la alerta, pero no marca la tarea como completada si su ID no se envía en `completeTaskIds`.

Validaciones principales: humedad entre `0` y `100`, temperatura entre `-15` y `60` °C, fecha ISO válida, campos de texto no vacíos donde corresponde. La API responde `401` si falta o no es válido el token, `403` si el rol no tiene permiso, `404` para recursos no accesibles/no encontrados y `409` para conflictos con los datos existentes.

## Permisos por rol

- `Gerente`: opera sus fincas, administra parcelas y asignaciones, y puede eliminar mediciones de sus fincas.
- `Trabajador`: consulta fincas vinculadas, accede a parcelas asignadas y crea/edita sus propias mediciones.
- Ambos roles deben tener un perfil válido. La API deriva identidad y rol del token verificado o del perfil Firestore.

El endpoint de asignación crea o actualiza el documento de tarea relacionado con la alerta. La confirmación de tarea está integrada en la creación de mediciones y exige que el trabajador asignado incluya el ID pendiente.
