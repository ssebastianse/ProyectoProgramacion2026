Gestor de Tareas Híbrido (C++ + Python)Aplicación de escritorio para organizar actividades diarias y escolares. Combina la velocidad y el manejo de memoria de C++ con una interfaz gráfica sencilla y amigable hecha en Python.1. Título y Descripción del ProyectoGestor de Tareas Híbrido C++ / Python (ProyectoProgramacion2026) es un programa diseñado para administrar pendientes personales en un solo lugar, aplicando los conceptos principales de la Programación Orientada a Objetos (POO).¿Para qué sirve y dónde se aplica?Propósito: Poner en práctica la herencia, el polimorfismo y el manejo de memoria dinámica en C++, conectando ese código con una ventana visual en Python mediante la librería ctypes.Uso práctico: Está pensado para estudiantes o cualquier persona que quiera llevar el control de sus pendientes de escuela, casa, salud y pagos, filtrarlos por prioridad y guardarlos automáticamente en su computadora sin necesitar internet ni programas pesados.Características principales4 tipos de tareas: Maneja tareas Académicas, Cotidianas, de Salud y de Pagos, cada una con sus propios datos (como materia, fecha de entrega, duración en horas o monto a pagar).Conexión directa C++ y Python: Todo el motor lógico se compila en una librería (gestor_tareas.dll en Windows o .so en Linux) que Python carga al abrirse.Guardado automático: Todas las tareas se almacenan en un archivo de texto (tareas.txt) separado por barras verticales (|) para no perder información al cerrar el programa.Protección contra errores: El programa revisa que no guardes títulos vacíos, fechas que no existen (como el 31 de febrero) o números mal escritos, y si falta el archivo .dll, abre en modo seguro sin cerrarse de golpe.2. Arquitectura del Sistema y Diagrama UMLEl proyecto divide el trabajo en dos partes independientes:Motor en C++ (src/engine/): Crea las tareas en memoria, las filtra, las marca como completadas, las borra y las guarda en tareas.txt.Ventana en Python (src/gui/): Muestra los botones, formularios y tablas al usuario, y le pide al motor de C++ que haga las operaciones a través de BridgeDLL.cpp.2.1. Diagrama de Clases UML (Motor C++)classDiagram
    direction TB

    class Tarea {
        <<abstract>>
        #int id
        #string titulo
        #string descripcion
        #string estado
        #string prioridad
        +Tarea(id, titulo, desc, prioridad)
        +virtual ~Tarea()
        +getId() int
        +getPrioridad() string
        +completar() void
        +virtual mostrarDetalles() string*
        +virtual serializar() string*
    }

    class TareaAcademica {
        -string materia
        -int dia
        -int mes
        -int anio
        +mostrarDetalles() string
        +serializar() string
    }

    class TareaCotidiana {
        -string categoria
        -float duracionHoras
        +mostrarDetalles() string
        +serializar() string
    }

    class TareaSalud {
        -string tipoActividad
        -string horario
        +mostrarDetalles() string
        +serializar() string
    }

    class TareaPago {
        -float monto
        -string fechaLimite
        +mostrarDetalles() string
        +serializar() string
    }

    class GestorTareas {
        -vector~Tarea*~ listaTareas
        -string archivoDatos
        -int siguienteId
        +~GestorTareas()
        +agregarTarea(Tarea* nueva) void
        +obtenerTodas() string
        +filtrarPorPrioridad(string nivel) string
        +completarTarea(int id) bool
        +eliminarTarea(int id) bool
        +guardarEnArchivo() void
        +cargarDesdeArchivo() void
    }

    class BridgeDLL {
        <<extern "C">>
        -static GestorTareas gestor
        -static string bufferTexto
        +iniciarGestor(const char* ruta) void
        +crearTareaAcademica(...) const char*
        +crearTareaCotidiana(...) const char*
        +crearTareaSalud(...) const char*
        +crearTareaPago(...) const char*
        +obtenerTareas() const char*
        +filtrarPorPrioridad(const char* p) const char*
        +completarTarea(int id) int
        +eliminarTarea(int id) int
    }

    Tarea <|-- TareaAcademica
    Tarea <|-- TareaCotidiana
    Tarea <|-- TareaSalud
    Tarea <|-- TareaPago
    GestorTareas "1" *-- "0..*" Tarea : guarda en memoria
    BridgeDLL ..> GestorTareas : usa
2.2. Flujo de comunicación (Python ctypes ↔ DLL C++)sequenceDiagram
    autonumber
    actor Usuario
    participant GUI as Ventana Python<br/>(interfaz_tareas-v6.py)
    participant Bridge as Puente ctypes<br/>(MotorTareasBridge)
    participant DLL as BridgeDLL.cpp<br/>(extern "C")
    participant Engine as GestorTareas<br/>(Motor C++)
    participant Disk as data/tareas.txt

    Usuario->>GUI: Llena el formulario y da clic en "Guardar"
    GUI->>GUI: Revisa que el título y la fecha sean válidos
    GUI->>Bridge: Llama a crear_tarea_academica(...)
    Bridge->>Bridge: Convierte los textos a formato UTF-8 (bytes)
    Bridge->>DLL: Ejecuta crearTareaAcademica(...)
    DLL->>Engine: Crea el objeto con new TareaAcademica(...)
    Engine->>Disk: Guarda la tarea en tareas.txt
    DLL-->>Bridge: Devuelve el texto de confirmación
    Bridge-->>GUI: Convierte la respuesta a texto de Python
    GUI->>Disk: Lee la descripción completa desde tareas.txt
    GUI-->>Usuario: Actualiza la tabla en pantalla
