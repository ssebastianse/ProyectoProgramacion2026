#include "Gestor_Tareas.h"

#ifdef _WIN32
    #define EXPORTAR __declspec(dllexport)
#else
    #define EXPORTAR
#endif

static GestorTareas gestor("tareas.txt");
static string bufferTexto;

extern "C" {

    EXPORTAR void iniciarGestor() {
        gestor.cargarDesdeArchivo();
    }

    EXPORTAR const char* crearTareaAcademica(const char* titulo, const char* desc, const char* prioridad,
                                             const char* materia, int dia, int mes, int anio) {
        bufferTexto = gestor.agregarAcademica(titulo, desc, prioridad, materia, dia, mes, anio);
        return bufferTexto.c_str();
    }

    EXPORTAR const char* crearTareaCotidiana(const char* titulo, const char* desc, const char* prioridad,
                                             const char* actividad, const char* responsable) {
        bufferTexto = gestor.agregarCotidiana(titulo, desc, prioridad, actividad, responsable);
        return bufferTexto.c_str();
    }

    EXPORTAR const char* crearTareaSalud(const char* titulo, const char* desc, const char* prioridad,
                                         const char* ejercicio, float horas) {
        bufferTexto = gestor.agregarSalud(titulo, desc, prioridad, ejercicio, horas);
        return bufferTexto.c_str();
    }

    EXPORTAR const char* crearTareaPago(const char* titulo, const char* desc, const char* prioridad,
                                        float cantidad, const char* banco, const char* tramite,
                                        int dia, int mes, int anio) {
        bufferTexto = gestor.agregarPago(titulo, desc, prioridad, cantidad, banco, tramite, dia, mes, anio);
        return bufferTexto.c_str();
    }

    EXPORTAR const char* obtenerTareas() {
        bufferTexto = gestor.obtenerListaParaInterfaz();
        return bufferTexto.c_str();
    }

    // Nueva funcion para filtrar desde un Combobox o botones en Tkinter
    EXPORTAR const char* filtrarPorPrioridad(const char* prioridad) {
        bufferTexto = gestor.obtenerTareasPorPrioridad(prioridad);
        return bufferTexto.c_str();
    }

    EXPORTAR int completarTarea(int id) {
        return gestor.marcarCompletada(id) ? 1 : 0;
    }

    EXPORTAR int eliminarTarea(int id) {
        return gestor.eliminarTarea(id) ? 1 : 0;
    }
}