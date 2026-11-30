# Guía 10 — Docker Compose y Redes de Contenedores en Aplicaciones ASP.NET Core con MySQL

Arquitectura Orientada a Servicios · Universidad Andina del Cusco · 2026-2

Resolución de la Actividad 01 y del Ejercicio Propuesto 01.

## Repositorio

```
https://github.com/Calamar49/Clean-Arq/tree/main/Guia%2010
```

## Contenido

```
Guía 10/
  ClinicaPacientesAPI/        API ASP.NET Core + MySQL en Docker Compose
  capturas/                   evidencias de ejecución
  README.md
  Guía 10 - ... .pdf          enunciado original
```

## Puertos

| Servicio | Puerto del host | Puerto interno | Endpoint de prueba |
|---|---|---|---|
| API (`api`) | 8080 | 8080 | `/api/pacientes` |
| MySQL (`DB`) | 3307 | 3306 | — (acceso directo con un cliente MySQL) |

Swagger queda disponible en `http://localhost:8080/swagger`.

## Ejecución con Docker Compose

Desde la carpeta `ClinicaPacientesAPI`:

```
docker compose up -d --build
```

Comprobación y mantenimiento:

```
docker compose ps                     # estado de los dos contenedores
docker compose logs api               # registro de la API
docker compose down                   # detiene y elimina los contenedores
docker compose down -v                # además borra el volumen de datos de MySQL
```

## Migraciones

Las migraciones se aplican **automáticamente al arrancar la API** (`dbContext.Database.Migrate()`
en `Program.cs`), de modo que no hace falta ejecutar `dotnet ef database update` a mano tras
`docker compose up`.

Para crear una migración nueva durante el desarrollo, con la base de datos ya levantada
(`docker compose up -d DB`):

```
dotnet ef migrations add NombreDeLaMigracion
```

La fábrica `ClinicaDbContextFactory.cs` usa `127.0.0.1:3307` (el puerto expuesto al host) en vez
de `DB:3306` (el nombre interno de Docker Compose), porque el comando `dotnet ef` se ejecuta
desde Windows, fuera de la red interna de los contenedores.

## Decisiones tomadas

**.NET 10 en lugar de .NET 8.** El enunciado pide .NET 8, pero el equipo solo tiene instalado el
SDK de .NET 10. Se usó `net10.0` de forma coherente en el proyecto y en las imágenes base del
Dockerfile (`sdk:10.0` y `aspnet:10.0`). Es la misma decisión tomada en la Guía 09, por la misma
razón.

**EF Core 9 en vez de EF Core 10, con el proyecto en `net10.0`.** El paquete
`Pomelo.EntityFrameworkCore.MySql` (el conector de MySQL para EF Core) todavía no publica una
versión estable para EF Core 10: su última versión estable, `9.0.0`, exige
`Microsoft.EntityFrameworkCore.Relational` de la serie 9.x. Se fijaron explícitamente
`Microsoft.EntityFrameworkCore.Design` y `Pomelo.EntityFrameworkCore.MySql` en la versión
`9.0.0`. Esto no supone un riesgo: las bibliotecas de EF Core 9 corren sin problema sobre el
runtime de .NET 10, que mantiene compatibilidad binaria con versiones anteriores.

**Swashbuckle en lugar del Swagger minimalista de la plantilla.** La plantilla `dotnet new webapi`
en .NET 10 genera `AddOpenApi()` / `MapOpenApi()`, que expone el documento OpenAPI pero no una
interfaz visual de Swagger UI. El enunciado pide expresamente abrir
`http://localhost:8080/swagger` y ver la interfaz de Swagger (Paso 19), así que se reemplazó por
`Swashbuckle.AspNetCore`, que es el que produce esa interfaz.

**Healthcheck en el servicio `DB` y `depends_on: condition: service_healthy` en `api`.** El propio
enunciado advierte, en la sección 5.7: *"iniciar primero no siempre significa que la base de datos
ya esté completamente lista para recibir conexiones"*. El `docker-compose.yml` del enunciado usa
`depends_on` sin condición, que solo espera a que el contenedor **arranque**, no a que MySQL esté
listo para aceptar conexiones. Se añadió un `healthcheck` con `mysqladmin ping` y se condicionó el
arranque de la API a que ese healthcheck pase. Es la respuesta práctica a la advertencia que el
propio enunciado plantea sin resolver.

**Volumen nombrado para los datos de MySQL.** Sin un volumen, `docker compose down` borraría los
datos del contenedor. Se añadió `clinica_mysql_datos:/var/lib/mysql` para que los pacientes
registrados sobrevivan a un reinicio de los contenedores. Se eliminan solo con
`docker compose down -v`, de forma explícita.

**`USER $APP_UID` en el Dockerfile.** No lo pide el enunciado, pero por el mismo motivo que en la
Guía 09: la aplicación corre con un usuario sin privilegios en vez de root.

**`.dockerignore`.** Evita copiar `bin/` y `obj/` al contexto de construcción.

**Uso de la CLI en lugar del asistente gráfico de Visual Studio.** El proyecto se construyó
cuando Visual Studio todavía no estaba instalado en el equipo de trabajo; `dotnet new webapi`
genera exactamente la misma plantilla que produce el asistente. Visual Studio 2026 Community
(versión 18.10.2) se instaló después y se usó para inspeccionar el proyecto ya construido.

