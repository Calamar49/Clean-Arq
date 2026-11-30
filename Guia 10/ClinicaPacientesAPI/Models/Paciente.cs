namespace ClinicaPacientesAPI.Models;

// La clase Paciente representa la información básica
// que se almacenará en la tabla de pacientes de la base de datos.
public class Paciente
{
    // Identificador único del paciente.
    // EF Core reconocerá esta propiedad como clave primaria.
    public int Id { get; set; }

    // Nombre completo del paciente.
    // Se inicializa con string.Empty para evitar valores nulos.
    public string Nombre { get; set; } = string.Empty;

    // Edad del paciente.
    public int Edad { get; set; }

    // Número o código de historia clínica.
    // Será útil como referencia interna del paciente.
    public string HistoriaClinica { get; set; } = string.Empty;

    // Área médica donde será atendido el paciente.
    public string Area { get; set; } = string.Empty;

    // --- Campos del Ejercicio Propuesto 01: extensión del modelo ---

    // Teléfono de contacto del paciente.
    public string Telefono { get; set; } = string.Empty;

    // Dirección de residencia del paciente.
    public string Direccion { get; set; } = string.Empty;

    // Fecha en la que el paciente fue registrado en el sistema.
    public DateTime FechaRegistro { get; set; } = DateTime.UtcNow;

    // Alergias conocidas del paciente. Cadena vacía si no tiene ninguna.
    public string Alergias { get; set; } = string.Empty;

    // Número de operaciones quirúrgicas que el paciente ha tenido.
    public int NroOperaciones { get; set; }

    // Estado civil del paciente.
    // El enunciado del ejercicio pide un campo booleano; se interpreta como
    // "¿tiene pareja o cónyuge registrado?": true = casado/conviviente,
    // false = soltero/otro. En un modelo real convendría una enumeración,
    // pero se respeta el tipo bool que pide literalmente la actividad.
    public bool EstadoCivil { get; set; }
}