2.3. Funciones conectadas entre C++ y PythonFunción en BridgeDLL.cppDatos que recibeDato que devuelve¿Qué hace?iniciarGestorRuta de tareas.txtNada (void)Arranca el motor y carga las tareas guardadas.crearTareaAcademicaTítulo, desc., prioridad, materia, día, mes, añoTexto (const char*)Crea una tarea escolar y la guarda.crearTareaCotidianaTítulo, desc., prioridad, categoría, horasTexto (const char*)Crea una tarea diaria con su duración.crearTareaSaludTítulo, desc., prioridad, actividad, horarioTexto (const char*)Crea un recordatorio de salud o ejercicio.crearTareaPagoTítulo, desc., prioridad, fecha límite, montoTexto (const char*)Crea un pendiente de pago con su cantidad.obtenerTareasNingunoTexto (const char*)Devuelve todas las tareas registradas.filtrarPorPrioridadPrioridad (Alta, Media o Baja)Texto (const char*)Devuelve solo las tareas de esa prioridad.completarTareaID de la tarea (int)1 (bien) o 0 (error)Marca la tarea como completada.eliminarTareaID de la tarea (int)1 (bien) o 0 (error)Borra la tarea de la memoria y del archivo.3. Requisitos del SistemaPara compilar y correr el proyecto necesitas tener instalado:Sistema Operativo: Windows 10/11, Linux o macOS.Compilador de C++17 o superior:Windows: MinGW-w64 (g++), clang++ o MSVC (Visual Studio).Linux / macOS: g++ o clang++.Python 3.10 o superior (probado en Python 3.12).Paquetes de Python:tkinter y ctypes (ya vienen incluidos al instalar Python en Windows y macOS).CustomTkinter / Pillow (opcionales, incluidos en requirements.txt por si se amplía la interfaz).Nota para Linux (Ubuntu/Debian): Si al ejecutar Python te indica que falta tkinter, instálalo con:sudo apt update && sudo apt install -y python3-tk
4. Instrucciones de Compilación y EjecuciónAbre una terminal en la carpeta principal del proyecto (ProyectoProgramacion2026) y sigue estos pasos:Paso 1: Clonar el repositoriogit clone https://github.com/<usuario-o-equipo>/ProyectoProgramacion2026.git
cd ProyectoProgramacion2026
Paso 2: Compilar el motor de C++ (generar la DLL / SO)En Windows (usando g++):g++ -shared -O3 -std=c++17 -Isrc/engine/include src/engine/cpp/*.cpp -o lib/gestor_tareas.dll
En Linux o macOS (usando g++):g++ -shared -fPIC -O3 -std=c++17 -Isrc/engine/include src/engine/cpp/*.cpp -o lib/libgestor_tareas.so
Paso 3: Abrir la interfaz gráfica (GUI)python src/gui/interfaz_tareas-v6.py
5. Estructura de Directorios del RepositorioEl proyecto está organizado en carpetas para mantener separado el código de C++, la interfaz en Python, los archivos compilados y los datos:ProyectoProgramacion2026/
├── data/
│   └── tareas.txt                  # Archivo donde se guardan las tareas separadas por '|'
├── docs/
│   └── presentacion_proyecto.pptx  # Diapositivas de exposición y documentación visual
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
6. Matriz de Registro de ContribucionesTabla con los integrantes del equipo y las partes del proyecto que desarrolló cada quien:IntegranteUsuario de GitHubRol en el EquipoMódulos y Archivos ResponsablesJavier Castañeda Cotera@usuario-javierArquitecto C++ (POO y Lógica)Diseño de clases, herencia, polimorfismo y gestión de memoria (src/engine/include/Tareas.h, src/engine/include/Gestor_Tareas.h).Jorge Adrián Pérez Fernández@usuario-jorgePuente C++/Python y PersistenciaInteroperabilidad con ctypes (src/engine/cpp/BridgeDLL.cpp), guardado/lectura en tareas.txt y documentación (README.md).Sebastián Sánchez Escobar@usuario-sebastianDesarrollador Frontend (Python)Interfaz gráfica en Tkinter, formularios, filtros visuales y validación de datos (src/gui/interfaz_tareas-v6.py).7. Verificación de Permisos de ColaboradorConfirmamos que el repositorio cumple con los permisos solicitados para su revisión:[x] Cuenta agregada: p.daniel.vazquez@gmail.com[x] Rol asignado: Colaborador (Collaborator) configurado en Settings → Collaborators dentro de GitHub.[x] Estado del repositorio: Código fuente, carpetas y documentación actualizados en la rama principal (main).