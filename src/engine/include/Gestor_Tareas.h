#ifndef GESTOR_TAREAS_H
#define GESTOR_TAREAS_H

#include "Tareas.h"
#include <vector>
#include <fstream>
#include <algorithm>
#include <cctype>

class GestorTareas {
private:
    vector<Tarea*> listaTareas;
    int siguienteId;
    string rutaArchivo;

    // Evita que el usuario rompa el archivo si escribe el simbolo '|'
    string limpiarTexto(string texto) {
        replace(texto.begin(), texto.end(), '|', '-');
        return texto;
    }

    // Verifica que un texto no este vacio ni tenga puros espacios
    bool esTextoValido(const string& texto) {
        for (char c : texto) {
            if (c != ' ' && c != '\t' && c != '\n') return true;
        }
        return false;
    }

    // Si el usuario no elige prioridad, se asigna "Media" por defecto
    string normalizarPrioridad(string prioridad) {
        if (!esTextoValido(prioridad)) return "Media";
        return limpiarTexto(prioridad);
    }

    // Convierte a minusculas para comparar sin importar mayusculas
    string aMinusculas(string texto) const {
        for (size_t i = 0; i < texto.length(); i++) {
            texto[i] = tolower(texto[i]);
        }
        return texto;
    }

public:
    GestorTareas(string archivo = "tareas.txt") : siguienteId(1), rutaArchivo(archivo) {}

    ~GestorTareas() {
        limpiarMemoria();
    }

    void limpiarMemoria() {
        for (Tarea* t : listaTareas) {
            delete t;
        }
        listaTareas.clear();
    }

    // --- METODOS PARA CREAR TAREAS ---

    string agregarAcademica(string titulo, string desc, string prioridad,
                            string materia, int dia, int mes, int anio) {
        if (!esTextoValido(titulo)) return "ERROR: El titulo no puede estar vacio.";

        FechaLimite fecha(dia, mes, anio);
        Tarea* nueva = new TareaAcademica(
            siguienteId++, limpiarTexto(titulo), limpiarTexto(desc),
            normalizarPrioridad(prioridad), limpiarTexto(materia), fecha
        );
        listaTareas.push_back(nueva);
        guardarEnArchivo();
        return "OK";
    }

    string agregarCotidiana(string titulo, string desc, string prioridad,
                            string actividad, string nombrePersona) {
        if (!esTextoValido(titulo)) return "ERROR: El titulo no puede estar vacio.";

        Persona resp(limpiarTexto(nombrePersona));
        Tarea* nueva = new TareaCotidiana(
            siguienteId++, limpiarTexto(titulo), limpiarTexto(desc),
            normalizarPrioridad(prioridad), limpiarTexto(actividad), resp
        );
        listaTareas.push_back(nueva);
        guardarEnArchivo();
        return "OK";
    }

    string agregarSalud(string titulo, string desc, string prioridad,
                        string ejercicio, float horas) {
        if (!esTextoValido(titulo)) return "ERROR: El titulo no puede estar vacio.";

        Tarea* nueva = new TareaSalud(
            siguienteId++, limpiarTexto(titulo), limpiarTexto(desc),
            normalizarPrioridad(prioridad), limpiarTexto(ejercicio), horas
        );
        listaTareas.push_back(nueva);
        guardarEnArchivo();
        return "OK";
    }

    string agregarPago(string titulo, string desc, string prioridad,
                       float cantidad, string banco, string tramite, int dia, int mes, int anio) {
        if (!esTextoValido(titulo)) return "ERROR: El titulo no puede estar vacio.";

        FechaLimite fecha(dia, mes, anio);
        Tarea* nueva = new TareaPago(
            siguienteId++, limpiarTexto(titulo), limpiarTexto(desc),
            normalizarPrioridad(prioridad), cantidad, limpiarTexto(banco), limpiarTexto(tramite), fecha
        );
        listaTareas.push_back(nueva);
        guardarEnArchivo();
        return "OK";
    }

