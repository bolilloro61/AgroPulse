# AgroPulse

Aplicación web para administrar fincas y parcelas, registrar mediciones ambientales y generar recomendaciones agronómicas explicables a partir de umbrales por cultivo. El proyecto está desarrollado como MVP académico y no controla sensores ni equipos de riego reales.

## Alcance implementado

- Registro e inicio de sesión con Firebase Authentication.
- Perfiles `Gerente` y `Trabajador`, con permisos verificados por la API.
- Administración de fincas, parcelas, cultivos y asignación de parcelas a trabajadores.
- Captura, consulta, edición y eliminación autorizada de mediciones de humedad y temperatura.
- Importación CSV de parcelas y mediciones desde la interfaz web.
- Recomendaciones basadas en reglas y rangos por cultivo, con explicación del disparador.
- Resumen visual e histórico de mediciones por parcela.

El catálogo de cultivos incluye tomate Saladette, maíz, aguacate Hass, vid y chile jalapeño. Los umbrales son datos demostrativos y deben revisarse con personal agronómico antes de usarse para decisiones de campo.

## Estado y alcance académico

Los nombres de rol implementados son `Gerente` y `Trabajador`; no son exactamente los nombres `Productor` y `Técnico supervisor` de la guía académica. La recomendación de la API evalúa umbrales y situación por medición. El dashboard complementa esa evaluación con un resumen histórico determinista: promedio de estados, tendencia entre lecturas y detección de variaciones bruscas.

Las alertas y tareas se guardan en Firestore. El gerente puede asignar una alerta activa a un trabajador; el trabajador registra mediciones y confirma la tarea al completar una medición. La alerta se resuelve cuando una medición produce una recomendación óptima; la tarea requiere confirmación explícita. Consulta el [manual](docs/manual.md) para conocer esta diferencia.

No se declara aquí una URL pública de frontend o API. La publicación y las credenciales de demostración dependen de configurar los proyectos Firebase y hosting del equipo; no se incluyen usuarios ni contraseñas de prueba ficticios.

## Arquitectura

| Componente | Tecnología | Responsabilidad |
| --- | --- | --- |
| Web | Nuxt, Vue, Tailwind CSS | Interfaz, autenticación de usuario, formularios, importación CSV y gráficas |
| API | Python, FastAPI, Pydantic | Validación, autorización, recomendaciones y acceso a Firestore |
| Identidad | Firebase Authentication | Registro, inicio de sesión y tokens ID |
| Persistencia | Firebase Cloud Firestore | Perfiles, catálogo, fincas, códigos de vinculación, mediciones, alertas y tareas |

El navegador usa Firebase Authentication, pero accede a los datos de negocio mediante la API. La API verifica el token ID de Firebase y usa Firebase Admin para Firestore. Las reglas de Firestore deniegan el acceso directo desde clientes.

Más detalle:

- [Arquitectura y ejecución reproducible](docs/arquitectura.md)
- [Referencia HTTP de la API](docs/api.md)
- [Esquema de Firestore](docs/esquema-firestore.md)
- [Manual básico](docs/manual.md)
- [Formato y ejemplos CSV](docs/formato-csv.md)

## Requisitos

- Node.js `22.21+` o una versión compatible con Nuxt instalada.
- Python `3.10+`.
- Un proyecto Firebase con Authentication (proveedor correo/contraseña) y Cloud Firestore habilitados.
- Una identidad de Firebase Admin para la API; usa ADC o una cuenta de servicio local protegida.

## Configuración y ejecución local (Windows / PowerShell)

Desde la raíz del repositorio:

1. Configura los entornos:

   ```powershell
   Copy-Item .env.example apps/web/.env
   Copy-Item apps/api/.env.example apps/api/.env
   ```

   Completa las variables `NUXT_PUBLIC_FIREBASE_*` y `NUXT_PUBLIC_API_BASE_URL` en `apps/web/.env`. En `apps/api/.env`, configura `FRONTEND_ORIGINS` y las credenciales si no usarás ADC. Las variables `NUXT_PUBLIC_*` son configuración cliente pública, no claves privadas.

2. Instala y ejecuta la API:

   ```powershell
   py -3 -m venv apps/api/.venv
   & apps/api/.venv/Scripts/python.exe -m pip install -r apps/api/requirements.txt
   Set-Location apps/api
   .\.venv\Scripts\python.exe main.py
   ```

   La API queda en `http://localhost:8000`; su documentación interactiva está en `http://localhost:8000/docs`.

3. En una segunda terminal, instala y ejecuta la web:

   ```powershell
   Set-Location apps/web
   npm ci
   npm run dev
   ```

   Abre `http://localhost:3000`.

4. Carga el catálogo inicial en Firestore, si aún no existe. Configura `GOOGLE_APPLICATION_CREDENTIALS` con una ruta local protegida al JSON de servicio y ejecuta desde la raíz:

   ```powershell
   $env:GOOGLE_APPLICATION_CREDENTIALS = 'C:\ruta\protegida\firebase-admin.json'
   & apps/api/.venv/Scripts/python.exe scripts/seed_crops.py
   Remove-Item Env:GOOGLE_APPLICATION_CREDENTIALS
   ```

   No subas el archivo de cuenta de servicio al repositorio ni lo copies al frontend.

## Verificación

Desde la raíz:

```powershell
Set-Location apps/api
.\.venv\Scripts\python.exe -m unittest test_recommendations.py
Set-Location ..\web
npm run build
```

Consulta [arquitectura y ejecución reproducible](docs/arquitectura.md) para configuración de Firebase, reglas, permisos y notas de despliegue. Los resultados locales no sustituyen una prueba de integración contra un proyecto Firebase real.

## Seguridad y datos

- No guardes contraseñas, claves privadas ni archivos `.env` en Git.
- El `.env.example` contiene nombres de variables, no secretos.
- La cuenta de servicio de Firebase Admin tiene acceso privilegiado: limita sus permisos y guárdala fuera del repositorio.
- Eliminar una finca desde la aplicación también elimina sus mediciones y desvincula trabajadores; confirma antes de hacerlo.
- Las recomendaciones son orientativas, explicables y no sustituyen la valoración agronómica.

## Estructura principal

```text
apps/
  api/                 # API FastAPI y pruebas
  web/                 # Aplicación Nuxt
docs/                  # Manual, arquitectura, API y esquema de Firestore
evidencias/            # Capturas y CSV de demostración
firebase.json
firestore.rules
scripts/seed_crops.py  # Carga inicial del catálogo de cultivos
```
