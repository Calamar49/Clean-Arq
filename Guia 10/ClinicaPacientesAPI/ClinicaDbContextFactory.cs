using ClinicaPacientesAPI.Data;
using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Design;

namespace ClinicaPacientesAPI;

// Esta clase permite crear el DbContext en tiempo de diseño,
// por ejemplo cuando se ejecutan migraciones con dotnet ef.
public class ClinicaDbContextFactory : IDesignTimeDbContextFactory<ClinicaDbContext>
{
    public ClinicaDbContext CreateDbContext(string[] args)
    {
        // Se crean las opciones del contexto.
        var optionsBuilder = new DbContextOptionsBuilder<ClinicaDbContext>();

        // Para migraciones ejecutadas desde Windows o desde la terminal local,
        // se debe usar localhost y el puerto expuesto del contenedor MySQL.
        var connectionString =
            "Server=127.0.0.1;Port=3307;Database=BDClinica;User=root;Password=12345678;";

        // Configura MySQL como proveedor de Entity Framework Core.
        optionsBuilder.UseMySql(
            connectionString,
            new MySqlServerVersion(new Version(8, 0, 36))
        );

        // Devuelve una instancia lista del contexto.
        return new ClinicaDbContext(optionsBuilder.Options);
    }
}