    // --- OPERACIONES SOBRE LA LISTA ---

    bool marcarCompletada(int id) {
        for (Tarea* t : listaTareas) {
            if (t->getId() == id) {
                t->marcarCompletada();
                guardarEnArchivo();
                return true;
            }
        }
        return false;
    }

    bool eliminarTarea(int id) {
        for (size_t i = 0; i < listaTareas.size(); i++) {
            if (listaTareas[i]->getId() == id) {
                delete listaTareas[i];
                listaTareas.erase(listaTareas.begin() + i);
                guardarEnArchivo();
                return true;
            }
        }
        return false;
    }

    // Devuelve todas las tareas: ID|DETALLES_COMPLETOS|ESTADO|PRIORIDAD
    string obtenerListaParaInterfaz() const {
        string resultado = "";
        for (const Tarea* t : listaTareas) {
            resultado += to_string(t->getId()) + "|" +
                         t->mostrarDetalles() + "|" +
                         t->getEstado() + "|" +
                         t->getPrioridad() + "\n";
        }
        return resultado;
    }

    // Devuelve solo las tareas que coincidan con la prioridad ("Alta", "Media", "Baja" o "Todas")
    string obtenerTareasPorPrioridad(string prioridadBuscada) const {
        string filtro = aMinusculas(prioridadBuscada);
        if (filtro == "todas" || filtro.empty()) {
            return obtenerListaParaInterfaz();
        }

        string resultado = "";
        for (const Tarea* t : listaTareas) {
            if (aMinusculas(t->getPrioridad()) == filtro) {
                resultado += to_string(t->getId()) + "|" +
                             t->mostrarDetalles() + "|" +
                             t->getEstado() + "|" +
                             t->getPrioridad() + "\n";
            }
        }
        return resultado;
    }

    // --- PERSISTENCIA EN ARCHIVO DE TEXTO ---

    void guardarEnArchivo() const {
        ofstream archivo(rutaArchivo);
        if (!archivo.is_open()) return;

        for (const Tarea* t : listaTareas) {
            archivo << t->serializar() << "\n";
        }
        archivo.close();
    }

    void cargarDesdeArchivo() {
        ifstream archivo(rutaArchivo);
        if (!archivo.is_open()) return;

        limpiarMemoria();
        string linea;
        int maxId = 0;

        while (getline(archivo, linea)) {
            if (linea.empty()) continue;

            stringstream ss(linea);
            vector<string> datos;
            string campo;

            while (getline(ss, campo, '|')) {
                datos.push_back(campo);
            }

            if (datos.size() < 6) continue;

            string tipo = datos[0];
            int id = stoi(datos[1]);
            string titulo = datos[2];
            string desc = datos[3];
            string estado = datos[4];
            string prioridad = datos[5];

            if (id > maxId) maxId = id;

            if (tipo == "ACADEMICA" && datos.size() >= 10) {
                FechaLimite f(stoi(datos[7]), stoi(datos[8]), stoi(datos[9]));
                listaTareas.push_back(new TareaAcademica(id, titulo, desc, prioridad, datos[6], f, estado));
            }
            else if (tipo == "COTIDIANA" && datos.size() >= 8) {
                Persona p(datos[7]);
                listaTareas.push_back(new TareaCotidiana(id, titulo, desc, prioridad, datos[6], p, estado));
            }
            else if (tipo == "SALUD" && datos.size() >= 8) {
                listaTareas.push_back(new TareaSalud(id, titulo, desc, prioridad, datos[6], stof(datos[7]), estado));
            }
            else if (tipo == "PAGO" && datos.size() >= 12) {
                FechaLimite f(stoi(datos[9]), stoi(datos[10]), stoi(datos[11]));
                listaTareas.push_back(new TareaPago(id, titulo, desc, prioridad, stof(datos[6]), datos[7], datos[8], f, estado));
            }
        }

        siguienteId = maxId + 1;
        archivo.close();
    }
};

#endif