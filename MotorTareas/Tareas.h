#ifndef TAREAS_H
#define TAREAS_H

#include <string>
#include <sstream>
#include <iomanip>

using namespace std;

// --- SUBOBJETOS (COMPOSICION) ---

class FechaLimite {
private:
    int dia;
    int mes;
    int anio;

public:
    FechaLimite(int d = 1, int m = 1, int a = 2026) : dia(d), mes(m), anio(a) {}

    string getFecha() const {
        stringstream ss;
        ss << (dia < 10 ? "0" : "") << dia << "/"
           << (mes < 10 ? "0" : "") << mes << "/" << anio;
        return ss.str();
    }

    int getDia() const { return dia; }
    int getMes() const { return mes; }
    int getAnio() const { return anio; }
};

class Persona {
private:
    string nombre;

public:
    Persona(string n = "Sin asignar") : nombre(n) {}
    string getNombre() const { return nombre; }
};

// --- CLASE BASE ABSTRACTA ---

class Tarea {
protected:
    int id;
    string titulo;
    string descripcion;
    string estado;
    string prioridad;

public:
    Tarea(int _id, string _titulo, string _desc, string _prioridad, string _estado = "Pendiente")
        : id(_id), titulo(_titulo), descripcion(_desc), prioridad(_prioridad), estado(_estado) {}

    // Destructor virtual obligatorio cuando usamos herencia y punteros
    virtual ~Tarea() {}

    // Métodos virtuales puros (Polimorfismo)
    virtual string mostrarDetalles() const = 0;
    virtual string serializar() const = 0;

    void marcarCompletada() {
        estado = "Completada";
    }

    void marcarPendiente() {
        estado = "Pendiente";
    }

    int getId() const { return id; }
    string getTitulo() const { return titulo; }
    string getEstado() const { return estado; }
    string getPrioridad() const { return prioridad; }
};

// --- CLASES DERIVADAS (HERENCIA) ---

class TareaAcademica : public Tarea {
private:
    string materia;
    FechaLimite fechaLimite;

public:
    TareaAcademica(int _id, string _titulo, string _desc, string _prioridad,
                   string _materia, FechaLimite _fecha, string _estado = "Pendiente")
        : Tarea(_id, _titulo, _desc, _prioridad, _estado), materia(_materia), fechaLimite(_fecha) {}

    string mostrarDetalles() const override {
        return "[Academica] " + titulo + " | Materia: " + materia +
               " | Entrega: " + fechaLimite.getFecha() +
               " | Prioridad: " + prioridad + " | Estado: " + estado;
    }

    string serializar() const override {
        return "ACADEMICA|" + to_string(id) + "|" + titulo + "|" + descripcion + "|" +
               estado + "|" + prioridad + "|" + materia + "|" +
               to_string(fechaLimite.getDia()) + "|" + to_string(fechaLimite.getMes()) + "|" +
               to_string(fechaLimite.getAnio());
    }
};

class TareaCotidiana : public Tarea {
private:
    string tipoActividad; // Ej: Compras, Trapear, Lavar trastes, Lavar ropa
    Persona responsable;

public:
    TareaCotidiana(int _id, string _titulo, string _desc, string _prioridad,
                   string _actividad, Persona _resp, string _estado = "Pendiente")
        : Tarea(_id, _titulo, _desc, _prioridad, _estado), tipoActividad(_actividad), responsable(_resp) {}

    string mostrarDetalles() const override {
        return "[Hogar] " + titulo + " | Actividad: " + tipoActividad +
               " | Responsable: " + responsable.getNombre() +
               " | Prioridad: " + prioridad + " | Estado: " + estado;
    }

    string serializar() const override {
        return "COTIDIANA|" + to_string(id) + "|" + titulo + "|" + descripcion + "|" +
               estado + "|" + prioridad + "|" + tipoActividad + "|" + responsable.getNombre();
    }
};

class TareaSalud : public Tarea {
private:
    string tipoEjercicio;
    float horas;

public:
    TareaSalud(int _id, string _titulo, string _desc, string _prioridad,
               string _ejercicio, float _horas, string _estado = "Pendiente")
        : Tarea(_id, _titulo, _desc, _prioridad, _estado), tipoEjercicio(_ejercicio), horas(_horas) {}

    string mostrarDetalles() const override {
        stringstream ss;
        ss << fixed << setprecision(1) << horas;
        return "[Salud] " + titulo + " | Rutina: " + tipoEjercicio +
               " | Duracion: " + ss.str() + " hrs" +
               " | Prioridad: " + prioridad + " | Estado: " + estado;
    }

    string serializar() const override {
        return "SALUD|" + to_string(id) + "|" + titulo + "|" + descripcion + "|" +
               estado + "|" + prioridad + "|" + tipoEjercicio + "|" + to_string(horas);
    }
};

class TareaPago : public Tarea {
private:
    float cantidad;
    string banco;
    string tipoTramite;
    FechaLimite fechaLimite;

public:
    TareaPago(int _id, string _titulo, string _desc, string _prioridad,
              float _cantidad, string _banco, string _tramite, FechaLimite _fecha, string _estado = "Pendiente")
        : Tarea(_id, _titulo, _desc, _prioridad, _estado),
          cantidad(_cantidad), banco(_banco), tipoTramite(_tramite), fechaLimite(_fecha) {}

    string mostrarDetalles() const override {
        stringstream ss;
        ss << fixed << setprecision(2) << cantidad;
        return "[Pago] " + titulo + " | Monto: $" + ss.str() +
               " | Banco: " + banco + " (" + tipoTramite + ")" +
               " | Limite: " + fechaLimite.getFecha() +
               " | Prioridad: " + prioridad + " | Estado: " + estado;
    }

    string serializar() const override {
        return "PAGO|" + to_string(id) + "|" + titulo + "|" + descripcion + "|" +
               estado + "|" + prioridad + "|" + to_string(cantidad) + "|" + banco + "|" +
               tipoTramite + "|" + to_string(fechaLimite.getDia()) + "|" +
               to_string(fechaLimite.getMes()) + "|" + to_string(fechaLimite.getAnio());
    }
};

#endif