**Corrección de una vulnerabilidad conocida en una dependencia transitiva.** `Pomelo.EntityFrameworkCore.MySql`
arrastra `MySqlConnector` 2.4.0, con una vulnerabilidad de severidad media publicada
([GHSA-473q-m89c-ghf8](https://github.com/advisories/GHSA-473q-m89c-ghf8)): exposición de la
contraseña en modo TLS sin configurar. Se fijó explícitamente `MySqlConnector` en la versión
`2.6.2` (la restricción de Pomelo es un mínimo, no una versión fija), eliminando la advertencia
sin ningún conflicto. Compilación verificada con 0 advertencias tras el cambio.

## Nota sobre un error del enunciado

La sección 4 (Requisitos) de la guía menciona *"PostgreSQL en contenedor mediante Docker"*. Es una
errata: el resto del documento —el título, las bases teóricas, los pasos 07 a 19, y el ejercicio
propuesto— usa **MySQL** de principio a fin, sin ninguna mención adicional a PostgreSQL. Se
resolvió con MySQL, que es lo que exige la totalidad del desarrollo.

## Verificación realizada

Entorno: Docker Engine 29.9.3, MySQL 8.0 en contenedor Linux, API ASP.NET Core sobre
`aspnet:10.0`.

```
NAME                       IMAGE                     STATUS                   PORTS
clinica-api-contenedor     clinicapacientesapi-api   Up                       0.0.0.0:8080->8080/tcp
clinica-mysql-contenedor   mysql:8.0                 Up (healthy)             0.0.0.0:3307->3306/tcp
```

### Actividad 01 — Endpoints probados

| Comprobación | Resultado |
|---|---|
| `GET /swagger/index.html` | HTTP 200, interfaz visible con los 3 endpoints documentados |
| `GET /api/pacientes` (sin registros) | `[]` |
| `POST /api/pacientes` con datos válidos | HTTP 201, paciente creado con `id` asignado solo |
| `GET /api/pacientes` tras el registro | Devuelve el paciente recién creado |
| `GET /api/pacientes/1` | Devuelve el paciente por su Id |
| `GET /api/pacientes/99` (inexistente) | HTTP 404, `{"mensaje":"Paciente no encontrado."}` |
| `POST /api/pacientes` sin nombre | HTTP 400, `{"mensaje":"El nombre del paciente es obligatorio."}` |

### Ejercicio Propuesto 01 — Extensión del modelo

Se añadieron los seis campos pedidos (`Telefono`, `Direccion`, `FechaRegistro`, `Alergias`,
`NroOperaciones`, `EstadoCivil`) y se generó la migración `AgregarCamposPaciente`.

```
dotnet ef migrations add AgregarCamposPaciente
docker compose up -d --build api      # recrea la API; Migrate() aplica la migración al arrancar
```

Columnas resultantes en MySQL (`DESCRIBE Pacientes`):

```
Field            Type          Null   Key   Default
Id               int           NO     PRI   (auto_increment)
Nombre           longtext      NO
Edad             int           NO
HistoriaClinica  longtext      NO
Area             longtext      NO
Alergias         longtext      NO
Direccion        longtext      NO
EstadoCivil      tinyint(1)    NO           0
FechaRegistro    datetime(6)   NO           0001-01-01 00:00:00.000000
NroOperaciones   int           NO           0
Telefono         longtext      NO
```

Se registraron dos pacientes nuevos usando todos los campos ampliados y se verificó que
persisten correctamente:

```json
{"id":2,"nombre":"Luis Mamani","edad":45,"historiaClinica":"HC-002","area":"Cardiologia",
 "telefono":"984112233","direccion":"Av. El Sol 450, Cusco",
 "fechaRegistro":"2026-11-30T17:24:08.013Z","alergias":"Penicilina",
 "nroOperaciones":2,"estadoCivil":true}

{"id":3,"nombre":"Rosa Huanca","edad":28,"historiaClinica":"HC-003","area":"Pediatria",
 "telefono":"987654321","direccion":"Jr. Union 120, Cusco",
 "fechaRegistro":"2026-11-30T17:24:08.583Z","alergias":"",
 "nroOperaciones":0,"estadoCivil":false}
```

> **Observación técnica.** El paciente registrado *antes* de la segunda migración
> (`Ana Quispe`, id 1) quedó con `fechaRegistro` en `0001-01-01T00:00:00`. Es el comportamiento
> correcto de EF Core: al agregar una columna no anulable a una tabla que ya tiene filas, asigna
> el valor por defecto de MySQL a las filas existentes, porque esas filas nunca pasaron por el
> constructor de `Paciente` que habría puesto `DateTime.UtcNow`. Los registros creados *después*
> de la migración sí llevan la fecha real.

**Resultado esperado del ejercicio, contrastado:**
- ✅ La tabla `Pacientes` contiene los nuevos campos.
- ✅ Los datos persisten en MySQL (sobreviven a la recreación del contenedor de la API).
- ✅ La API devuelve correctamente la información ampliada, para los tres pacientes.

## Capturas

| Archivo | Contenido |
|---|---|
| `01_swagger_ui.jpg` | Interfaz de Swagger con los endpoints de `PacientesController` |
| `02_get_pacientes_con_campos_nuevos.jpg` | `GET /api/pacientes` mostrando los 3 pacientes con los campos del Ejercicio Propuesto 01 |
