# Arquitectura y ejecución reproducible

## Componentes y flujo de datos

```mermaid
flowchart LR
    U[Usuario] --> W[Nuxt / Vue]
    W -->|Firebase Authentication| FA[Firebase Auth]
    W -->|HTTPS + token ID| API[FastAPI]
    API -->|verifica token y rol| FA
    API -->|Firebase Admin SDK| FS[(Cloud Firestore)]
    W -->|solo autenticación| FA
```

1. El usuario se registra o inicia sesión desde Firebase Authentication.
2. Para las rutas privadas, la web envía el token ID como `Authorization: Bearer <token>`.
3. FastAPI verifica el token, obtiene el perfil/rol y valida permisos por finca y parcela.
4. Firebase Admin lee o escribe Firestore desde la API.
5. Al guardar una medición, la API valida rangos y calcula la recomendación usando el cultivo y sus umbrales; sincroniza el documento de alerta de la parcela.
6. El gerente puede asignar la alerta activa a un trabajador, lo que crea o actualiza una tarea persistida. El trabajador confirma la tarea con una medición y `completeTaskIds`.

La web no usa el SDK de Firestore para los datos de negocio. La autenticación sí se ejecuta en el cliente.

## Configurar Firebase

1. Crea o selecciona un proyecto Firebase.
2. Habilita Authentication con el proveedor **Correo electrónico/contraseña**.
3. Crea una base de datos Cloud Firestore en modo nativo.
4. Copia los archivos de ejemplo:

   ```powershell
   Copy-Item .env.example apps/web/.env
   Copy-Item apps/api/.env.example apps/api/.env
   ```

5. Completa las variables públicas de Firebase en `apps/web/.env` usando la configuración de una aplicación web del proyecto.
6. Para desarrollo local, elige una de estas opciones para Firebase Admin:
   - ADC configurado para el proyecto; o
   - una cuenta de servicio guardada fuera del repositorio y referenciada con `FIREBASE_SERVICE_ACCOUNT_PATH` en `apps/api/.env`.

No publiques claves privadas ni archivos de cuenta de servicio. `NUXT_PUBLIC_*` son variables cliente visibles en el navegador; nunca pongas secretos en ellas.

## Entorno local

Se requiere Python 3.10 o superior y Node.js 22.21+ (o una versión compatible con la versión instalada de Nuxt).

### API

Desde la raíz del repositorio:

```powershell
py -3 -m venv apps/api/.venv
& apps/api/.venv/Scripts/python.exe -m pip install -r apps/api/requirements.txt
Set-Location apps/api
.\.venv\Scripts\python.exe main.py
```

La API usa `PORT` (por defecto `8000`) y `FRONTEND_ORIGINS` (por defecto los orígenes localhost en el puerto 3000). La configuración se carga desde `apps/api/.env`. Endpoints para comprobar el servicio: `/health` y `/docs`.

### Catálogo de cultivos

Desde la raíz del repositorio, el script hace `merge` de cinco documentos en `crops`. Requiere credenciales de Firebase Admin:

```powershell
$env:GOOGLE_APPLICATION_CREDENTIALS = 'C:\ruta\protegida\firebase-admin.json'
& apps/api/.venv/Scripts/python.exe scripts/seed_crops.py
Remove-Item Env:GOOGLE_APPLICATION_CREDENTIALS
```

### Web

En otra terminal, desde la raíz:

```powershell
Set-Location apps/web
npm ci
npm run dev
```

La web se ejecuta en `http://localhost:3000`. Define `NUXT_PUBLIC_API_BASE_URL` según la URL de la API y asegúrate de que ese origen esté permitido en `FRONTEND_ORIGINS`.

### Pruebas y compilación

Desde la raíz del repositorio:

```powershell
Set-Location apps/api
.\.venv\Scripts\python.exe -m unittest test_recommendations.py
Set-Location ..\web
npm run build
```

Las pruebas del API usan dobles de Firestore y no requieren una base Firebase real. Para validar una integración real, usa un proyecto de prueba y cuentas/datos ficticios.

## Seguridad Firestore

La configuración actual en `firestore.rules` bloquea todas las lecturas y escrituras directas desde clientes. Conserva este bloqueo mientras la aplicación use el API Admin para persistencia. Para desplegar las reglas necesitas Firebase CLI autenticado y seleccionar explícitamente el proyecto:

```powershell
firebase deploy --only firestore:rules --project <firebase-project-id>
```

El Admin SDK del backend tiene permisos administrativos y evita las reglas de cliente. En hosting, usa la identidad del entorno (ADC/identidad de servicio) y concede solo los permisos necesarios. No empaquetes una cuenta de servicio en el frontend ni en el repositorio.

## Despliegue

La web y el API son servicios separados y deben publicarse por HTTPS:

- Web: configurar las variables `NUXT_PUBLIC_FIREBASE_*` y `NUXT_PUBLIC_API_BASE_URL` antes de compilar.
- API: instalar `apps/api/requirements.txt`, ejecutar `main.py` o un servidor ASGI y proporcionar `PORT`, `FRONTEND_ORIGINS` y una identidad Firebase Admin.
- Firebase: habilitar Auth y Firestore, cargar el catálogo de cultivos, mantener las reglas de cliente cerradas y comprobar el acceso de la identidad del API.

No hay un proveedor de hosting ni URLs de producción fijadas en el repositorio. Antes de entregar, registra las URLs reales y valida registro, permisos, escritura/lectura Firestore y CORS desde el despliegue publicado.

## Límites funcionales que deben considerarse

- Los roles son `Gerente` y `Trabajador`, diferentes a los nombres sugeridos por la guía de proyecto.
- La recomendación individual de la API usa umbrales y texto de situación. El dashboard complementa esa regla con el resumen histórico: promedio de estados, tendencia entre primera y última lectura y detección de cambios bruscos en humedad/temperatura.
- Las alertas y tareas son persistentes; resolver la alerta por una lectura óptima no completa automáticamente la tarea asignada.
- Una sola medición óptima resuelve la alerta; varias lecturas de confirmación o una observación obligatoria serían una mejora, no parte del comportamiento actual.
- El esquema actual embebe parcelas dentro de cada finca.
- Los umbrales y explicaciones son educativos, no una recomendación agronómica certificada.
