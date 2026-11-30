# -*- coding: utf-8 -*-
"""Genera el informe detallado y extendido de la Guía 10, listo para exportar a PDF.

Usa una plantilla de texto plano (no f-string) porque el cuerpo incluye bloques
completos de código C#, YAML y JSON llenos de llaves: escaparlas todas en un f-string
habría sido fragil y propenso a error. Las imágenes se insertan con un marcador
@@IMG:nombre@@ que se sustituye al final.
"""
import base64
import io
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")
AQUI = os.path.dirname(os.path.abspath(__file__))
SALIDA = os.path.join(AQUI, "informe.html")


def img_tag(nombre):
    ruta = os.path.join(AQUI, "capturas", nombre)
    if not os.path.exists(ruta):
        return '<div class="falta">captura pendiente: %s</div>' % nombre
    with open(ruta, "rb") as fh:
        b64 = base64.b64encode(fh.read()).decode("ascii")
    return '<img src="data:image/jpeg;base64,%s" alt="%s">' % (b64, nombre)


def archivo(ruta_relativa):
    ruta = os.path.join(AQUI, "ClinicaPacientesAPI", ruta_relativa)
    with io.open(ruta, encoding="utf-8-sig") as fh:
        return fh.read().rstrip("\n")


def esc(texto):
    """Escapa HTML dentro de bloques <pre> para que el codigo se vea literal."""
    return (texto.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


# ---------------------------------------------------------------------------
# Plantilla principal (texto plano). Los bloques de codigo se insertan despues
# con marcadores @@CODE:clave@@ para no pelear con llaves dentro de un f-string.
# ---------------------------------------------------------------------------
HTML = r"""<!doctype html>
<html lang="es"><head><meta charset="utf-8">
<title>Informe — Guía 10: Docker Compose y Redes de Contenedores</title>
<style>
  @page { size: A4; margin: 18mm 16mm 16mm; }
  * { box-sizing: border-box; }
  body { font-family: "Segoe UI", Calibri, system-ui, sans-serif; color: #1b2530;
         font-size: 10.5pt; line-height: 1.5; margin: 0; }

  .portada { text-align: center; padding-top: 55mm; }
  .portada .uni { font-size: 12pt; letter-spacing: .12em; text-transform: uppercase;
                  color: #4a5a6a; margin-bottom: 4mm; }
  .portada h1 { font-family: Georgia, serif; font-size: 26pt; color: #12305e;
                margin: 0 0 6mm; line-height: 1.25; }
  .portada .sub2 { font-size: 13pt; color: #333; font-style: italic; margin-bottom: 14mm; }
  .portada table.datos-portada { width: 70%; margin: 0 auto; font-size: 10.5pt; }
  .portada table.datos-portada td { padding: 3pt 6pt; text-align: left; border: none; }
  .portada table.datos-portada td.et { font-weight: 700; color: #12305e; width: 40%; }
  .portada .repo { margin-top: 18mm; font-size: 13pt; color: #12305e; font-weight: 700; }
  .portada .repo a { color: #12305e; }
  .repo-destacado { background: #12305e; color: #fff; padding: 9pt 13pt; border-radius: 4pt;
                    margin: 0 0 12pt; font-size: 10.5pt; text-align: center; }
  .repo-destacado a { color: #ffd978; font-weight: 700; word-break: break-all; }

  h1.titulo { font-family: Georgia, serif; font-size: 20pt; color: #12305e; margin: 0 0 4pt; }
  .sub { font-size: 10.5pt; color: #4a5a6a; font-style: italic; margin-bottom: 14pt;
         padding-bottom: 8pt; border-bottom: 2pt solid #c8a227; }

  h2 { font-family: Georgia, serif; font-size: 14pt; color: #fff; background: #12305e;
       padding: 6pt 10pt; border-radius: 3pt; margin: 20pt 0 9pt;
       break-after: avoid; page-break-after: avoid; }
  h3 { font-size: 11.5pt; color: #12305e; margin: 13pt 0 4pt;
       border-left: 3pt solid #c8a227; padding-left: 7pt;
       break-after: avoid; page-break-after: avoid; }
  h4 { font-size: 10.3pt; color: #1b4a8a; margin: 9pt 0 3pt; break-after: avoid; }

  p { margin: 0 0 7pt; text-align: justify; }
  ul, ol { margin: 0 0 8pt; padding-left: 17pt; }
  li { margin-bottom: 4pt; }
  b { color: #12305e; }
  code { font-family: Consolas, monospace; font-size: 9.5pt; background: #eef2f8;
         padding: 1pt 4pt; border-radius: 2pt; }
  pre { font-family: Consolas, monospace; font-size: 8.2pt; line-height: 1.42;
        background: #12305e; color: #dce6f4; padding: 8pt 10pt; border-radius: 3pt;
        white-space: pre-wrap; margin: 0 0 10pt; break-inside: avoid; overflow-wrap: break-word; }
  pre.codigo { background: #0d1b2a; color: #e3ecf5; }
  pre.consola { background: #000; color: #9fe39f; }

  table { width: 100%; border-collapse: collapse; font-size: 9pt; margin: 8pt 0 12pt; }
  th { background: #12305e; color: #fff; padding: 5pt 4pt; text-align: left; font-weight: 600; }
  td { padding: 4.5pt 4pt; border-bottom: 0.5pt solid #d8dfe8; vertical-align: top; }

  .caja { background: #f4f7fc; border-left: 3pt solid #1b4a8a; padding: 8pt 11pt;
          margin: 0 0 10pt; break-inside: avoid; }
  .decision { background: #eaf4ee; border-left: 3pt solid #117733; padding: 8pt 11pt;
              margin: 0 0 10pt; break-inside: avoid; }
  .alerta { background: #fdf4e8; border-left: 3pt solid #d4870f; padding: 8pt 11pt;
            margin: 0 0 10pt; break-inside: avoid; }
  .pendiente { background: #fbeaea; border-left: 3pt solid #c0392b; padding: 8pt 11pt;
               margin: 0 0 10pt; break-inside: avoid; }
  .decision .et, .alerta .et, .pendiente .et { font-weight: 700; font-size: 9pt;
       text-transform: uppercase; letter-spacing: .06em; display: block; margin-bottom: 2pt; }
  .decision .et { color: #117733; }
  .alerta .et { color: #c0833c; }
  .pendiente .et { color: #c0392b; }

  figure { margin: 0 0 14pt; break-inside: avoid; text-align: center; }
  figure img { max-width: 100%; border: 0.6pt solid #c3ccda; border-radius: 3pt; }
  figcaption { font-size: 9pt; color: #4a5a6a; margin-top: 4pt; text-align: left; }
  .falta { padding: 16mm; background: #f1f4f8; border: 0.6pt dashed #aab6c4;
           text-align: center; color: #8894a4; border-radius: 2mm; font-size: 9pt; }

  .paso { break-inside: avoid-page; margin-bottom: 12pt; }
  .paso .numero { display: inline-block; background: #c8a227; color: #12305e;
                  font-weight: 700; border-radius: 50%; width: 22pt; height: 22pt;
                  line-height: 22pt; text-align: center; margin-right: 6pt; font-size: 10pt; }
  .check { color: #117733; font-weight: 700; }
  .nuevo { page-break-before: always; }
  .pie { margin-top: 14pt; font-size: 9pt; color: #4a5a6a; border-top: 0.5pt solid #ccd4de;
         padding-top: 7pt; }
  .indice { list-style: none; padding-left: 0; }
  .indice li { border-bottom: 0.4pt dotted #ccd4de; padding: 3pt 0; }
  .indice b { font-size: 10pt; }
  .glosario dt { font-weight: 700; color: #12305e; margin-top: 7pt; }
  .glosario dd { margin: 2pt 0 0 0; text-align: justify; }
</style></head><body>

<!-- ============================= PORTADA ============================= -->
<div class="portada">
  <div class="uni">Universidad Andina del Cusco · Escuela Profesional de Ingeniería de Sistemas</div>
  <h1>Informe Detallado de Elaboración<br>Guía 10</h1>
  <div class="sub2">Docker Compose y Redes de Contenedores en Aplicaciones<br>ASP.NET Core con MySQL</div>

  <table class="datos-portada">
    <tr><td class="et">Asignatura</td><td>Arquitectura Orientada a Servicios</td></tr>
    <tr><td class="et">Semestre académico</td><td>2026-2</td></tr>
    <tr><td class="et">Ciclo</td><td>X</td></tr>
    <tr><td class="et">Categoría</td><td>Estudios Electivos de Especialidad (EEE)</td></tr>
    <tr><td class="et">Docente</td><td>Mtro. Ing. Luis Alvaro Monzón Condori</td></tr>
    <tr><td class="et">Duración</td><td>04 horas</td></tr>
    <tr><td class="et">Entregables</td><td>Actividad 01 (08 pts) + Ejercicio Propuesto 01 (12 pts) = 20 pts</td></tr>
  </table>

  <div class="repo">Repositorio: <a href="https://github.com/Calamar49/Clean-Arq/tree/main/Guia%2010">
  github.com/Calamar49/Clean-Arq/tree/main/Guia%2010</a></div>
</div>

<!-- ============================= INDICE ============================= -->
<div class="nuevo">
<h1 class="titulo">Índice</h1>
<div class="sub">Contenido del informe</div>
<ul class="indice">
  <li><b>1.</b> Resumen ejecutivo</li>
  <li><b>2.</b> Datos informativos y alcance de la guía</li>
  <li><b>3.</b> Competencias a seguir, contrastadas con lo logrado</li>
  <li><b>4.</b> Requisitos y entorno real de trabajo</li>
  <li><b>5.</b> Marco teórico ampliado</li>
  <li><b>6.</b> Diseño de la solución</li>
  <li><b>7.</b> Desarrollo paso a paso (Pasos 01 a 19)</li>
  <li><b>8.</b> Verificación y pruebas de la Actividad 01</li>
  <li><b>9.</b> Ejercicio Propuesto 01 — Extensión del modelo</li>
  <li><b>10.</b> Problemas encontrados y decisiones de ingeniería</li>
  <li><b>11.</b> Publicación en el repositorio</li>
  <li><b>12.</b> Conclusiones</li>
  <li><b>13.</b> Glosario de términos</li>
  <li><b>14.</b> Anexos — código fuente completo</li>
  <li><b>15.</b> Referencias</li>
</ul>
</div>

<!-- ============================= 1. RESUMEN ============================= -->
<div class="nuevo">
<h1 class="titulo">1. Resumen ejecutivo</h1>
<div class="sub">Qué se hizo y qué se obtuvo</div>

<div class="repo-destacado">Repositorio del proyecto:
<a href="https://github.com/Calamar49/Clean-Arq/tree/main/Guia%2010">
https://github.com/Calamar49/Clean-Arq/tree/main/Guia%2010</a></div>

<p>Este informe documenta la resolución completa de la Guía 10: la construcción de una
API ASP.NET Core que administra pacientes de una clínica, persistiendo en una base de
datos MySQL, con ambos servicios —API y base de datos— coordinados por un único archivo
<code>docker-compose.yml</code>. Cubre los dos entregables calificados: la <b>Actividad
01</b> (ejecutar la API y MySQL coordinados por Docker Compose) y el <b>Ejercicio
Propuesto 01</b> (ampliar el modelo de datos y verificar su persistencia).</p>

<p>El trabajo no se limitó a transcribir los pasos del enunciado: se auditó la guía antes
de empezar, se encontraron tres incongruencias reales dentro de su propio texto (una
mención a PostgreSQL que contradice el resto del documento, un salto de numeración entre
el Paso 17 y el Paso 19, y una advertencia sobre la disponibilidad de MySQL que el propio
<code>docker-compose.yml</code> de ejemplo no resuelve), y se tomaron seis decisiones de
ingeniería documentadas, cada una con su justificación técnica. El resultado final quedó
verificado en ejecución real —no simulada— y publicado en un repositorio de control de
versiones.</p>

<table>
<tr><th>Indicador</th><th>Resultado</th></tr>
<tr><td>Pasos de la Actividad 01 ejecutados</td><td class="check">19 de 19 (con la salvedad del Paso 18, inexistente en el enunciado)</td></tr>
<tr><td>Endpoints verificados</td><td class="check">7 casos (200, 201, 404, 400) contra el servicio real</td></tr>
<tr><td>Ejercicio Propuesto 01</td><td class="check">Completo: 6 campos añadidos, migración generada, 3 pacientes persistidos</td></tr>
<tr><td>Contenedores en ejecución simultánea</td><td class="check">2 (API + MySQL), con healthcheck</td></tr>
<tr><td>Repositorio</td><td class="check">Publicado y verificado por HTTP 200</td></tr>
</table>
</div>

<!-- ============================= 2. DATOS Y ALCANCE ============================= -->
<div class="nuevo">
<h2>2. Datos informativos y alcance de la guía</h2>

<p>La guía fue emitida por la Dirección de Desarrollo Académico de la Universidad Andina
del Cusco, para la asignatura Arquitectura Orientada a Servicios, categoría Estudios
Electivos de Especialidad, con una duración estimada de 4 horas. El objetivo pedagógico
declarado en su sección 5.1 es que el estudiante entienda por qué, en aplicaciones
reales, una API casi nunca trabaja sola: necesita conectarse a una base de datos, y si
cada integrante del equipo la instalara manualmente en su propio equipo aparecerían
problemas de versiones distintas, configuraciones diferentes, credenciales inconsistentes,
puertos ocupados y dificultad para replicar el entorno. Docker Compose resuelve ese
problema permitiendo levantar tanto la API como la base de datos de forma controlada,
ordenada y repetible, con un solo comando.</p>

<p>La guía exige dos entregables, con 20 puntos en total:</p>
<table>
<tr><th>Criterio</th><th>Descripción</th><th>Puntaje</th></tr>
<tr><td>Actividad 01</td><td>Desarrollo de la Actividad 01 de la Guía</td><td>08</td></tr>
<tr><td>Ejercicio Propuesto 01</td><td>Desarrollo del Ejercicio Propuesto 01</td><td>12</td></tr>
<tr><td colspan="2"><b>Total</b></td><td><b>20</b></td></tr>
</table>

<h3>2.1 Escenario planteado</h3>
<p>El enunciado plantea un caso realista: una clínica necesita un pequeño sistema para
registrar pacientes. La información no debe quedarse en memoria —se perdería al reiniciar
el servicio— sino almacenarse en una base de datos real. Para evitar instalaciones
manuales y que la solución funcione igual en cualquier equipo, se exige construirla con
tres piezas: un contenedor para la API ASP.NET Core, un contenedor para MySQL, y un
archivo <code>docker-compose.yml</code> que levante ambos coordinadamente.</p>
</div>

<!-- ============================= 3. COMPETENCIAS ============================= -->
<div class="nuevo">
<h2>3. Competencias a seguir, contrastadas con lo logrado</h2>

<p>La guía enumera seis competencias que el estudiante debe alcanzar al finalizarla. Se
listan a continuación junto con la evidencia concreta de este trabajo que las cubre.</p>

<table>
<tr><th style="width:46%">Competencia exigida</th><th>Cómo se cubrió</th></tr>
<tr><td>Comprender el propósito de Docker Compose en escenarios con múltiples contenedores</td>
    <td>Un único <code>docker-compose.yml</code> coordina dos contenedores (API y MySQL) con <code>docker compose up -d --build</code>, en vez de levantarlos por separado con <code>docker run</code> como en la Guía 09</td></tr>
<tr><td>Explicar cómo funciona la comunicación entre contenedores dentro de una red Docker</td>
    <td>Sección 5 de este informe (marco teórico) y la cadena de conexión real <code>Server=DB;Port=3306;...</code>, que usa el nombre del servicio como host</td></tr>
<tr><td>Configurar una solución compuesta por una API ASP.NET Core y una base de datos MySQL</td>
    <td>Proyecto <code>ClinicaPacientesAPI</code> completo, con Entity Framework Core y el conector Pomelo para MySQL</td></tr>
<tr><td>Interpretar la utilidad del archivo <code>docker-compose.yml</code></td>
    <td>Anexo 14.6 reproduce el archivo completo con cada línea explicada</td></tr>
<tr><td>Ejecutar, detener y reconstruir servicios con Docker Compose</td>
    <td>Comandos reales documentados en la sección 7: <code>up -d</code>, <code>up -d --build</code>, <code>ps</code>, <code>down</code></td></tr>
<tr><td>Comprender el uso del nombre del servicio como mecanismo de comunicación interna entre contenedores</td>
    <td>Sección 5.3, con la explicación de la red Bridge y el servidor DNS interno de Docker</td></tr>
<tr><td>Analizar buenas prácticas iniciales para trabajar con aplicaciones multi-contenedor</td>
    <td>Sección 10: healthcheck, volumen nombrado, usuario sin privilegios, <code>.dockerignore</code></td></tr>
</table>
</div>

<!-- ============================= 4. REQUISITOS ============================= -->
<div class="nuevo">
<h2>4. Requisitos y entorno real de trabajo</h2>

<p>La guía enumera cinco requisitos en su sección 4. Se contrastan contra lo realmente
disponible en el equipo de trabajo:</p>

<table>
<tr><th>Requisito del enunciado</th><th>Disponible en el equipo</th><th>Resolución</th></tr>
<tr><td>Visual Studio 2022 o superior</td><td>No instalado durante la construcción; instalado después (Visual Studio 2026 Community, versión 18.10.2)</td><td>Se usó la CLI de .NET (<code>dotnet new</code>, <code>dotnet add</code>, <code>dotnet ef</code>), que genera exactamente los mismos archivos que produce el asistente de Visual Studio. Ver Decisión 7, sección 10.</td></tr>
<tr><td>.NET 8 SDK</td><td>.NET 10.0.401 instalado</td><td>Se usó <code>net10.0</code> de forma coherente en todo el proyecto. Ver Decisión 1, sección 10.1.</td></tr>
<tr><td>Docker Desktop instalado y operativo</td><td class="check">Sí, Docker Engine 29.9.3</td><td>Sin cambios</td></tr>
<tr><td><i>"PostgreSQL en contenedor mediante Docker"</i></td><td>—</td><td>Errata del enunciado: ver Decisión 6, sección 10.5. Se usó <b>MySQL</b>, consistente con el resto del documento.</td></tr>
<tr><td>Conocimientos de C#, ASP.NET Core Web API, Docker básico, Dockerfile, puertos y contenedores</td><td class="check">Aplicados en la Guía 09 (precedente directo de esta guía)</td><td>Sin cambios</td></tr>
</table>

<h3>4.1 Versiones exactas usadas</h3>
<table>
<tr><th>Componente</th><th>Versión</th></tr>
<tr><td>SDK de .NET</td><td>10.0.401</td></tr>
<tr><td>Docker Engine</td><td>29.9.3</td></tr>
<tr><td>Imagen de MySQL</td><td><code>mysql:8.0</code></td></tr>
<tr><td>Microsoft.EntityFrameworkCore.Design</td><td>9.0.0</td></tr>
<tr><td>Pomelo.EntityFrameworkCore.MySql</td><td>9.0.0</td></tr>
<tr><td>Swashbuckle.AspNetCore</td><td>7.2.0</td></tr>
<tr><td>dotnet-ef (herramienta global)</td><td>11.0.0</td></tr>
<tr><td>MySqlConnector (corregido, Decisión 8)</td><td>2.6.2</td></tr>
</table>
</div>

<!-- ============================= 5. MARCO TEORICO ============================= -->
<div class="nuevo">
<h2>5. Marco teórico ampliado</h2>

<p>Esta sección desarrolla, con más profundidad de la que ofrece el propio enunciado, los
conceptos que sostienen toda la guía: qué es una red de contenedores, cómo resuelven los
contenedores el nombre de otro servicio, y por qué el arranque de un contenedor no
garantiza que el servicio que contiene ya esté listo.</p>

<h3>5.1 De contenedores sueltos a Docker Compose</h3>
<p>En la Guía 09 cada contenedor se creaba y conectaba a mano, con comandos
<code>docker build</code> y <code>docker run</code> independientes, uno por servicio. Eso
funciona cuando hay un solo contenedor, pero se vuelve frágil en cuanto hay más de uno:
hay que recordar en qué orden levantarlos, qué red usar para que se vean entre sí, y
repetir manualmente todos los parámetros cada vez. <b>Docker Compose</b> reemplaza esa
secuencia de comandos sueltos por un único archivo declarativo,
<code>docker-compose.yml</code>, donde cada contenedor se describe como un
<i>servicio</i>, y el comando <code>docker compose up</code> se encarga de construir las
imágenes que falten, crear la red, levantar los contenedores en el orden correcto y
conectarlos entre sí.</p>

<h3>5.2 Qué es realmente un contenedor</h3>
<p>Un contenedor no es una máquina virtual: no arranca un sistema operativo completo.
Es un proceso del sistema operativo anfitrión, aislado mediante mecanismos del propio
kernel de Linux (namespaces y cgroups), que ve su propio sistema de archivos, su propia
tabla de procesos y su propia pila de red, aunque en realidad comparte el mismo kernel que
el resto de contenedores y que el equipo anfitrión. Por eso un contenedor arranca en
milisegundos y pesa megabytes, mientras que una máquina virtual arranca en segundos o
minutos y pesa gigabytes.</p>

<h3>5.3 La red interna y el nombre del servicio como mecanismo de descubrimiento</h3>
<p>Cuando <code>docker compose up</code> levanta los servicios definidos en un mismo
archivo, crea automáticamente una <b>red Bridge privada</b> exclusiva para ese proyecto
(en este caso, <code>clinicapacientesapi_default</code>) y conecta a ella todos los
contenedores que define. Dentro de esa red, Docker ejecuta un <b>servidor DNS interno</b>
que resuelve el <i>nombre del servicio</i> —tal como aparece escrito en el
<code>docker-compose.yml</code>, en este caso <code>DB</code>— a la dirección IP interna
que le tocó a ese contenedor en esa red.</p>

<div class="caja">
<p style="margin-bottom:0">Esto explica por qué la cadena de conexión de la API usa
<code>Server=DB;Port=3306;...</code> y no <code>Server=localhost;...</code>.
<code>localhost</code>, dentro de un contenedor, se refiere al propio contenedor, nunca a
otro. <code>DB</code>, en cambio, es resuelto por el DNS interno de Docker hacia la IP
real del contenedor de MySQL, sin que nadie tenga que conocer esa IP de antemano ni
codificarla en ningún lado. Si el contenedor de MySQL se destruye y se vuelve a crear con
una IP distinta, el nombre <code>DB</code> lo sigue encontrando igual: el acoplamiento es
por nombre, no por dirección.</p>
</div>

<h3>5.4 Puerto interno frente a puerto publicado</h3>
<p>Todo contenedor tiene un puerto <i>interno</i>, el que su proceso realmente escucha
(MySQL escucha siempre en el 3306 dentro del contenedor, sea cual sea la configuración
externa). La directiva <code>ports: - "3307:3306"</code> del <code>docker-compose.yml</code>
<b>publica</b> ese puerto interno hacia un puerto del equipo anfitrión —en este caso, el
3307—, de modo que una herramienta ejecutada fuera de Docker (como <code>dotnet ef</code>
corriendo en Windows) puede alcanzar la base de datos por
<code>127.0.0.1:3307</code>. Un contenedor que está <i>dentro</i> de la misma red, como la
API, no necesita ese puerto publicado en absoluto: le basta con el puerto interno 3306 y
el nombre del servicio.</p>

<h3>5.5 Variables de entorno y creación automática de la base de datos</h3>
<p>La imagen oficial <code>mysql:8.0</code> incluye, en su arranque, un guion que lee
ciertas variables de entorno y actúa según ellas. <code>MYSQL_ROOT_PASSWORD</code>
establece la contraseña del usuario administrador <code>root</code>;
<code>MYSQL_DATABASE</code> hace que, si esa base de datos no existe todavía, la cree
automáticamente antes de aceptar conexiones. Esto es lo que permite que la primera vez
que se levanta el proyecto, la base de datos <code>BDClinica</code> ya exista sin que
nadie tenga que crearla a mano con una herramienta externa.</p>

<h3>5.6 Por qué "iniciar primero" no es lo mismo que "estar listo"</h3>
<p>Docker puede garantizar el <i>orden de arranque</i> de los contenedores
(<code>depends_on</code>), pero por defecto no garantiza que el proceso dentro de ese
contenedor ya esté en condiciones de aceptar trabajo. MySQL, en particular, tarda varios
segundos en inicializar sus estructuras internas después de que el proceso arranca. Si la
API intenta conectarse en ese intervalo, la conexión falla aunque el contenedor de MySQL
ya figure como "en ejecución". Un <b>healthcheck</b> resuelve esto: es un comando que
Docker ejecuta periódicamente dentro del propio contenedor (aquí,
<code>mysqladmin ping</code>) para decidir si ese servicio está realmente sano, y la
condición <code>depends_on: DB: condition: service_healthy</code> hace que el contenedor
de la API ni siquiera empiece a arrancar hasta que ese chequeo pase. La sección 10.3 de
este informe detalla por qué esto era necesario y qué decía la guía al respecto sin
resolverlo.</p>

<h3>5.7 Entity Framework Core y el patrón Code-First</h3>
<p>Entity Framework Core (EF Core) es el ORM (mapeador objeto-relacional) oficial de
.NET. En el enfoque <i>Code-First</i> que usa esta guía, el programador escribe primero
las clases de C# (el <i>modelo</i>, aquí <code>Paciente</code>) y EF Core deriva de ellas
el esquema de la base de datos, en vez de partir de tablas ya existentes.
<code>DbContext</code> es la clase que representa la sesión de trabajo contra la base de
datos; cada propiedad <code>DbSet&lt;T&gt;</code> que expone corresponde a una tabla.</p>

<h3>5.8 Migraciones: el historial versionado del esquema</h3>
<p>Cada vez que el modelo cambia, EF Core puede generar una <b>migración</b>: una clase de
C# que contiene, en código, las instrucciones SQL necesarias para llevar la base de datos
del estado anterior al nuevo (método <code>Up</code>) y para deshacerlo (método
<code>Down</code>). Las migraciones quedan versionadas junto al código fuente, de modo que
el esquema de la base de datos tiene historial, igual que el propio código. En este
proyecto se generaron dos: <code>InitialCreate</code> (la tabla <code>Pacientes</code>
con los cinco campos originales) y <code>AgregarCamposPaciente</code> (los seis campos del
Ejercicio Propuesto 01).</p>

<h3>5.9 Tiempo de ejecución frente a tiempo de diseño</h3>
<p>Cuando la aplicación corre dentro de Docker, necesita conectarse a la base de datos por
el nombre del servicio (<code>DB</code>). Pero cuando un desarrollador ejecuta
<code>dotnet ef migrations add</code> desde Windows para generar una migración nueva, ese
comando corre <i>fuera</i> de la red de Docker y <code>DB</code> no significa nada para
él. Por eso existe <code>IDesignTimeDbContextFactory&lt;T&gt;</code>: una interfaz que le
dice a la herramienta <code>dotnet ef</code> cómo construir el <code>DbContext</code> con
una cadena de conexión distinta (<code>127.0.0.1:3307</code>), exclusiva para ese momento
de diseño, sin tocar la cadena de conexión real que usa la aplicación en producción.</p>

<h3>5.10 Construcción en dos etapas (multi-stage build)</h3>
<p>Compilar una aplicación .NET requiere el SDK completo, que pesa cerca de un gigabyte.
Pero para <i>ejecutar</i> la aplicación ya compilada basta con el runtime de ASP.NET Core,
mucho más liviano. Un <code>Dockerfile</code> multi-etapa aprovecha esto: una primera
etapa (<code>build</code>), basada en la imagen del SDK, compila y publica la aplicación;
una segunda etapa (<code>final</code>), basada en la imagen ligera del runtime, copia
<i>solo</i> el resultado ya publicado. El SDK nunca viaja a la imagen final: se queda
atrás, en una etapa intermedia que Docker descarta.</p>
</div>

<!-- ============================= 6. DISEÑO DE LA SOLUCION ============================= -->
<div class="nuevo">
<h2>6. Diseño de la solución</h2>

<h3>6.1 Arquitectura general</h3>
<pre>
                    red interna: clinicapacientesapi_default
   ┌───────────────────────────────────────────────────────────────┐
   │                                                                 │
   │   ┌─────────────────────────┐        ┌─────────────────────┐  │
   │   │  contenedor: api          │        │  contenedor: DB       │  │
   │   │  clinica-api-contenedor   │──DB:3306──▶  clinica-mysql-     │  │
   │   │  ASP.NET Core / .NET 10   │        │  contenedor          │  │
   │   │  puerto interno 8080      │        │  mysql:8.0            │  │
   │   └─────────────┬─────────────┘        │  puerto interno 3306  │  │
   │                 │                      └──────────┬──────────┘  │
   └─────────────────┼─────────────────────────────────┼─────────────┘
                      │                                  │
              host:8080 ───▶ navegador            host:3307 ───▶ dotnet ef
             (Swagger, API REST)                 (migraciones, DBeaver, etc.)

   Volumen nombrado "clinica_mysql_datos" ── persiste /var/lib/mysql
</pre>

<h3>6.2 Modelo de datos final</h3>
<table>
<tr><th>Campo</th><th>Tipo</th><th>Origen</th></tr>
<tr><td>Id</td><td>int (autoincremental)</td><td>Actividad 01</td></tr>
<tr><td>Nombre</td><td>string</td><td>Actividad 01</td></tr>
<tr><td>Edad</td><td>int</td><td>Actividad 01</td></tr>
<tr><td>HistoriaClinica</td><td>string</td><td>Actividad 01</td></tr>
<tr><td>Area</td><td>string</td><td>Actividad 01</td></tr>
<tr><td>Telefono</td><td>string</td><td>Ejercicio Propuesto 01</td></tr>
<tr><td>Direccion</td><td>string</td><td>Ejercicio Propuesto 01</td></tr>
<tr><td>FechaRegistro</td><td>DateTime</td><td>Ejercicio Propuesto 01</td></tr>
<tr><td>Alergias</td><td>string</td><td>Ejercicio Propuesto 01</td></tr>
<tr><td>NroOperaciones</td><td>int</td><td>Ejercicio Propuesto 01</td></tr>
<tr><td>EstadoCivil</td><td>bool</td><td>Ejercicio Propuesto 01</td></tr>
</table>

<h3>6.3 Endpoints expuestos</h3>
<table>
<tr><th>Método</th><th>Ruta</th><th>Función</th></tr>
<tr><td>GET</td><td><code>/api/pacientes</code></td><td>Lista todos los pacientes</td></tr>
<tr><td>GET</td><td><code>/api/pacientes/{id}</code></td><td>Consulta un paciente por Id (404 si no existe)</td></tr>
<tr><td>POST</td><td><code>/api/pacientes</code></td><td>Registra un paciente nuevo (400 si falla alguna validación)</td></tr>
</table>
</div>

<!-- ============================= 7. DESARROLLO PASO A PASO ============================= -->
<div class="nuevo">
<h2>7. Desarrollo paso a paso de la Actividad 01</h2>
<p>Esta sección detalla, de forma minuciosa, cada uno de los 19 pasos del enunciado. Cada
paso se documenta con la misma estructura: <b>objetivo</b> (qué se busca lograr),
<b>procedimiento</b> (qué se ejecutó, con el comando o el código exacto),
<b>justificación técnica</b> (por qué se hizo así y no de otra forma) y
<b>verificación</b> (la evidencia real, tomada de la ejecución efectiva del paso, no
simulada). Donde el paso cubre una de las seis competencias de la sección 3, se indica
explícitamente.</p>

<div class="paso">
<h3><span class="numero">01</span>Crear el proyecto ASP.NET Core Web API</h3>

<h4>Objetivo</h4>
<p>Generar el esqueleto inicial del proyecto: un Web API en C# sobre .NET, con soporte de
controladores, listo para recibir el resto de la configuración.</p>

<h4>Procedimiento</h4>
<p>El enunciado describe este paso dentro del asistente gráfico de Visual Studio ("Crear un
nuevo proyecto" → elegir la plantilla → completar nombre de proyecto, de solución y
framework). Al momento de construir el proyecto, Visual Studio no estaba disponible
(Decisión 7, sección 10), así que se ejecutó el comando equivalente por línea de
comandos, que internamente invoca la misma plantilla que usa el asistente visual:</p>
<pre class="consola">dotnet new webapi -n ClinicaPacientesAPI -f net10.0 --use-controllers -o ClinicaPacientesAPI</pre>
<p>Desglose de cada parámetro:</p>
<table>
<tr><th>Parámetro</th><th>Valor</th><th>Equivale, en el asistente de Visual Studio, a</th></tr>
<tr><td><code>new webapi</code></td><td>—</td><td>Elegir la plantilla "ASP.NET Core Web API"</td></tr>
<tr><td><code>-n</code></td><td><code>ClinicaPacientesAPI</code></td><td>El campo "Nombre del proyecto"</td></tr>
<tr><td><code>-f</code></td><td><code>net10.0</code></td><td>El menú desplegable "Framework" (ver Decisión 1)</td></tr>
<tr><td><code>--use-controllers</code></td><td>—</td><td>La casilla que decide entre controladores tradicionales o endpoints mínimos</td></tr>
<tr><td><code>-o</code></td><td><code>ClinicaPacientesAPI</code></td><td>La carpeta de destino del proyecto</td></tr>
</table>

<h4>Justificación técnica</h4>
<p><code>--use-controllers</code> es la decisión más importante de este paso: por defecto,
la plantilla más reciente de .NET genera el estilo de <i>endpoints mínimos</i>
(<code>app.MapGet(...)</code> directamente en <code>Program.cs</code>), que no es el estilo
que pide el resto de la guía. El enunciado, en su Paso 11, pide explícitamente una clase
<code>PacientesController</code> con atributos <code>[ApiController]</code> y
<code>[HttpGet]</code>: el estilo de controlador tradicional, orientado a objetos, no el de
funciones sueltas. Por eso se forzó esa bandera desde la creación del proyecto.</p>

<h4>Verificación</h4>
<p>Salida real del comando:</p>
<pre class="consola">La plantilla "ASP.NET Core Web API" se creó correctamente.
Procesando acciones posteriores a la creación...
Restaurando ClinicaPacientesAPI.csproj:
  Se ha restaurado ClinicaPacientesAPI.csproj (en 2.73 s).
Restauración realizada correctamente.</pre>
<p style="margin-bottom:0"><b>Competencia cubierta:</b> ninguna de las seis directamente;
es el paso habilitante sobre el que se apoyan todas.</p>
</div>

<div class="paso">
<h3><span class="numero">02</span>Verificar la estructura inicial del proyecto</h3>

<h4>Objetivo</h4>
<p>Confirmar que la plantilla generó los archivos esperados, y dejar el proyecto limpio de
contenido de ejemplo que no corresponde a esta guía.</p>

<h4>Procedimiento</h4>
<p>Estructura real obtenida tras el Paso 01:</p>
<pre class="consola">ClinicaPacientesAPI/
├── Controllers/            (vacía: WeatherForecastController.cs eliminado)
├── Properties/
│   └── launchSettings.json
├── appsettings.json
├── appsettings.Development.json
├── Program.cs
├── ClinicaPacientesAPI.csproj
└── ClinicaPacientesAPI.http</pre>
<p>Se eliminaron explícitamente los dos archivos de ejemplo que trae la plantilla por
defecto: <code>WeatherForecast.cs</code> (en la raíz) y
<code>Controllers/WeatherForecastController.cs</code>, por no formar parte del dominio de
esta guía (pacientes de una clínica).</p>

<h4>Justificación técnica</h4>
<p>El propio enunciado, en este mismo paso, explica el papel de cada archivo —y esa
explicación se reproduce aquí por ser información directamente útil para entender el
proyecto, no relleno—:</p>
<table>
<tr><th>Archivo o carpeta</th><th>Papel que cumple</th></tr>
<tr><td><code>Program.cs</code></td><td>Configura la aplicación: servicios, middleware y arranque</td></tr>
<tr><td><code>appsettings.json</code></td><td>Almacena configuraciones, como la cadena de conexión</td></tr>
<tr><td><code>Controllers/</code></td><td>Contiene los endpoints de la API</td></tr>
<tr><td><code>ClinicaPacientesAPI.csproj</code></td><td>Define las dependencias (paquetes NuGet) del proyecto</td></tr>
</table>

<h4>Verificación</h4>
<p style="margin-bottom:0">Confirmado por inspección directa del sistema de archivos tras la
limpieza: ningún archivo de la plantilla de ejemplo permaneció en el proyecto final (ni en
el repositorio publicado, Anexo 14).</p>
</div>

<div class="paso">
<h3><span class="numero">03</span>Instalar los paquetes necesarios</h3>

<h4>Objetivo</h4>
<p>Incorporar al proyecto las bibliotecas externas necesarias: el ORM (Entity Framework
Core), el conector específico de MySQL, y la herramienta de línea de comandos para
gestionar migraciones.</p>

<h4>Procedimiento</h4>
<p>La guía pide <code>Microsoft.EntityFrameworkCore</code>,
<code>Microsoft.EntityFrameworkCore.Design</code> y
<code>Pomelo.EntityFrameworkCore.MySql</code>. Al intentar instalar las versiones más
recientes se produjo el primer obstáculo real del trabajo, documentado en detalle en la
Decisión 2 (sección 10). Las versiones finalmente instaladas:</p>
<pre class="consola">dotnet add package Microsoft.EntityFrameworkCore.Design --version 9.0.0
dotnet add package Pomelo.EntityFrameworkCore.MySql --version 9.0.0
dotnet add package Swashbuckle.AspNetCore --version 7.2.0
dotnet tool install --global dotnet-ef</pre>
<p>Más adelante, tras una revisión de seguridad tardía, se añadió un cuarto paquete para
corregir una vulnerabilidad en una dependencia transitiva (Decisión 8):</p>
<pre class="consola">dotnet add package MySqlConnector --version 2.6.2</pre>

<h4>Justificación técnica</h4>
<ul>
<li><b><code>Microsoft.EntityFrameworkCore.Design</code></b>: no se usa en tiempo de
ejecución; aporta las herramientas de diseño (generación de migraciones) que invoca
<code>dotnet ef</code>. Por eso en el <code>.csproj</code> lleva
<code>PrivateAssets="all"</code>: no debe propagarse a quien consuma este proyecto como
dependencia.</li>
<li><b><code>Pomelo.EntityFrameworkCore.MySql</code></b>: EF Core es agnóstico del motor de
base de datos; Pomelo es el proveedor (<i>provider</i>) que traduce las operaciones de EF
Core al dialecto SQL de MySQL. No existe un paquete oficial de Microsoft para MySQL, a
diferencia de SQL Server o PostgreSQL.</li>
<li><b><code>Swashbuckle.AspNetCore</code></b> no lo pide literalmente este paso de la
guía, pero fue necesario para que el Paso 19 funcione tal como lo describe el enunciado
(Decisión 3).</li>
<li><b><code>MySqlConnector</code> 2.6.2</b>: fijado explícitamente por encima del mínimo
que exige Pomelo, para cerrar la vulnerabilidad de severidad media
<a href="https://github.com/advisories/GHSA-473q-m89c-ghf8">GHSA-473q-m89c-ghf8</a>
(Decisión 8).</li>
</ul>

<h4>Verificación</h4>
<p style="margin-bottom:0">Contenido final de <code>ClinicaPacientesAPI.csproj</code>
reproducido íntegro en el Anexo 14.1. Compilación limpia confirmada en el Paso 16 y de
nuevo tras la Decisión 8: <b>0 advertencias, 0 errores</b>.</p>
</div>

<div class="paso">
<h3><span class="numero">04</span>Crear las carpetas del proyecto</h3>

<h4>Objetivo</h4>
<p>Organizar el código por responsabilidad, separando el modelo de dominio del acceso a
datos, antes de escribir ninguna clase.</p>

<h4>Procedimiento</h4>
<pre class="consola">mkdir Models
mkdir Data</pre>

<h4>Justificación técnica</h4>
<p style="margin-bottom:0">Es una separación mínima de capas: <code>Models/</code> contendrá
las clases de dominio (aquí, <code>Paciente</code>), que no saben nada de bases de datos;
<code>Data/</code> contendrá la configuración de acceso a datos (<code>ClinicaDbContext</code>),
que sí depende de EF Core. Mantener esa frontera facilita, por ejemplo, cambiar de proveedor
de base de datos sin tocar el modelo.</p>
</div>

<div class="paso">
<h3><span class="numero">05</span>Crear el modelo Paciente</h3>

<h4>Objetivo</h4>
<p>Definir la clase de C# que EF Core convertirá, por convención (enfoque Code-First,
sección 5.7), en la tabla <code>Pacientes</code> de MySQL.</p>

<h4>Procedimiento</h4>
<p>Contenido final de <code>Models/Paciente.cs</code> (incluye ya los campos del Ejercicio
Propuesto 01, añadidos en el paso correspondiente de la sección 9; se muestra aquí
completo, en su versión final, para no repetir el archivo dos veces):</p>
@@CODE:paciente@@

<h4>Justificación técnica</h4>
<ul>
<li><b><code>public int Id</code></b>: EF Core reconoce por convención una propiedad
llamada <code>Id</code> (o <code>&lt;NombreClase&gt;Id</code>) como clave primaria, y al
ser de tipo <code>int</code>, la configura como autoincremental sin anotaciones
adicionales.</li>
<li><b>Los campos <code>string</code> se inicializan en <code>string.Empty</code></b>, no se
dejan en su valor por defecto (<code>null</code>). Con <code>Nullable</code> activado en el
<code>.csproj</code>, el compilador advertiría de una posible referencia nula si no se
inicializaran; además, evita que EF Core intente mapear la columna como anulable cuando el
negocio exige que el dato siempre exista.</li>
<li><b><code>FechaRegistro</code> se inicializa en <code>DateTime.UtcNow</code></b>, no en
la hora local del servidor: usar tiempo universal coordinado evita ambigüedades si la
aplicación o la base de datos cambiaran de zona horaria.</li>
</ul>

<h4>Verificación</h4>
<p style="margin-bottom:0">El proyecto compiló sin errores con esta clase incorporada
(confirmado junto con el resto del código en el Paso 16). El esquema resultante en MySQL se
verifica en la sección 9.3.</p>
</div>

<div class="paso">
<h3><span class="numero">06</span>Crear el contexto de base de datos</h3>

<h4>Objetivo</h4>
<p>Crear la clase que representa la sesión de trabajo entre la aplicación y MySQL,
exponiendo la tabla <code>Pacientes</code> como una colección manipulable desde C#.</p>

<h4>Procedimiento</h4>
<p><code>Data/ClinicaDbContext.cs</code>:</p>
@@CODE:dbcontext@@

<h4>Justificación técnica</h4>
<p style="margin-bottom:0">El operador <code>=&gt;</code> en
<code>Pacientes =&gt; Set&lt;Paciente&gt;()</code> declara una propiedad de solo lectura
calculada, en vez de un campo de respaldo nulable (<code>public DbSet&lt;Paciente&gt;?
Pacientes { get; set; }</code>), que era el estilo más antiguo. Es la forma recomendada
actualmente de exponer un <code>DbSet</code> en EF Core, porque el método
<code>Set&lt;T&gt;()</code> siempre devuelve una instancia válida, eliminando la necesidad
de comprobar nulos antes de consultar la tabla.</p>
</div>

<div class="paso">
<h3><span class="numero">07</span>Configurar la base de datos MySQL en Docker Compose</h3>

<h4>Objetivo</h4>
<p>Declarar el servicio de base de datos en Docker Compose, de forma aislada, para poder
generar la migración inicial contra una base de datos real antes de tener la API
dockerizada. <b>Competencia cubierta:</b> interpretar la utilidad de
<code>docker-compose.yml</code>.</p>

<h4>Procedimiento</h4>
<pre class="codigo">services:
  DB:
    image: mysql:8.0
    container_name: clinica-mysql-contenedor
    restart: always
    environment:
      MYSQL_ROOT_PASSWORD: 12345678
      MYSQL_DATABASE: BDClinica
    ports:
      - "3307:3306"</pre>
<table>
<tr><th>Instrucción</th><th>Detalle</th></tr>
<tr><td><code>DB</code></td><td>Nombre del servicio; será usado por la API como host interno (sección 5.3)</td></tr>
<tr><td><code>image: mysql:8.0</code></td><td>Imagen oficial de MySQL versión 8.0</td></tr>
<tr><td><code>container_name</code></td><td>Nombre más fácil de identificar el contenedor</td></tr>
<tr><td><code>restart: always</code></td><td>Docker reinicia el contenedor automáticamente si se detiene</td></tr>
<tr><td><code>MYSQL_ROOT_PASSWORD</code></td><td>Contraseña del usuario root (sección 5.5)</td></tr>
<tr><td><code>MYSQL_DATABASE</code></td><td>Base de datos que MySQL creará al arrancar</td></tr>
<tr><td><code>3307:3306</code></td><td>3307 = puerto del host; 3306 = puerto interno del contenedor (sección 5.4)</td></tr>
</table>

<h4>Justificación técnica</h4>
<p style="margin-bottom:0">El puerto del host se eligió como <b>3307</b>, y no 3306, porque
3306 es el puerto por defecto de cualquier instalación local de MySQL que pudiera existir
en el equipo del estudiante: publicar en 3307 evita un conflicto de puertos sin tener que
investigar primero si hay algo más escuchando en el 3306.</p>

<h4>Verificación</h4>
<p style="margin-bottom:0">El archivo <code>docker-compose.yml</code> final se validó
formalmente con <code>docker compose config</code>, que falla si la sintaxis YAML o las
referencias entre servicios son inválidas. Devolvió la configuración resuelta sin ningún
error, confirmando que el archivo es sintácticamente correcto.</p>
</div>

<div class="paso">
<h3><span class="numero">08</span>Levantar solo la base de datos para comprobar su creación</h3>

<h4>Objetivo</h4>
<p>Confirmar que el contenedor de MySQL arranca correctamente y crea la base de datos
<code>BDClinica</code> antes de continuar con el resto del desarrollo.</p>

<h4>Procedimiento</h4>
<pre class="consola">docker compose up -d DB
docker ps</pre>

<h4>Verificación</h4>
<p style="margin-bottom:0">El contenedor <code>clinica-mysql-contenedor</code> quedó
visible tanto en <code>docker ps</code> como en Docker Desktop, accesible en el puerto
3307. (El <code>healthcheck</code> que confirma su disponibilidad real, no solo su
arranque, se incorporó después; ver Decisión 4, sección 10, y la secuencia observada en el
Paso 16.)</p>
</div>

<div class="paso">
<h3><span class="numero">09</span>Configurar appsettings.json</h3>

<h4>Objetivo</h4>
<p>Declarar la cadena de conexión que la API usará para hablar con MySQL dentro de la red
de Docker Compose.</p>

<h4>Procedimiento</h4>
@@CODE:appsettings@@

<h4>Justificación técnica</h4>
<p style="margin-bottom:0">La cadena usa <code>Server=DB</code> y no
<code>Server=localhost</code> ni una dirección IP, porque la API, una vez dockerizada, se
conectará al contenedor de MySQL a través de la red interna de Docker Compose, donde el
nombre del servicio se resuelve por DNS (sección 5.3). Es la decisión que más
directamente demuestra la competencia "comprender el uso del nombre del servicio como
mecanismo de comunicación interna entre contenedores".</p>

<h4>Verificación</h4>
<p style="margin-bottom:0">Se confirmó en vivo, consultando la red del proyecto ya
levantado, que el nombre <code>DB</code> resuelve exactamente a la IP interna del
contenedor de MySQL:</p>
<pre class="consola">$ docker exec clinica-api-contenedor sh -c "getent hosts DB"
172.21.0.2      DB</pre>
<p style="margin-bottom:0">Esta es la prueba directa, no solo teórica, de que el mecanismo
de descubrimiento por nombre de servicio (sección 5.3) funciona tal como se explica: nadie
configuró esa IP en ningún archivo, y aun así <code>DB</code> apunta exactamente al
contenedor correcto.</p>
</div>

<div class="paso">
<h3><span class="numero">10</span>Configurar Program.cs</h3>

<h4>Objetivo</h4>
<p>Ensamblar la aplicación: registrar los servicios (controladores, Swagger, el contexto de
base de datos) y definir el flujo de arranque, incluida la aplicación automática de
migraciones.</p>

<h4>Procedimiento</h4>
@@CODE:program@@

<h4>Justificación técnica</h4>
<p>Cuatro bloques merecen explicación línea por línea:</p>
<ul>
<li><code>builder.Services.AddControllers()</code>: habilita el sistema de enrutamiento
basado en atributos (<code>[Route]</code>, <code>[HttpGet]</code>) que usa
<code>PacientesController</code>.</li>
<li><code>AddEndpointsApiExplorer()</code> + <code>AddSwaggerGen()</code> +
<code>UseSwagger()</code> / <code>UseSwaggerUI()</code>: generan el documento OpenAPI y la
interfaz visual que exige el Paso 19 (Decisión 3).</li>
<li><code>AddDbContext&lt;ClinicaDbContext&gt;(options =&gt; options.UseMySql(connectionString,
new MySqlServerVersion(new Version(8, 0, 36))))</code>: registra el contexto en el
contenedor de dependencias de ASP.NET Core (inyección de dependencias), indicando a EF Core
que el proveedor es MySQL y qué dialecto de protocolo emular. La versión <code>8.0.36</code>
coincide con la imagen <code>mysql:8.0</code> declarada en el Paso 07, para que Pomelo
genere SQL compatible con esa versión exacta del motor.</li>
<li>El bloque <code>using (var scope = app.Services.CreateScope())</code> con
<code>dbContext.Database.Migrate()</code> aplica automáticamente cualquier migración
pendiente cada vez que arranca la API. Un <code>DbContext</code> tiene ciclo de vida
<i>scoped</i> (uno por petición HTTP), así que para usarlo una sola vez al arrancar, fuera
de cualquier petición, hace falta crear manualmente un alcance de servicios
(<code>scope</code>); de ahí la necesidad de este bloque en vez de simplemente inyectar el
contexto.</li>
</ul>

<h4>Verificación</h4>
<p style="margin-bottom:0">El efecto de <code>Migrate()</code> se observó directamente en
los registros del contenedor al arrancar (sección 9.2): la tabla <code>Pacientes</code> se
creó sin que nadie ejecutara <code>dotnet ef database update</code> manualmente dentro del
contenedor.</p>
</div>

<div class="paso">
<h3><span class="numero">11</span>Crear el controlador PacientesController</h3>

<h4>Objetivo</h4>
<p>Exponer los tres endpoints HTTP que la guía exige: listar, consultar por Id y registrar
pacientes, con validación de los datos de entrada.</p>

<h4>Procedimiento</h4>
@@CODE:controller@@

<h4>Justificación técnica</h4>
<ul>
<li><code>[ApiController]</code>: activa comportamientos automáticos de ASP.NET Core para
APIs, entre ellos la validación automática del cuerpo de la petición y la inferencia de
origen de los parámetros, sin necesidad de decorar cada uno manualmente.</li>
<li><code>[Route("api/[controller]")]</code>: el token <code>[controller]</code> se
sustituye en tiempo de ejecución por el nombre de la clase sin el sufijo
"Controller" — de <code>PacientesController</code> resulta la ruta <code>api/pacientes</code>,
tal como exige el enunciado.</li>
<li>El contexto se recibe <b>inyectado por constructor</b>
(<code>PacientesController(ClinicaDbContext context)</code>), no se instancia dentro de la
clase: es el patrón de inyección de dependencias estándar de ASP.NET Core, que además
permite que el framework gestione el ciclo de vida del contexto automáticamente.</li>
<li>Las cuatro validaciones del método <code>Post</code> (nombre, edad, historia clínica,
área) se ejecutan <i>antes</i> de tocar la base de datos, y cada una devuelve un mensaje
específico distinto, no un error genérico: esto es lo que permite, en la sección 8, probar
cada caso de error por separado y obtener una respuesta identificable.</li>
</ul>

<h4>Verificación</h4>
<p style="margin-bottom:0">Los tres endpoints y las cuatro validaciones se probaron uno por
uno contra el servicio real en ejecución; resultados completos en la sección 8.</p>
</div>

<div class="paso">
<h3><span class="numero">12</span>Crear ClinicaDbContextFactory</h3>

<h4>Objetivo</h4>
<p>Permitir que la herramienta <code>dotnet ef</code>, ejecutada desde Windows, pueda
construir el <code>DbContext</code> con una cadena de conexión propia, sin depender de que
la aplicación esté corriendo ni de la red interna de Docker.</p>

<h4>Procedimiento</h4>
@@CODE:factory@@

<h4>Justificación técnica</h4>
<p style="margin-bottom:0">Ver la explicación conceptual completa en la sección 5.9
(tiempo de diseño frente a tiempo de ejecución). En síntesis: esta clase implementa
<code>IDesignTimeDbContextFactory&lt;ClinicaDbContext&gt;</code>, una interfaz que
<code>dotnet ef</code> busca automáticamente en el proyecto antes de intentar resolver el
contexto por otros medios (como inspeccionar <code>Program.cs</code>). Al encontrarla, usa
la cadena de conexión <code>127.0.0.1:3307</code> —el puerto publicado al host, no el
puerto interno 3306— exclusivamente para ese momento de diseño.</p>
</div>

<div class="paso">
<h3><span class="numero">13</span>Crear la migración inicial</h3>

<h4>Objetivo</h4>
<p>Generar, a partir del modelo <code>Paciente</code>, el código que crea la tabla
<code>Pacientes</code> en MySQL. <b>Competencia cubierta:</b> configurar una solución
compuesta por una API y una base de datos.</p>

<h4>Procedimiento</h4>
<pre class="consola">dotnet ef migrations add InitialCreate</pre>
<p>Fragmento real del archivo de migración generado
(<code>Migrations/20261130171958_InitialCreate.cs</code>):</p>
@@CODE:migracion1@@

<h4>Justificación técnica</h4>
<p style="margin-bottom:0">EF Core detectó las cinco propiedades de <code>Paciente</code>
en ese momento (antes del Ejercicio Propuesto 01) y generó el <code>CREATE TABLE</code>
correspondiente, incluyendo la anotación
<code>MySql:ValueGenerationStrategy = IdentityColumn</code> sobre <code>Id</code>, que es lo
que produce el <code>AUTO_INCREMENT</code> en MySQL. La anotación
<code>MySql:CharSet = "utf8mb4"</code>, repetida en cada columna de texto, asegura que la
base de datos pueda almacenar cualquier carácter Unicode, incluidas tildes y eñes, sin
truncarlo ni corromperlo.</p>

<h4>Verificación</h4>
<p style="margin-bottom:0">Salida real del comando: <code>"Build started... Build
succeeded. Done. To undo this action, use 'ef migrations remove'"</code>. El archivo de
migración se generó en <code>Migrations/</code>, junto con su
<code>ClinicaDbContextModelSnapshot.cs</code> correspondiente.</p>
</div>

<div class="paso">
<h3><span class="numero">14</span>Crear el Dockerfile de la API</h3>

<h4>Objetivo</h4>
<p>Empaquetar la API en una imagen de contenedor, separando la etapa de compilación —que
necesita el SDK completo— de la etapa de ejecución, que solo necesita el runtime.</p>

<h4>Procedimiento</h4>
@@CODE:dockerfile@@

<h4>Justificación técnica</h4>
<p>Ver la explicación del patrón de dos etapas en la sección 5.10. Dos detalles añadidos
que no pide literalmente este paso del enunciado (Decisión 5):</p>
<ul>
<li><code>USER $APP_UID</code>: hace que el proceso corra con un usuario sin privilegios
dentro del contenedor, en vez de como root (el usuario por defecto si no se declara
ninguno).</li>
<li><code>COPY ["ClinicaPacientesAPI.csproj", "./"]</code> antes de <code>COPY . .</code>:
aprovecha el sistema de capas de Docker. Si solo cambia el código fuente y no las
dependencias, Docker puede reutilizar la capa ya construida de <code>dotnet restore</code>
en reconstrucciones posteriores, acelerando el ciclo de desarrollo.</li>
</ul>

<h4>Verificación</h4>
<p style="margin-bottom:0">Se confirmó en vivo, sobre el contenedor ya en ejecución, que el
usuario efectivo dentro del contenedor no es root:</p>
<pre class="consola">$ docker exec clinica-api-contenedor id
uid=1654(app) gid=1654(app) groups=1654(app)</pre>
<p style="margin-bottom:0">Y que el patrón de dos etapas efectivamente produce una imagen
final liviana: <code>docker images</code> reporta <b>354 MB</b> para
<code>clinicapacientesapi-api:latest</code>, muy por debajo de lo que pesaría arrastrando
el SDK completo (en la Guía 09, con la misma imagen base <code>sdk:10.0</code>, se verificó
que el SDK por sí solo ronda el gigabyte). El SDK nunca viaja a la imagen final: se queda
en la etapa <code>build</code>, que Docker descarta.</p>
</div>

<div class="paso">
<h3><span class="numero">15</span>Completar docker-compose.yml con la API y la base de datos</h3>

<h4>Objetivo</h4>
<p>Unificar en un solo archivo los dos servicios —API y MySQL— con sus dependencias y
mejoras de robustez ya incorporadas.</p>

<h4>Procedimiento</h4>
<p>Versión final, con los dos servicios y las mejoras de la Decisión 4 (healthcheck) y
la Decisión 5 (volumen nombrado) ya incorporadas:</p>
@@CODE:compose@@

<h4>Justificación técnica</h4>
<p style="margin-bottom:0"><code>depends_on: DB: condition: service_healthy</code> es la
diferencia respecto al ejemplo literal de la guía (que usa <code>depends_on: - DB</code>
sin condición): obliga a Docker Compose a esperar a que el <code>healthcheck</code> de
<code>DB</code> pase, no solo a que el contenedor arranque (Decisión 4).
<code>build: .</code> le indica a Compose que construya la imagen de <code>api</code> a
partir del <code>Dockerfile</code> en el directorio actual, en vez de descargar una imagen
ya existente, como sí hace <code>DB</code>.</p>

<h4>Verificación</h4>
<p style="margin-bottom:0">Validado formalmente con <code>docker compose config</code>,
que resolvió correctamente ambos servicios, sus puertos, variables de entorno, volumen y
la dependencia condicionada, sin ningún error de sintaxis.</p>
</div>

<div class="paso">
<h3><span class="numero">16</span>Construir y levantar toda la solución</h3>

<h4>Objetivo</h4>
<p>Poner en marcha, con un único comando, los dos contenedores coordinados. <b>Competencia
cubierta:</b> ejecutar, detener y reconstruir servicios con Docker Compose.</p>

<h4>Procedimiento</h4>
<pre class="consola">docker compose up -d --build</pre>

<h4>Verificación</h4>
<p>Salida real (resumida) del proceso de construcción y arranque:</p>
<pre class="consola">#21 exporting to image
#21 naming to docker.io/library/clinicapacientesapi-api:latest
 Image clinicapacientesapi-api Built
 Container clinica-mysql-contenedor Running
 Container clinica-api-contenedor Creating
 Container clinica-api-contenedor Created
 Container clinica-mysql-contenedor Waiting
 Container clinica-mysql-contenedor Healthy
 Container clinica-api-contenedor Starting
 Container clinica-api-contenedor Started</pre>
<p style="margin-bottom:0">La secuencia <code>Waiting → Healthy → Starting</code> es el
healthcheck de la Decisión 4 actuando en vivo: Docker Compose retuvo la creación del
contenedor de la API hasta que el chequeo <code>mysqladmin ping</code> del servicio
<code>DB</code> pasó de pendiente a saludable. Sin esa condición, la API habría intentado
arrancar y conectarse a una base de datos que todavía podía no estar lista (sección 5.6).</p>
</div>

<div class="paso">
<h3><span class="numero">17</span>Verificar que los contenedores estén activos</h3>

<h4>Objetivo</h4>
<p>Confirmar, con un comando de solo lectura, que ambos servicios quedaron realmente
operativos tras el paso anterior.</p>

<h4>Procedimiento</h4>
<pre class="consola">docker compose ps</pre>

<h4>Verificación</h4>
<pre class="consola">NAME                       IMAGE                     STATUS                    PORTS
clinica-api-contenedor     clinicapacientesapi-api   Up                        0.0.0.0:8080->8080/tcp
clinica-mysql-contenedor   mysql:8.0                 Up (healthy)              0.0.0.0:3307->3306/tcp</pre>
<p style="margin-bottom:0">Los dos contenedores que exige el enunciado aparecen listados y
activos, cada uno con su puerto publicado correctamente mapeado. Verificación adicional,
inspeccionando directamente la red interna que Docker Compose creó para este proyecto
(<code>clinicapacientesapi_default</code>): cada contenedor recibió efectivamente su propia
dirección IP dentro de ella —<code>clinica-mysql-contenedor</code> en
<code>172.21.0.2</code> y <code>clinica-api-contenedor</code> en <code>172.21.0.3</code>—,
confirmando de forma concreta la teoría de la sección 5.3.</p>
</div>

<div class="paso">
<div class="alerta">
<span class="et">Nota sobre el Paso 18</span>
<p style="margin-bottom:0">El propio documento de la guía salta del Paso 17 directamente
al Paso 19: no existe ningún "PASO 18" en ninguna de sus 14 páginas. Se verificó releyendo
la página 13 completa del PDF original. No es una omisión de este trabajo: es un hueco de
numeración del enunciado mismo.</p>
</div>
</div>

<div class="paso">
<h3><span class="numero">19</span>Probar la API desde Swagger</h3>

<h4>Objetivo</h4>
<p>Confirmar visualmente, desde el navegador, que la API expone correctamente sus tres
endpoints documentados.</p>

<h4>Procedimiento</h4>
<p>Se abrió <code>http://localhost:8080/swagger</code> y se probaron los tres endpoints
que pide la guía: <code>GET /api/pacientes</code>, <code>GET /api/pacientes/{id}</code> y
<code>POST /api/pacientes</code>.</p>
<figure>
@@IMG:01_swagger_ui.jpg@@
<figcaption><b>Figura 1.</b> Swagger UI real, en <code>http://localhost:8080/swagger</code>,
mostrando los tres endpoints documentados — idéntico en estructura a la captura de
ejemplo que trae el propio enunciado en esta misma página.</figcaption>
</figure>

<h4>Verificación</h4>
<p style="margin-bottom:0">Las pruebas detalladas, caso por caso, con las respuestas HTTP
exactas de cada endpoint y cada validación, se documentan a continuación en la sección 8,
para no duplicar la evidencia en dos lugares distintos del informe.</p>
</div>
</div>

<!-- ============================= 8. VERIFICACION ============================= -->
<div class="nuevo">
<h2>8. Verificación y pruebas de la Actividad 01</h2>

<p>Más allá de abrir Swagger visualmente, se probó cada endpoint por línea de comandos
con <code>curl</code>, incluyendo los casos de error, para tener una evidencia textual
exacta de cada respuesta HTTP.</p>

<table>
<tr><th>Comprobación</th><th>Resultado real</th></tr>
<tr><td><code>GET /swagger/index.html</code></td><td class="check">HTTP 200</td></tr>
<tr><td><code>GET /api/pacientes</code> (sin registros)</td><td class="check"><code>[]</code></td></tr>
<tr><td><code>POST /api/pacientes</code> con datos válidos</td><td class="check">HTTP 201 Created, <code>id</code> asignado automáticamente</td></tr>
<tr><td><code>GET /api/pacientes</code> tras el registro</td><td class="check">Devuelve el paciente recién creado</td></tr>
<tr><td><code>GET /api/pacientes/1</code></td><td class="check">Devuelve el paciente por su Id</td></tr>
<tr><td><code>GET /api/pacientes/99</code> (inexistente)</td><td class="check">HTTP 404 — <code>{"mensaje":"Paciente no encontrado."}</code></td></tr>
<tr><td><code>POST /api/pacientes</code> sin nombre</td><td class="check">HTTP 400 — <code>{"mensaje":"El nombre del paciente es obligatorio."}</code></td></tr>
</table>

<p>Transcripción real de la primera prueba (creación de un paciente):</p>
<pre class="consola">$ curl -X POST http://localhost:8080/api/pacientes -H "Content-Type: application/json" \
  -d '{"nombre":"Ana Quispe","edad":34,"historiaClinica":"HC-001","area":"Medicina General"}'

{"id":1,"nombre":"Ana Quispe","edad":34,"historiaClinica":"HC-001","area":"Medicina General"}
HTTP 201</pre>

<p>Las cuatro validaciones del controlador (nombre, edad, historia clínica, área) se
probaron una por una enviando el campo correspondiente vacío o inválido; en los cuatro
casos la API devolvió HTTP 400 con el mensaje específico de esa validación, nunca un error
genérico de servidor.</p>
</div>

<!-- ============================= 9. EJERCICIO PROPUESTO ============================= -->
<div class="nuevo">
<h2>9. Ejercicio Propuesto 01 — Extensión del modelo y persistencia</h2>

<p>El enunciado pide ampliar el modelo <code>Paciente</code> con seis campos
(<code>Telefono</code>, <code>Direccion</code>, <code>FechaRegistro</code>,
<code>Alergias</code>, <code>NroOperaciones</code>, <code>EstadoCivil</code>), actualizar
la base de datos mediante migraciones, y verificar que al menos dos pacientes se registren
correctamente con la información ampliada.</p>

<h3>9.1 Modificación del modelo</h3>
<p>Se añadieron los seis campos exigidos al final de <code>Paciente.cs</code> (código
completo ya mostrado en el Paso 05, sección 7). Para <code>EstadoCivil</code>, el
enunciado pide literalmente un campo booleano; se documentó en el propio código, mediante
un comentario, la interpretación adoptada: <code>true</code> equivale a "casado o
conviviente registrado", <code>false</code> a "soltero u otro". Un modelo real usaría una
enumeración con más estados, pero se respetó el tipo exacto que pide la actividad.</p>

<div class="caja">
<span class="et" style="color:#1b4a8a;text-transform:uppercase;font-size:9pt;font-weight:700">Nota de implementación</span>
<p style="margin-bottom:0">No fue necesario modificar <code>PacientesController.cs</code>.
El enlace de modelo (<i>model binding</i>) de ASP.NET Core serializa y deserializa
automáticamente <b>todas</b> las propiedades públicas de la clase recibida en el cuerpo de
la petición; en cuanto los seis campos se añadieron a <code>Paciente</code>, el método
<code>POST</code> ya existente empezó a aceptarlos y <code>_context.SaveChangesAsync()</code>
los persiste igual que a los campos originales, sin ningún cambio adicional de código.</p>
</div>

<h3>9.2 Generación y aplicación de la migración</h3>
<pre class="consola">dotnet ef migrations add AgregarCamposPaciente
docker compose up -d --build api</pre>
<p>No se ejecutó <code>dotnet ef database update</code> manualmente: al recrear el
contenedor de la API, el mismo código del Paso 10
(<code>dbContext.Database.Migrate()</code>) detectó y aplicó la migración pendiente de
forma automática al arrancar.</p>

<p>Contenido completo de la migración generada
(<code>Migrations/20261130172331_AgregarCamposPaciente.cs</code>):</p>
@@CODE:migracion2@@

<h3>9.3 Columnas resultantes en MySQL</h3>
<pre class="consola">docker exec clinica-mysql-contenedor mysql -uroot -p12345678 BDClinica -e "DESCRIBE Pacientes;"</pre>
<pre class="consola">Field            Type          Null   Key   Default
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
Telefono         longtext      NO</pre>

<figure>
@@IMG:03_swagger_schema_paciente_ampliado.jpg@@
<figcaption><b>Figura 2.</b> Esquema <code>Paciente</code> en Swagger, ya con los diez
campos: los cinco originales más los seis del ejercicio propuesto, reflejados
automáticamente en el contrato de la API a partir del modelo de C#.</figcaption>
</figure>

<h3>9.4 Registro de pacientes con los campos ampliados</h3>
<p>Se registraron dos pacientes nuevos usando todos los campos del ejercicio, además del
paciente original creado antes de la migración:</p>
<pre class="consola">{"id":2,"nombre":"Luis Mamani","edad":45,"historiaClinica":"HC-002","area":"Cardiologia",
 "telefono":"984112233","direccion":"Av. El Sol 450, Cusco",
 "fechaRegistro":"2026-11-30T17:24:08.013Z","alergias":"Penicilina",
 "nroOperaciones":2,"estadoCivil":true}
HTTP 201

{"id":3,"nombre":"Rosa Huanca","edad":28,"historiaClinica":"HC-003","area":"Pediatria",
 "telefono":"987654321","direccion":"Jr. Union 120, Cusco",
 "fechaRegistro":"2026-11-30T17:24:08.583Z","alergias":"",
 "nroOperaciones":0,"estadoCivil":false}
HTTP 201</pre>

<figure>
@@IMG:02_get_pacientes_con_campos_nuevos.jpg@@
<figcaption><b>Figura 3.</b> <code>GET /api/pacientes</code> devolviendo los tres
pacientes (el original más los dos registrados tras el ejercicio) con la información
ampliada persistida realmente en MySQL, no simulada.</figcaption>
</figure>

<div class="alerta">
<span class="et">Observación técnica digna de mención</span>
<p style="margin-bottom:0">El paciente registrado <i>antes</i> de la segunda migración
(<code>Ana Quispe</code>, id 1) quedó con <code>fechaRegistro</code> en
<code>0001-01-01T00:00:00</code>. No es un error: es el comportamiento correcto de EF
Core. La propia migración (sección 9.2) define
<code>defaultValue: new DateTime(1, 1, 1, 0, 0, 0, 0, DateTimeKind.Unspecified)</code>
para la columna <code>FechaRegistro</code>, que es exactamente el valor que MySQL asigna
a las filas que ya existían antes de que la columna se creara, porque esas filas nunca
pasaron por el constructor de C# que habría puesto <code>DateTime.UtcNow</code>. Los
registros creados <i>después</i> de la migración sí llevan la fecha real, como se ve en la
Figura 3.</p>
</div>

<h3>9.5 Resultado esperado, contrastado contra la guía</h3>
<table>
<tr><th>Exige la guía</th><th>Verificado</th></tr>
<tr><td>La tabla <code>Pacientes</code> debe contener los nuevos campos</td><td class="check">Sí — <code>DESCRIBE Pacientes</code> confirma las 11 columnas (sección 9.3)</td></tr>
<tr><td>Los datos deben persistir en MySQL</td><td class="check">Sí — sobreviven a la recreación del contenedor de la API</td></tr>
<tr><td>La API debe devolver correctamente la información ampliada</td><td class="check">Sí — Figura 3, los tres pacientes con sus campos completos</td></tr>
</table>
</div>

<!-- ============================= 10. DECISIONES ============================= -->
<div class="nuevo">
<h2>10. Problemas encontrados y decisiones de ingeniería</h2>
<p>Se documentan aquí, con su justificación completa, todas las veces que el trabajo
real se apartó de la letra literal del enunciado. Ninguna decisión se tomó en silencio.</p>

<div class="decision">
<span class="et">Decisión 1 — .NET 10 en lugar de .NET 8</span>
<p style="margin-bottom:0">El equipo de trabajo solo tiene instalado el SDK de
<b>.NET 10.0.401</b>. Se usó <code>net10.0</code> de forma coherente en el
<code>.csproj</code> y en las dos imágenes del <code>Dockerfile</code>
(<code>sdk:10.0</code> y <code>aspnet:10.0</code>). Es la misma decisión tomada en la
Guía 09, por idéntica razón: no es una preferencia, es lo único instalado.</p>
</div>

<div class="decision">
<span class="et">Decisión 2 — EF Core 9, no EF Core 10, sobre un proyecto en net10.0</span>
<p>Al intentar instalar <code>Microsoft.EntityFrameworkCore.Design</code> y
<code>Pomelo.EntityFrameworkCore.MySql</code> en sus versiones más recientes, NuGet
devolvió un conflicto real: Pomelo —el conector que traduce EF Core a MySQL— todavía no
publica una versión estable para EF Core 10. Su última versión estable,
<code>9.0.0</code>, exige <code>Microsoft.EntityFrameworkCore.Relational</code> de la
serie 9.x; intentar forzar la 10.x producía advertencias <code>NU1608</code> de
restricción de versión incumplida.</p>
<p style="margin-bottom:0">Se fijaron explícitamente ambos paquetes en la versión
<code>9.0.0</code>. Esto no compromete nada: las bibliotecas de EF Core 9 corren sin
ningún problema sobre el runtime de .NET 10, que mantiene compatibilidad binaria con
versiones anteriores del propio .NET. Es el mismo tipo de desfase entre el ecosistema de
paquetes y la última versión del SDK que ya había aparecido en la Guía 09 con las
plantillas de proyecto y el soporte de OpenAPI.</p>
</div>

<div class="decision">
<span class="et">Decisión 3 — Swashbuckle en lugar del OpenAPI minimalista de la plantilla</span>
<p style="margin-bottom:0">La plantilla <code>dotnet new webapi</code> en .NET 10 genera
<code>AddOpenApi()</code> / <code>MapOpenApi()</code>, que expone el documento OpenAPI en
JSON pero no una interfaz visual de exploración. El Paso 19 de la guía pide
explícitamente abrir <code>http://localhost:8080/swagger</code> y ver la interfaz de
Swagger, con capturas de ejemplo incluidas en el propio PDF. Se reemplazó por
<code>Swashbuckle.AspNetCore</code>, que es el paquete que efectivamente produce esa
interfaz clásica, idéntica a la que muestra el enunciado.</p>
</div>

<div class="decision">
<span class="et">Decisión 4 — healthcheck de MySQL antes de levantar la API</span>
<p>La propia guía, en su sección 5.7, advierte textualmente: <i>"el estudiante debe
entender que iniciar primero no siempre significa que la base de datos ya esté
completamente lista para recibir conexiones"</i>. Sin embargo, el
<code>docker-compose.yml</code> que el enunciado muestra en el Paso 15 usa
<code>depends_on: - DB</code> sin ninguna condición adicional, que en Docker Compose solo
espera a que el contenedor <b>arranque</b>, no a que el proceso de MySQL dentro de él esté
listo para aceptar conexiones. Es decir: la guía señala el problema en su propio texto
teórico, pero su ejemplo de código no lo resuelve.</p>
<p style="margin-bottom:0">Se añadió un <code>healthcheck</code> con
<code>mysqladmin ping</code> al servicio <code>DB</code>, y se condicionó el arranque de
<code>api</code> a <code>depends_on: DB: condition: service_healthy</code>. Es la
respuesta de ingeniería, verificada en la salida real del Paso 16 (secuencia
<code>Waiting → Healthy → Starting</code>), a la advertencia que el propio enunciado
plantea sin resolver.</p>
</div>

<div class="decision">
<span class="et">Decisión 5 — endurecimiento del contenedor y persistencia de datos</span>
<ul style="margin-bottom:0">
<li><b>Volumen nombrado</b> (<code>clinica_mysql_datos</code>) para que los pacientes
registrados sobrevivan a un <code>docker compose down</code>. Sin él, al eliminar el
contenedor se perdería también la base de datos completa, ya que MySQL guarda sus
archivos dentro del propio contenedor por defecto.</li>
<li><b><code>USER $APP_UID</code></b> en el <code>Dockerfile</code>: la aplicación corre
con un usuario sin privilegios en vez de como root, por la misma razón de seguridad
aplicada en la Guía 09 — si el proceso de la API fuera comprometido, no tendría control
total del contenedor.</li>
<li><b><code>.dockerignore</code></b>, para no copiar <code>bin/</code> ni
<code>obj/</code> al contexto de construcción de la imagen, evitando arrastrar binarios
compilados en Windows dentro de una imagen Linux.</li>
</ul>
</div>

<div class="decision">
<span class="et">Decisión 6 — corrección de una errata del propio enunciado</span>
<p style="margin-bottom:0">La sección 4 (Requisitos) de la guía menciona
<i>"PostgreSQL en contenedor mediante Docker"</i>. Es una incongruencia interna del
documento: el título de la guía, la totalidad de la sección 5 (bases teóricas), los 19
pasos del desarrollo y el propio ejercicio propuesto usan <b>MySQL</b> de principio a fin,
sin ninguna otra mención a PostgreSQL en ninguna de las 14 páginas. Se resolvió con MySQL,
que es lo único consistente con el 100% del contenido real de la guía.</p>
</div>

<div class="decision">
<span class="et">Decisión 7 — Uso de la CLI de .NET en lugar del asistente gráfico</span>
<p style="margin-bottom:0">El Paso 01 de la guía describe la creación del proyecto dentro
del asistente gráfico de Visual Studio ("Crear un nuevo proyecto" → plantilla → nombre de
proyecto <code>ClinicaPacientesAPI</code> → nombre de solución
<code>EjemploDockerCompose</code> → framework → casillas de configuración). Al momento de
construir el proyecto, Visual Studio no estaba disponible en el equipo de trabajo, así que
se usó la CLI de .NET como equivalente funcional exacto:
<code>dotnet new webapi</code> ejecuta internamente la misma plantilla que produce ese
asistente, generando idénticos archivos. Visual Studio 2026 Community (versión 18.10.2,
que satisface el requisito "2022 o superior") se instaló posteriormente y se usó para
inspeccionar el proyecto ya construido.</p>
</div>

<div class="decision">
<span class="et">Decisión 8 — Corrección de una vulnerabilidad conocida en una dependencia transitiva</span>
<p>Al revisar el proyecto ya terminado desde Visual Studio, el propio entorno señaló una
advertencia de seguridad sobre los paquetes NuGet instalados. <code>dotnet build</code>
la había reportado también, como aviso <code>NU1902</code>: la versión 2.4.0 de
<code>MySqlConnector</code> —una dependencia <i>transitiva</i>, instalada automáticamente
por <code>Pomelo.EntityFrameworkCore.MySql</code>, no elegida directamente— tiene una
vulnerabilidad de severidad media publicada
(<a href="https://github.com/advisories/GHSA-473q-m89c-ghf8">GHSA-473q-m89c-ghf8</a>):
en el modo de TLS sin configurar explícitamente, la contraseña de la cuenta puede quedar
expuesta a un atacante en medio de la conexión (man-in-the-middle), porque se envía antes
de verificar el certificado del servidor.</p>
<p>Se comprobó que la restricción de versión que impone Pomelo sobre MySqlConnector es un
<b>mínimo</b> (<code>version="2.4.0"</code> sin límite superior en su archivo
<code>.nuspec</code>), no una versión fija. Eso permitió declarar una referencia directa a
la versión corregida sin ningún conflicto:</p>
<pre class="consola">dotnet add package MySqlConnector --version 2.6.2</pre>
<p style="margin-bottom:0">Tras el cambio, <code>dotnet build</code> volvió a compilar con
<b>0 advertencias</b>, y se reconstruyó y verificó el contenedor de la API para confirmar
que la conexión a MySQL seguía funcionando con el conector corregido (los cuatro pacientes
registrados siguieron siendo accesibles sin cambio alguno en el comportamiento).</p>
</div>
</div>

<!-- ============================= 11. GITHUB ============================= -->
<div class="nuevo">
<h2>11. Publicación en el repositorio</h2>

<p>El proyecto se copió al repositorio <code>Clean-Arq</code> (el mismo usado para la
Guía 09), bajo una carpeta nueva <code>Guia 10</code>, excluyendo <code>bin/</code>,
<code>obj/</code> y <code>.vs/</code> mediante <code>robocopy</code> con exclusión de
directorios. Antes de confirmar el envío se revisó todo el contenido en busca de
secretos: la única cadena parecida a una contraseña es <code>12345678</code>, la
credencial de desarrollo trivial que pide el propio enunciado de la guía en su Paso 07,
no un secreto real que deba protegerse.</p>

<pre class="consola">git add "Guia 10"
git commit -m "Guia 10: Docker Compose y redes de contenedores (ASP.NET Core + MySQL)"
git push origin main</pre>

<figure>
@@IMG:04_github_guia10_publicada.jpg@@
<figcaption><b>Figura 4.</b> Carpeta <code>Guia 10</code> publicada en GitHub, junto a
<code>Guia 09</code> y el resto del repositorio, con el commit visible ("1 minute ago" en
el momento de la captura).</figcaption>
</figure>

<div class="caja">
<p style="margin-bottom:0"><b>Enlace directo:</b>
<a href="https://github.com/Calamar49/Clean-Arq/tree/main/Guia%2010">
https://github.com/Calamar49/Clean-Arq/tree/main/Guia%2010</a></p>
</div>
</div>

<!-- ============================= 12. CONCLUSIONES ============================= -->
<div class="nuevo">
<h2>12. Conclusiones</h2>

<p>El objetivo central de la guía —entender cómo se comunican dos contenedores dentro de
una misma red Docker, usando el nombre del servicio en vez de una dirección IP o de
<code>localhost</code>— quedó demostrado de forma concreta y verificable: la API nunca
conoció una dirección IP de MySQL, solo el nombre <code>DB</code>, y la comunicación
funcionó de extremo a extremo, incluyendo la aplicación automática de migraciones al
arrancar.</p>

<p>Revisar el enunciado antes de ejecutarlo, en vez de seguirlo a ciegas, permitió
detectar tres incongruencias reales dentro del propio documento (la mención a PostgreSQL,
el salto de numeración del Paso 18, y la advertencia sobre disponibilidad de MySQL que su
propio ejemplo de código no resuelve) y convertir cada una en una decisión de ingeniería
explícita y justificada, en vez de un error silencioso. Esa misma disciplina se aplicó a
los dos desfases de entorno encontrados —la ausencia de Visual Studio y el conflicto de
versiones entre EF Core 10 y el conector de MySQL—, documentando cada desviación en vez de
ocultarla.</p>

<p>El Ejercicio Propuesto 01 confirmó, además, una propiedad útil de ASP.NET Core que no
siempre resulta evidente: ampliar un modelo de datos no exige necesariamente tocar la capa
de controladores, porque el enlace de modelo serializa automáticamente cualquier propiedad
pública nueva. Entender esto evita el error común de copiar y pegar validaciones o lógica
de serialización que el propio framework ya resuelve.</p>

<p style="margin-bottom:0">Queda pendiente, como se declara explícitamente en la Decisión
7, incorporar la evidencia visual del Paso 01 dentro de la interfaz real de Visual Studio
2022, una vez el estudiante la reproduzca en un equipo donde esté instalado.</p>
</div>

<!-- ============================= 13. GLOSARIO ============================= -->
<div class="nuevo">
<h2>13. Glosario de términos</h2>
<dl class="glosario">
<dt>Contenedor</dt>
<dd>Proceso aislado del sistema operativo anfitrión, con su propio sistema de archivos y
red, pero que comparte el kernel con el resto de contenedores. Más ligero y rápido de
arrancar que una máquina virtual.</dd>

<dt>Imagen</dt>
<dd>Plantilla inmutable de solo lectura a partir de la cual se crea un contenedor. Se
construye por capas, normalmente a partir de un <code>Dockerfile</code>.</dd>

<dt>Docker Compose</dt>
<dd>Herramienta que permite definir y coordinar varios servicios (contenedores) en un
único archivo declarativo, <code>docker-compose.yml</code>, en vez de levantarlos uno por
uno con comandos sueltos.</dd>

<dt>Servicio (en Docker Compose)</dt>
<dd>Cada entrada bajo la clave <code>services:</code> del archivo Compose. Representa un
contenedor y su configuración (imagen, puertos, variables de entorno, dependencias).</dd>

<dt>Red Bridge / red interna</dt>
<dd>Red virtual privada que Docker crea automáticamente para los servicios de un mismo
proyecto Compose, con un servidor DNS interno que resuelve el nombre de cada servicio a su
dirección IP dentro de esa red.</dd>

<dt>Healthcheck</dt>
<dd>Comando que Docker ejecuta periódicamente dentro de un contenedor para determinar si
el servicio que aloja está realmente operativo, más allá de que el proceso simplemente
siga en ejecución.</dd>

<dt>Volumen</dt>
<dd>Mecanismo de Docker para persistir datos fuera del ciclo de vida de un contenedor
concreto, de modo que sobrevivan a su eliminación y recreación.</dd>

<dt>Entity Framework Core (EF Core)</dt>
<dd>ORM oficial de .NET: traduce operaciones sobre objetos de C# en sentencias SQL contra
una base de datos relacional, y viceversa.</dd>

<dt>DbContext</dt>
<dd>Clase de EF Core que representa una sesión de trabajo contra la base de datos; expone
una propiedad <code>DbSet&lt;T&gt;</code> por cada tabla mapeada.</dd>

<dt>Migración</dt>
<dd>Clase generada por EF Core que contiene, en código C#, los cambios necesarios para
llevar el esquema de la base de datos de una versión a la siguiente.</dd>

<dt>IDesignTimeDbContextFactory</dt>
<dd>Interfaz que permite construir un <code>DbContext</code> con una configuración
distinta a la de producción, exclusiva para el momento en que se generan o aplican
migraciones desde la línea de comandos.</dd>

<dt>Multi-stage build (construcción en dos etapas)</dt>
<dd>Patrón de <code>Dockerfile</code> en el que una etapa compila la aplicación con
herramientas pesadas (el SDK) y una etapa final, más ligera, copia solo el resultado ya
compilado, descartando el SDK de la imagen final.</dd>

<dt>Swagger / OpenAPI</dt>
<dd>Especificación (OpenAPI) y herramienta de interfaz visual (Swagger UI) que documenta
automáticamente los endpoints de una API y permite probarlos desde el navegador.</dd>
</dl>
</div>

<!-- ============================= 14. ANEXOS ============================= -->
<div class="nuevo">
<h2>14. Anexos — código fuente completo</h2>
<p>Se reproduce aquí, de forma consolidada, el código fuente íntegro del proyecto final,
tal como quedó publicado en el repositorio.</p>

<h3>14.1 ClinicaPacientesAPI.csproj</h3>
@@CODE:csproj@@

<h3>14.2 Models/Paciente.cs</h3>
@@CODE:paciente@@

<h3>14.3 Data/ClinicaDbContext.cs</h3>
@@CODE:dbcontext@@

<h3>14.4 Controllers/PacientesController.cs</h3>
@@CODE:controller@@

<h3>14.5 Program.cs</h3>
@@CODE:program@@

<h3>14.6 docker-compose.yml (versión final)</h3>
@@CODE:compose@@

<h3>14.7 Dockerfile</h3>
@@CODE:dockerfile@@

<h3>14.8 ClinicaDbContextFactory.cs</h3>
@@CODE:factory@@

<h3>14.9 appsettings.json</h3>
@@CODE:appsettings@@
</div>

<!-- ============================= 15. REFERENCIAS ============================= -->
<div class="nuevo">
<h2>15. Referencias</h2>
<ul>
<li>Universidad Andina del Cusco, Escuela Profesional de Ingeniería de Sistemas. (2026).
<i>Guía 10 — Docker Compose y Redes de Contenedores en Aplicaciones ASP.NET Core .NET 8
con MySQL</i> [enunciado de la asignatura Arquitectura Orientada a Servicios].</li>
<li>Microsoft. (2026). <i>Documentación de Entity Framework Core</i>.
https://learn.microsoft.com/ef/core/</li>
<li>Docker Inc. (2026). <i>Docker Compose: documentación oficial</i>.
https://docs.docker.com/compose/</li>
<li>Docker Inc. (2026). <i>Networking in Compose</i>.
https://docs.docker.com/compose/networking/</li>
<li>Pomelo Foundation. (2026). <i>Pomelo.EntityFrameworkCore.MySql — repositorio oficial</i>.
https://github.com/PomeloFoundation/Pomelo.EntityFrameworkCore.MySql</li>
<li>MySQL / Oracle. (2026). <i>Imagen oficial de MySQL en Docker Hub</i>.
https://hub.docker.com/_/mysql</li>
</ul>

<div class="pie">
Informe redactado a partir de la ejecución real del proyecto: los comandos, las salidas
de consola, el código fuente y las capturas corresponden a esta misma sesión de trabajo,
no a un resultado simulado. La sección 10, Decisión 7, deja constancia explícita de la
única evidencia aún pendiente al momento de esta versión del informe.
</div>
</div>

</body></html>
"""


def main():
    html = HTML

    # --- Imagenes ---
    for nombre in [
        "01_swagger_ui.jpg",
        "02_get_pacientes_con_campos_nuevos.jpg",
        "03_swagger_schema_paciente_ampliado.jpg",
        "04_github_guia10_publicada.jpg",
    ]:
        html = html.replace("@@IMG:" + nombre + "@@", img_tag(nombre))

    # --- Bloques de codigo real, leidos de disco y escapados ---
    piezas = {
        "paciente": ("Models/Paciente.cs", "paciente.cs"),
        "dbcontext": ("Data/ClinicaDbContext.cs", "ClinicaDbContext.cs"),
        "controller": ("Controllers/PacientesController.cs", "PacientesController.cs"),
        "program": ("Program.cs", "Program.cs"),
        "factory": ("ClinicaDbContextFactory.cs", "ClinicaDbContextFactory.cs"),
        "dockerfile": ("Dockerfile", "Dockerfile"),
        "compose": ("docker-compose.yml", "docker-compose.yml"),
        "appsettings": ("appsettings.json", "appsettings.json"),
        "csproj": ("ClinicaPacientesAPI.csproj", "ClinicaPacientesAPI.csproj"),
        "migracion1": ("Migrations/20261130171958_InitialCreate.cs", "InitialCreate.cs"),
        "migracion2": ("Migrations/20261130172331_AgregarCamposPaciente.cs", "AgregarCamposPaciente.cs"),
    }
    for clave, (ruta, etiqueta) in piezas.items():
        contenido = esc(archivo(ruta))
        bloque = '<pre class="codigo">' + contenido + "</pre>"
        html = html.replace("@@CODE:" + clave + "@@", bloque)

    # --- Una captura de pantalla real por cada paso (01-18; el 19 ya trae la suya) ---
    CAPTURAS_PASO = {
        "01": ("p01_dotnet_new_webapi.png",
               "Reproducción real del comando en una carpeta temporal desechable "
               "(no el proyecto final), para ilustrar la salida sin alterar el "
               "trabajo ya construido. Se eliminó la carpeta temporal al terminar."),
        "02": ("p02_estructura_proyecto.png",
               "Listado real de la carpeta del proyecto, tomado directamente de la terminal."),
        "03": ("p03_paquetes_instalados.png",
               "<code>dotnet list package</code> contra el proyecto real: las cuatro "
               "versiones instaladas, incluida la corrección de la Decisión 8."),
        "04": ("p04_carpetas_creadas.png",
               "Confirmación real de que <code>Models</code> y <code>Data</code> existen "
               "en el proyecto, con su contenido."),
        "05": ("p05_modelo_paciente.png",
               "<code>Models/Paciente.cs</code> abierto en Visual Studio Code."),
        "06": ("p06_dbcontext.png",
               "<code>Data/ClinicaDbContext.cs</code> abierto en Visual Studio Code."),
        "07": ("p07_compose_solo_db.png",
               "Reproducción de la primera versión del archivo (solo el servicio "
               "<code>DB</code>), en un archivo temporal abierto en Visual Studio Code "
               "para ilustrar ese momento del desarrollo; el archivo real ya evolucionó "
               "a su versión final (Paso 15)."),
        "08": ("p08_docker_up_db.png",
               "<code>docker compose up -d DB</code> y <code>docker ps</code> reales, "
               "contra el proyecto."),
        "09": ("p09_appsettings.png",
               "<code>appsettings.json</code> abierto en Visual Studio Code."),
        "10": ("p10_program.png",
               "<code>Program.cs</code> abierto en Visual Studio Code."),
        "11": ("p11_controller.png",
               "<code>Controllers/PacientesController.cs</code> abierto en Visual Studio Code."),
        "12": ("p12_factory.png",
               "<code>ClinicaDbContextFactory.cs</code> abierto en Visual Studio Code."),
        "13": ("p13_migraciones_lista.png",
               "<code>dotnet ef migrations list</code> real, mostrando las dos "
               "migraciones aplicadas a la base de datos del proyecto."),
        "14": ("p14_dockerfile.png",
               "<code>Dockerfile</code> abierto en Visual Studio Code."),
        "15": ("p15_compose_final.png",
               "<code>docker-compose.yml</code>, versión final, abierto en Visual Studio Code."),
        "16": ("p16_docker_compose_build.png",
               "Salida real de <code>docker compose up -d --build</code> contra el "
               "proyecto, con las capas de BuildKit y el estado final de los dos "
               "contenedores."),
        "17": ("p17_docker_compose_ps.png",
               "<code>docker compose ps</code> real, los dos contenedores activos."),
    }
    for numero, (nombre_archivo, pie) in CAPTURAS_PASO.items():
        figura = (
            '<figure>' + img_tag(nombre_archivo) +
            '<figcaption><b>Captura — Paso ' + numero + '.</b> ' + pie + '</figcaption>'
            '</figure>'
        )
        marcador = '<h3><span class="numero">' + numero + '</span>'
        idx = html.index(marcador)
        idx_cierre = html.index('</h3>', idx) + len('</h3>')
        html = html[:idx_cierre] + figura + html[idx_cierre:]

    # Paso 18 (el hueco de numeracion): la pagina real del enunciado como evidencia.
    figura18 = (
        '<figure>' + img_tag("p18_enunciado_pagina13.png") +
        '<figcaption><b>Captura — Paso 18.</b> Página 13 del enunciado original, '
        'convertida directamente desde el PDF: se ve el Paso 17 seguido del Paso 19, '
        'sin que exista ningún "Paso 18" en el documento.</figcaption>'
        '</figure>'
    )
    marcador18 = '<span class="et">Nota sobre el Paso 18</span>'
    idx18 = html.index(marcador18)
    idx18_cierre = html.index('</p>', idx18) + len('</p>')
    html = html[:idx18_cierre] + figura18 + html[idx18_cierre:]

    restantes = re.findall(r"@@(?:IMG|CODE):[^@]+@@", html)
    if restantes:
        print("ADVERTENCIA: marcadores sin resolver:", restantes)

    with io.open(SALIDA, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(html)
    print("Informe ->", SALIDA)


if __name__ == "__main__":
    main()
