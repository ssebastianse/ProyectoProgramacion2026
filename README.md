# Gestor de Tareas Híbrido (C++ + Python)

Aplicación de escritorio para organizar actividades diarias y escolares. Combina la velocidad y el manejo de memoria de **C++** con una interfaz gráfica sencilla y amigable hecha en **Python**.

---

## 1. Título y Descripción del Proyecto

**Gestor de Tareas Híbrido C++ / Python (`ProyectoProgramacion2026`)** es un programa diseñado para administrar pendientes personales en un solo lugar, aplicando los conceptos principales de la **Programación Orientada a Objetos (POO)**.

* **¿Para qué sirve y dónde se aplica?**
  * **Propósito:** Poner en práctica la herencia, el polimorfismo y el manejo de memoria dinámica en C++, conectando ese código con una ventana visual en Python mediante la librería `ctypes`.
  * **Uso práctico:** Está pensado para estudiantes o cualquier persona que quiera llevar el control de sus pendientes de escuela, casa, salud y pagos, filtrarlos por prioridad y guardarlos automáticamente en su computadora sin necesitar internet ni programas pesados.

### Características principales
* **4 tipos de tareas:** Maneja tareas **Académicas**, **Cotidianas**, **de Salud** y **de Pagos**, cada una con sus propios datos (como materia, fecha de entrega, duración en horas o monto a pagar).
* **Conexión directa C++ y Python:** Todo el motor lógico se compila en una librería (`gestor_tareas.dll` en Windows o `.so` en Linux) que Python carga al abrirse.
* **Guardado automático:** Todas las tareas se almacenan en un archivo de texto (`data/tareas.txt`) separado por barras verticales (`|`) para no perder información al cerrar el programa.
* **Protección contra errores:** El programa revisa que no guardes títulos vacíos, fechas que no existen (como el 31 de febrero) o números mal escritos, y si falta el archivo `.dll`, abre en modo seguro sin cerrarse de golpe.

---

## 2. Arquitectura del Sistema y Diagrama de Clases (UML)

El proyecto está dividido en tres capas para separar el diseño visual de la lógica interna:

1. **Capa de Presentación (`src/gui/`):** Ventana en Python (`Tkinter`) donde el usuario escribe sus tareas, aplica filtros y marca pendientes como completados.
2. **Capa de Conexión (`src/engine/cpp/`):** Funciones `extern "C"` que traducen los textos y números entre Python y C++.
3. **Capa de Lógica y Datos (`src/engine/include/` y `data/`):** Clases en C++ con herencia y polimorfismo que procesan las tareas en memoria y las guardan en `tareas.txt`.

### Diagrama UML de Clases

```text
+-------------------------------------------------------+
|                   <<Clase Base>>                      |
|                        Tarea                          |
+-------------------------------------------------------+
| # titulo : string                                     |
| # descripcion : string                                |
| # prioridad : string                                  |
| # completada : bool                                   |
+-------------------------------------------------------+
| + getTipo() : string (virtual)                        |
| + mostrarDetalle() : string (virtual)                 |
| + toFileString() : string (virtual)                   |
+-------------------------------------------------------+
            ^             ^             ^             ^
            |             |             |             |
   +--------+     +-------+     +-------+     +-------+--------+
   |              |             |             |                |
+--+------------+ +--+--------+ +--+--------+ +--+-------------+
|TareaAcademica | |TareaCotid.| |TareaSalud | |   TareaPago    |
+---------------+ +-----------+ +-----------+ +----------------+
| - materia     | | - lugar   | | - tipo    | | - monto        |
| - fechaEntr.  | | - duracion| | - hora    | | - fechaLimite  |
+---------------+ +-----------+ +-----------+ +----------------+