using ClinicaPacientesAPI.Models;
using Microsoft.EntityFrameworkCore;

namespace ClinicaPacientesAPI.Data;

// ClinicaDbContext representa la sesión de trabajo
// entre la aplicación y la base de datos.
// A través de este contexto, EF Core podrá:
// - consultar datos
// - insertar registros
// - actualizar información
// - eliminar datos
public class ClinicaDbContext : DbContext
{
    // El constructor recibe las opciones de configuración
    // del contexto, como por ejemplo la cadena de conexión.
    public ClinicaDbContext(DbContextOptions<ClinicaDbContext> options)
        : base(options)
    {
    }

    // Esta propiedad representa la tabla Pacientes.
    // EF Core utilizará esta definición para mapear
    // la clase Paciente a la base de datos.
    public DbSet<Paciente> Pacientes => Set<Paciente>();
}
