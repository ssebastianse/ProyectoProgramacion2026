Markdown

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
```

### Tabla de Funciones del Puente C++ (`BridgeDLL.cpp`)

| Función en C++ | Datos que recibe | Qué devuelve | Descripción |
| :--- | :--- | :--- | :--- |
| `inicializarSistema` | Ninguno | Nada (`void`) | Prepara el gestor en memoria y carga las tareas guardadas en `tareas.txt`. |
| `agregarTarea` | Tipo, título, descripción, prioridad, dato 1, dato 2 | `1` (bien) o `0` (error) | Crea la tarea según su categoría, la guarda en memoria y actualiza el archivo. |
| `obtenerTareas` | Ninguno | Texto (`const char*`) | Devuelve todas las tareas registradas en una sola cadena de texto. |
| `filtrarPorPrioridad` | Prioridad (`Alta`, `Media` o `Baja`) | Texto (`const char*`) | Devuelve solo las tareas que coinciden con esa prioridad. |
| `completarTarea` | ID de la tarea (`int`) | `1` (bien) o `0` (error) | Marca la tarea seleccionada como completada y guarda el cambio. |
| `eliminarTarea` | ID de la tarea (`int`) | `1` (bien) o `0` (error) | Borra la tarea de la memoria y actualiza `tareas.txt`. |

---

## 3. Requisitos del Sistema

Para compilar y correr el proyecto necesitas tener instalado:

* **Sistema Operativo:** Windows 10/11, Linux o macOS.
* **Compilador de C++17 o superior:**
  * *Windows:* MinGW-w64 (`g++`), `clang++` o MSVC (Visual Studio).
  * *Linux / macOS:* `g++` o `clang++`.
* **Python 3.10 o superior** (probado en Python 3.12).
* **Paquetes de Python:** `tkinter` y `ctypes` (ya vienen incluidos al instalar Python en Windows y macOS).

> **Nota para Linux (Ubuntu/Debian):** Si al ejecutar Python te indica que falta `tkinter`, instálalo con: `sudo apt update && sudo apt install -y python3-tk`

---

## 4. Instrucciones de Compilación y Ejecución

Abre una terminal en la carpeta principal del proyecto (`ProyectoProgramacion2026`) y sigue estos pasos:

### Paso 1: Clonar el repositorio
```bash
git clone [https://github.com/ssebastianse/ProyectoProgramacion2026.git](https://github.com/ssebastianse/ProyectoProgramacion2026.git)
cd ProyectoProgramacion2026
```

### Paso 2: Compilar el motor de C++ (generar la DLL / SO)
* **En Windows (usando `g++`):**
```bash
g++ -shared -O3 -std=c++17 -Isrc/engine/include src/engine/cpp/*.cpp -o lib/gestor_tareas.dll
```
* **En Linux o macOS (usando `g++`):**
```bash
g++ -shared -fPIC -O3 -std=c++17 -Isrc/engine/include src/engine/cpp/*.cpp -o lib/gestor_tareas.so
```

### Paso 3: Abrir la interfaz gráfica (GUI)
```bash
python src/gui/interfaz_tareas-v6.py
```

---

## 5. Estructura de Directorios del Repositorio

El proyecto está organizado en carpetas para mantener separado el código de C++, la interfaz en Python, los archivos compilados y los datos:

```text
ProyectoProgramacion2026/
├── data/
│   └── tareas.txt                  # Archivo donde se guardan las tareas separadas por '|'
├── docs/
│   └── .gitkeep                    # Documentación visual y presentación del proyecto
├── lib/
│   └── gestor_tareas.dll           # Librería compilada de C++ (.dll en Windows / .so en Linux)
├── src/
│   ├── engine/
│   │   ├── include/
│   │   │   ├── Tareas.h            # Clase base Tarea y sus 4 clases hijas
│   │   │   └── Gestor_Tareas.h     # Manejo de memoria (vector<Tarea*>) y lectura/escritura de archivo
│   │   └── cpp/
│   │       └── BridgeDLL.cpp       # Funciones extern "C" para conectar con Python
│   └── gui/
│       └── interfaz_tareas-v6.py   # Ventana principal en Python (Tkinter) y conexión ctypes
└── README.md                       # Documentación principal del proyecto
```

---

## 6. Matriz de Registro de Contribuciones

Tabla con los integrantes del equipo y las partes del proyecto que desarrolló cada quien:

| Integrante | Usuario de GitHub | Rol en el Equipo | Módulos y Archivos Responsables |
| :--- | :--- | :--- | :--- |
| **Javier Castañeda Cotera** | `@<usuario-javier>` | Arquitecto C++ (POO y Lógica) | Diseño de clases, herencia, polimorfismo y gestión de memoria (`src/engine/include/Tareas.h`, `src/engine/include/Gestor_Tareas.h`). |
| **Jorge Adrián Pérez Fernández** | `@Adrian-623` | Puente C++/Python y Persistencia | Interoperabilidad con `ctypes` (`src/engine/cpp/BridgeDLL.cpp`), guardado/lectura en `tareas.txt` y documentación (`README.md`). |
| **Sebastián Sánchez Escobar** | `@ssebastianse` | Desarrollador Frontend (Python) | Interfaz gráfica en `Tkinter`, formularios, filtros visuales y validación de datos (`src/gui/interfaz_tareas-v6.py`). |

---