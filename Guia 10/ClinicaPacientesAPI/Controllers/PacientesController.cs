using ClinicaPacientesAPI.Data;
using ClinicaPacientesAPI.Models;
using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;

namespace ClinicaPacientesAPI.Controllers;

// Indica que esta clase es un controlador de API.
[ApiController]
// Define la ruta del controlador.
// Si el controlador se llama PacientesController,
// la ruta será: api/pacientes
[Route("api/[controller]")]
public class PacientesController : ControllerBase
{
    // Referencia al contexto de base de datos.
    private readonly ClinicaDbContext _context;

    // El contexto se inyecta mediante el constructor.
    public PacientesController(ClinicaDbContext context)
    {
        _context = context;
    }

    // GET: api/pacientes
    // Devuelve la lista completa de pacientes registrados.
    [HttpGet]
    public async Task<ActionResult<IEnumerable<Paciente>>> Get()
    {
        // Consulta todos los pacientes almacenados en la base de datos.
        var pacientes = await _context.Pacientes.ToListAsync();

        // Devuelve la lista en una respuesta HTTP 200 OK.
        return Ok(pacientes);
    }

    // GET: api/pacientes/{id}
    // Busca un paciente específico por su Id.
    [HttpGet("{id}")]
    public async Task<ActionResult<Paciente>> GetById(int id)
    {
        // Busca el paciente por clave primaria.
        var paciente = await _context.Pacientes.FindAsync(id);

        // Si no se encuentra, devuelve 404 Not Found.
        if (paciente == null)
        {
            return NotFound(new
            {
                mensaje = "Paciente no encontrado."
            });
        }

        // Si existe, devuelve sus datos.
        return Ok(paciente);
    }

    // POST: api/pacientes
    // Registra un nuevo paciente en la base de datos.
    [HttpPost]
    public async Task<ActionResult<Paciente>> Post([FromBody] Paciente nuevoPaciente)
    {
        // Validación simple del nombre.
        if (string.IsNullOrWhiteSpace(nuevoPaciente.Nombre))
        {
            return BadRequest(new
            {
                mensaje = "El nombre del paciente es obligatorio."
            });
        }

        // Validación simple de la edad.
        if (nuevoPaciente.Edad <= 0)
        {
            return BadRequest(new
            {
                mensaje = "La edad debe ser mayor que cero."
            });
        }

        // Validación de historia clínica.
        if (string.IsNullOrWhiteSpace(nuevoPaciente.HistoriaClinica))
        {
            return BadRequest(new
            {
                mensaje = "La historia clínica es obligatoria."
            });
        }

        // Validación del área.
        if (string.IsNullOrWhiteSpace(nuevoPaciente.Area))
        {
            return BadRequest(new
            {
                mensaje = "El área es obligatoria."
            });
        }

        // Agrega el nuevo paciente al contexto.
        _context.Pacientes.Add(nuevoPaciente);

        // Guarda los cambios en la base de datos MySQL.
        await _context.SaveChangesAsync();

        // Devuelve una respuesta 201 Created con los datos registrados.
        return CreatedAtAction(nameof(GetById), new { id = nuevoPaciente.Id }, nuevoPaciente);
    }
}
