using ClinicaPacientesAPI.Data;
using Microsoft.EntityFrameworkCore;

var builder = WebApplication.CreateBuilder(args);

// Agrega los servicios necesarios para los controladores.
builder.Services.AddControllers();

// Agrega soporte para explorar endpoints.
builder.Services.AddEndpointsApiExplorer();

// Agrega soporte para Swagger/OpenAPI.
builder.Services.AddSwaggerGen();

// Obtiene la cadena de conexión definida en appsettings.json.
var connectionString = builder.Configuration.GetConnectionString("DefaultConnection");

// Registra el contexto de base de datos y especifica
// que se utilizará MySQL como proveedor de EF Core.
builder.Services.AddDbContext<ClinicaDbContext>(options =>
    options.UseMySql(
        connectionString,
        new MySqlServerVersion(new Version(8, 0, 36))
    ));

var app = builder.Build();

app.UseSwagger();
app.UseSwaggerUI();

// Crea un alcance de servicios temporal para obtener el DbContext
// y aplica automáticamente las migraciones pendientes al arrancar.
using (var scope = app.Services.CreateScope())
{
    var dbContext = scope.ServiceProvider.GetRequiredService<ClinicaDbContext>();

    // Aplica migraciones pendientes a la base de datos.
    // Si la base o la tabla no existen, EF Core intentará crearlas.
    dbContext.Database.Migrate();
}

// Middleware de autorización.
// En esta guía no hay autenticación todavía, pero se deja
// como parte de la estructura habitual del proyecto.
app.UseAuthorization();

// Mapea los controladores para que respondan a las rutas HTTP.
app.MapControllers();

// Inicia la aplicación.
app.Run();
