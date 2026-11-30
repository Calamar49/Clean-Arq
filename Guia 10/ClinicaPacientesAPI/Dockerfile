# ----------------------------
# ETAPA 1: BUILD
# ----------------------------

# Usa la imagen SDK de .NET para restaurar,
# compilar y publicar la aplicación.
FROM mcr.microsoft.com/dotnet/sdk:10.0 AS build

# Define el directorio de trabajo dentro del contenedor.
WORKDIR /src

# Copia primero el archivo .csproj para aprovechar
# mejor la caché de Docker en la restauración de paquetes.
COPY ["ClinicaPacientesAPI.csproj", "./"]

# Restaura las dependencias NuGet del proyecto.
RUN dotnet restore "ClinicaPacientesAPI.csproj"

# Copia el resto de archivos del proyecto.
COPY . .

# Publica la aplicación en modo Release
# dentro de la carpeta /app/publish.
RUN dotnet publish "ClinicaPacientesAPI.csproj" -c Release -o /app/publish /p:UseAppHost=false

# ----------------------------
# ETAPA 2: RUNTIME
# ----------------------------

# Usa una imagen más ligera para ejecutar la aplicación.
FROM mcr.microsoft.com/dotnet/aspnet:10.0 AS final

# Define el directorio de trabajo final.
WORKDIR /app

# Copia los archivos publicados desde la etapa build.
COPY --from=build /app/publish .

# Corre con un usuario sin privilegios, no como root.
USER $APP_UID

# Documenta el puerto interno usado por la API.
EXPOSE 8080

# Configura la aplicación para escuchar en el puerto 8080.
ENV ASPNETCORE_URLS=http://+:8080

# Comando principal para iniciar la API.
ENTRYPOINT ["dotnet", "ClinicaPacientesAPI.dll"]
