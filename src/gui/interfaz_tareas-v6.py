import ctypes
import datetime
import os
import re
import tkinter as tk
from tkinter import messagebox, font as tkfont

DLL_FILENAME = "gestor_tareas.dll"

# Factor de escala según el DPI de la pantalla. Se calcula en main() con configurar_escala().
ESCALA = 1.0


def px(valor):
    """Convierte píxeles 'de diseño' (96 DPI) a píxeles reales de esta pantalla."""
    return int(round(valor * ESCALA))


def configurar_escala(root):
    global ESCALA
    try:
        ESCALA = max(1.0, min(2.5, root.winfo_fpixels("1i") / 96.0))
    except tk.TclError:
        ESCALA = 1.0


def activar_dpi_awareness_windows():
    """Evita el escalado borroso de Windows en pantallas con DPI > 100% (125%, 150%, etc.)."""
    if os.name != "nt":
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


# ---------------------------------------------------------------------------
# PALETAS
# Cada tema se define con pocos colores base; el resto (bordes, tintes suaves,
# hover, etc.) se calcula mezclando colores, así todos los temas son coherentes.
# ---------------------------------------------------------------------------

def _rgb(color_hex):
    c = color_hex.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def mezclar(a, b, t):
    """Mezcla dos colores hex. t=0 devuelve 'a', t=1 devuelve 'b'."""
    ra, rb = _rgb(a), _rgb(b)
    return "#%02X%02X%02X" % tuple(round(x + (y - x) * t) for x, y in zip(ra, rb))


# Colores con significado (iguales en todos los temas, ajustados a fondo claro u oscuro)
SEMANTICOS_CLARO = {"alta": "#B5302A", "media": "#8A5100", "baja": "#2F7418", "ok": "#0F766E"}
SEMANTICOS_OSCURO = {"alta": "#FF8A82", "media": "#F0B429", "baja": "#8BDB6F", "ok": "#4FD1C5"}

BASES_PALETAS = {
    "Océano": dict(
        oscuro=False, bg="#E6EFF3", surface="#FFFFFF", text="#10303D",
        muted="#4F6977", accent="#077089", on_accent="#FFFFFF",
    ),
    "Índigo": dict(
        oscuro=False, bg="#ECEDF7", surface="#FFFFFF", text="#1E2140",
        muted="#626787", accent="#4B4FD6", on_accent="#FFFFFF",
    ),
    "Ciruela": dict(
        oscuro=False, bg="#F4ECF0", surface="#FFFFFF", text="#33202B",
        muted="#765C6C", accent="#A33A6F", on_accent="#FFFFFF",
    ),
    "Grafito": dict(
        oscuro=True, bg="#141518", surface="#1E2024", text="#ECEDEF",
        muted="#9A9EA8", accent="#A78BFA", on_accent="#1A1033",
    ),
    "Medianoche": dict(
        oscuro=True, bg="#0B1522", surface="#122033", text="#E3EEF8",
        muted="#8DA3B8", accent="#38BDF8", on_accent="#04202F",
    ),
}


def construir_paleta(base):
    p = dict(base)
    oscuro = base["oscuro"]
    p.update(SEMANTICOS_OSCURO if oscuro else SEMANTICOS_CLARO)

    s, bg, tx = p["surface"], p["bg"], p["text"]
    p["field"] = mezclar(s, bg, 0.55)          # fondo de campos de texto
    p["soft"] = mezclar(s, tx, 0.06)           # hover neutro / botón deshabilitado
    p["chip"] = mezclar(s, tx, 0.11)           # chips neutros (categoría)
    p["border"] = mezclar(s, tx, 0.16)
    p["scroll"] = mezclar(s, tx, 0.22)
    p["ring"] = mezclar(s, tx, 0.40)           # aro de los círculos de selección
    p["done_fg"] = mezclar(s, p["muted"], 0.75)  # texto de tareas completadas
    p["accent_hover"] = mezclar(p["accent"], "#FFFFFF" if oscuro else "#000000", 0.16)

    tinte = 0.16 if oscuro else 0.10
    for clave in ("accent", "alta", "media", "baja", "ok"):
        p[clave + "_soft"] = mezclar(s, p[clave], tinte)
    for clave in ("alta", "ok"):
        p[clave + "_hover"] = mezclar(s, p[clave], tinte * 1.9)
    return p


PALETAS = {nombre: construir_paleta(base) for nombre, base in BASES_PALETAS.items()}


# ---------------------------------------------------------------------------
# PARSEO Y PUENTE CON LA DLL
# ---------------------------------------------------------------------------

def parsear_detalles(detalles_raw: str):
    """
    Parsea la cadena de mostrarDetalles() definida en Tareas.h:
      - [Academica] TITULO | Materia: X | Entrega: DD/MM/AAAA | Prioridad: ... | Estado: ...
      - [Hogar] TITULO | Actividad: X | Responsable: Y | Prioridad: ... | Estado: ...
      - [Salud] TITULO | Rutina: X | Duracion: Y hrs | Prioridad: ... | Estado: ...
      - [Pago] TITULO | Monto: $X | Banco: Y (Z) | Limite: DD/MM/AAAA | Prioridad: ... | Estado: ...
    Retorna: (categoria, titulo, info_especifica, fecha_o_duracion)
    La info específica trae un dato por línea (se muestra en varias líneas dentro de la celda).
    """
    texto = (detalles_raw or "").strip()
    categoria = "General"
    titulo = texto
    info_esp = "—"
    fecha_dur = "—"

    m_cat = re.match(r"^\[([^\]]+)\]\s*(.*)$", texto)
    if m_cat:
        categoria = m_cat.group(1).strip()
        categoria = {"Academica": "Académica"}.get(categoria, categoria)
        resto = m_cat.group(2).strip()
    else:
        resto = texto

    partes = [p.strip() for p in resto.split("|") if p.strip()]
    if not partes:
        return categoria, titulo, info_esp, fecha_dur

    titulo = partes[0]
    extras = []

    for seg in partes[1:]:
        low = seg.lower()
        if low.startswith("prioridad:") or low.startswith("estado:"):
            continue
        if low.startswith(("entrega:", "limite:", "límite:", "duracion:", "duración:")):
            fecha_dur = seg.split(":", 1)[1].strip() if ":" in seg else seg
        else:
            extras.append(seg)

    if extras:
        info_esp = "\n".join(extras)

    return categoria, titulo, info_esp, fecha_dur


def leer_descripciones():
    """
    {id: descripción}. La DLL no incluye la descripción en la lista que devuelve, así que se lee
    de tareas.txt (el archivo donde el motor guarda las tareas). Busca junto al script y en la
    carpeta de trabajo actual, y usa el más reciente.
    """
    base = os.path.dirname(os.path.abspath(__file__))
    candidatos = [os.path.join(os.getcwd(), "tareas.txt"), os.path.join(base, "tareas.txt")]
    existentes = [c for c in candidatos if os.path.exists(c)]
    if not existentes:
        return {}
    descripciones = {}
    try:
        with open(max(existentes, key=os.path.getmtime), encoding="utf-8", errors="replace") as archivo:
            for linea in archivo:
                partes = linea.rstrip("\r\n").split("|")
                # Formato: TIPO|id|titulo|descripcion|estado|prioridad|...
                if len(partes) >= 4 and partes[1].strip().isdigit() and partes[3].strip():
                    descripciones[int(partes[1])] = partes[3].strip()
    except OSError:
        return {}
    return descripciones


class MotorTareasBridge:
    def __init__(self, dll_path: str):
        if not os.path.exists(dll_path):
            raise FileNotFoundError(f"No se encontró '{dll_path}'. Colócala junto a este script o ajusta la ruta.")

        self.lib = ctypes.CDLL(dll_path)
        self._configurar_firmas()
        self.lib.iniciarGestor()

    def _configurar_firmas(self):
        self.lib.iniciarGestor.argtypes = []
        self.lib.iniciarGestor.restype = None

        self.lib.crearTareaAcademica.argtypes = [
            ctypes.c_char_p, ctypes.c_char_p, ctypes.c_char_p,
            ctypes.c_char_p, ctypes.c_int, ctypes.c_int, ctypes.c_int
        ]
        self.lib.crearTareaAcademica.restype = ctypes.c_char_p

        self.lib.crearTareaCotidiana.argtypes = [
            ctypes.c_char_p, ctypes.c_char_p, ctypes.c_char_p,
            ctypes.c_char_p, ctypes.c_char_p
        ]
        self.lib.crearTareaCotidiana.restype = ctypes.c_char_p

        self.lib.crearTareaSalud.argtypes = [
            ctypes.c_char_p, ctypes.c_char_p, ctypes.c_char_p,
            ctypes.c_char_p, ctypes.c_float
        ]
        self.lib.crearTareaSalud.restype = ctypes.c_char_p

        self.lib.crearTareaPago.argtypes = [
            ctypes.c_char_p, ctypes.c_char_p, ctypes.c_char_p,
            ctypes.c_float, ctypes.c_char_p, ctypes.c_char_p,
            ctypes.c_int, ctypes.c_int, ctypes.c_int
        ]
        self.lib.crearTareaPago.restype = ctypes.c_char_p

        self.lib.obtenerTareas.argtypes = []
        self.lib.obtenerTareas.restype = ctypes.c_char_p

        self.lib.filtrarPorPrioridad.argtypes = [ctypes.c_char_p]
        self.lib.filtrarPorPrioridad.restype = ctypes.c_char_p

        self.lib.completarTarea.argtypes = [ctypes.c_int]
        self.lib.completarTarea.restype = ctypes.c_int

        self.lib.eliminarTarea.argtypes = [ctypes.c_int]
        self.lib.eliminarTarea.restype = ctypes.c_int

    @staticmethod
    def _a_bytes(texto: str) -> bytes:
        return texto.encode("utf-8")

    @staticmethod
    def _a_str(ptr_bytes) -> str:
        if not ptr_bytes:
            return ""
        return ptr_bytes.decode("utf-8", errors="replace")

    def crear_academica(self, titulo, desc, prioridad, materia, dia, mes, anio) -> str:
        res = self.lib.crearTareaAcademica(
            self._a_bytes(titulo), self._a_bytes(desc), self._a_bytes(prioridad),
            self._a_bytes(materia), int(dia), int(mes), int(anio)
        )
        return self._a_str(res)

    def crear_cotidiana(self, titulo, desc, prioridad, actividad, responsable) -> str:
        res = self.lib.crearTareaCotidiana(
            self._a_bytes(titulo), self._a_bytes(desc), self._a_bytes(prioridad),
            self._a_bytes(actividad), self._a_bytes(responsable)
        )
        return self._a_str(res)

    def crear_salud(self, titulo, desc, prioridad, ejercicio, horas) -> str:
        res = self.lib.crearTareaSalud(
            self._a_bytes(titulo), self._a_bytes(desc), self._a_bytes(prioridad),
            self._a_bytes(ejercicio), float(horas)
        )
        return self._a_str(res)

    def crear_pago(self, titulo, desc, prioridad, cantidad, banco, tramite, dia, mes, anio) -> str:
        res = self.lib.crearTareaPago(
            self._a_bytes(titulo), self._a_bytes(desc), self._a_bytes(prioridad),
            float(cantidad), self._a_bytes(banco), self._a_bytes(tramite),
            int(dia), int(mes), int(anio)
        )
        return self._a_str(res)

    def obtener_o_filtrar(self, prioridad: str = "Todas"):
        if not prioridad or prioridad.lower() == "todas":
            raw = self._a_str(self.lib.obtenerTareas())
        else:
            raw = self._a_str(self.lib.filtrarPorPrioridad(self._a_bytes(prioridad)))

        tareas = []
        for linea in raw.splitlines():
            if not linea.strip():
                continue
            partes = linea.split("|")
            if len(partes) >= 4:
                id_val = partes[0].strip()
                prioridad_val = partes[-1].strip()
                estado_val = partes[-2].strip()
                detalles_val = "|".join(partes[1:-2]).strip()
                tareas.append((id_val, detalles_val, estado_val, prioridad_val))
        return tareas

    def completar(self, tarea_id: int) -> bool:
        return self.lib.completarTarea(int(tarea_id)) == 1

    def eliminar(self, tarea_id: int) -> bool:
        return self.lib.eliminarTarea(int(tarea_id)) == 1


# ---------------------------------------------------------------------------
# UTILIDADES DE DIBUJO
# ---------------------------------------------------------------------------

_FUENTES_MEDIDA = {}


def medir(fuente, texto):
    """Ancho en píxeles que ocupa 'texto' con la fuente dada (tupla de Tk)."""
    f = _FUENTES_MEDIDA.get(fuente)
    if f is None:
        f = _FUENTES_MEDIDA[fuente] = tkfont.Font(font=fuente)
    return f.measure(texto)


def puntos_redondeados(x1, y1, x2, y2, r):
    """Puntos de un rectángulo con esquinas redondeadas (para create_polygon con smooth=True)."""
    r = max(1, min(r, (x2 - x1) / 2, (y2 - y1) / 2))
    return [
        x1 + r, y1, x1 + r, y1, x2 - r, y1, x2 - r, y1,
        x2, y1, x2, y1 + r, x2, y1 + r, x2, y2 - r, x2, y2 - r,
        x2, y2, x2 - r, y2, x2 - r, y2, x1 + r, y2, x1 + r, y2,
        x1, y2, x1, y2 - r, x1, y2 - r, x1, y1 + r, x1, y1 + r,
        x1, y1,
    ]


def tamano_real(widget):
    """Ancho y alto actuales del widget (o el solicitado si todavía no se dibuja)."""
    w, h = widget.winfo_width(), widget.winfo_height()
    if w <= 1:
        w = widget.winfo_reqwidth()
    if h <= 1:
        h = widget.winfo_reqheight()
    return w, h


def calcular_columnas(disponible, orden, fijos, flexibles):
    """
    Reparte el ancho disponible entre las columnas de una tabla.
      orden:     claves de las columnas, de izquierda a derecha.
      fijos:     {clave: ancho} columnas que miden lo que ocupa su contenido.
      flexibles: {clave: (minimo, deseado)} columnas que absorben el espacio sobrante.
    Si sobra espacio, las flexibles crecen en proporción a lo que necesitan; si falta,
    se encogen (nunca por debajo de su mínimo) y el texto pasa a varias líneas.
    """
    anchos = dict(fijos)
    libre = disponible - sum(fijos.values())
    suma_min = sum(m for m, _ in flexibles.values())
    suma_des = sum(d for _, d in flexibles.values())

    if libre >= suma_des:
        extra = libre - suma_des
        for k, (_m, d) in flexibles.items():
            anchos[k] = d + extra * d / suma_des
    elif libre > suma_min:
        t = (libre - suma_min) / max(1, suma_des - suma_min)
        for k, (m, d) in flexibles.items():
            anchos[k] = m + (d - m) * t
    else:
        for k, (m, _d) in flexibles.items():
            anchos[k] = m
    return {k: anchos[k] for k in orden}


# ---------------------------------------------------------------------------
# WIDGETS PERSONALIZADOS
# Todos leen los colores del diccionario de paleta compartido (self.p), por lo que
# cambiar de tema solo requiere llamar a aplicar_tema().
# ---------------------------------------------------------------------------

class Tarjeta(tk.Canvas):
    """Contenedor con esquinas redondeadas. Los widgets hijos van dentro de .inner"""

    def __init__(self, parent, paleta, bg_key="bg", fill_key="surface", radio=18, pad=16):
        super().__init__(parent, width=px(10), height=px(10), highlightthickness=0, bd=0)
        self.p = paleta
        self.bg_key = bg_key
        self.fill_key = fill_key
        self.radio = px(radio)
        self.pad = px(pad)

        self.inner = tk.Frame(self)
        self._win = self.create_window(0, 0, window=self.inner, anchor="nw")
        self.bind("<Configure>", lambda _e: self._redibujar())
        self.inner.bind("<Configure>", self._al_cambiar_inner)
        self.aplicar_tema()

    def aplicar_tema(self):
        self.configure(bg=self.p[self.bg_key])
        self.inner.configure(bg=self.p[self.fill_key])
        self._redibujar()

    def _al_cambiar_inner(self, _e=None):
        self.configure(
            width=self.inner.winfo_reqwidth() + self.pad * 2,
            height=self.inner.winfo_reqheight() + self.pad * 2,
        )

    def _redibujar(self):
        w = max(self.winfo_width(), self.inner.winfo_reqwidth() + self.pad * 2)
        h = max(self.winfo_height(), self.inner.winfo_reqheight() + self.pad * 2)
        if w < 10 or h < 10:
            return
        self.delete("forma")
        self.create_polygon(
            puntos_redondeados(1, 1, w - 1, h - 1, self.radio),
            smooth=True, splinesteps=16,
            fill=self.p[self.fill_key], outline=self.p["border"], width=1, tags="forma",
        )
        self.tag_lower("forma")
        self.coords(self._win, self.pad, self.pad)
        self.itemconfigure(self._win, width=max(1, w - self.pad * 2), height=max(1, h - self.pad * 2))


class CampoTexto(tk.Canvas):
    """Campo de texto con borde redondeado, resaltado al enfocar y texto de sugerencia."""

    def __init__(self, parent, paleta, fuente, bg_key="surface", justify=tk.LEFT,
                 valor="", sugerencia="", radio=10, alto=34, ancho=None):
        super().__init__(parent, width=px(ancho or 10), height=px(alto), highlightthickness=0, bd=0)
        self.p = paleta
        self.bg_key = bg_key
        self.radio = px(radio)
        self.sugerencia = sugerencia
        self._foco = False
        self._sug_activa = False

        self.entry = tk.Entry(self, font=fuente, justify=justify, relief="flat", bd=0, highlightthickness=0)
        if valor:
            self.entry.insert(0, valor)
        self._win = self.create_window(0, 0, window=self.entry, anchor="w")

        self.entry.bind("<FocusIn>", self._al_enfocar)
        self.entry.bind("<FocusOut>", self._al_desenfocar)
        self.bind("<Configure>", lambda _e: self._redibujar())
        self.bind("<Button-1>", lambda _e: self.entry.focus_set())

        self._mostrar_sugerencia()
        self.aplicar_tema()

    def aplicar_tema(self):
        self.configure(bg=self.p[self.bg_key])
        self._pintar_entry()
        self._redibujar()

    def _pintar_entry(self):
        self.entry.configure(
            bg=self.p["field"],
            fg=self.p["muted"] if self._sug_activa else self.p["text"],
            insertbackground=self.p["accent"],
            selectbackground=self.p["accent"],
            selectforeground=self.p["on_accent"],
        )

    def _mostrar_sugerencia(self):
        if self.sugerencia and not self._sug_activa and not self.entry.get():
            self.entry.insert(0, self.sugerencia)
            self._sug_activa = True

    def _al_enfocar(self, _e=None):
        self._foco = True
        if self._sug_activa:
            self.entry.delete(0, tk.END)
            self._sug_activa = False
        self._pintar_entry()
        self._redibujar()

    def _al_desenfocar(self, _e=None):
        self._foco = False
        self._mostrar_sugerencia()
        self._pintar_entry()
        self._redibujar()

    def _redibujar(self):
        w, h = tamano_real(self)
        self.delete("caja")
        borde = self.p["accent"] if self._foco else self.p["border"]
        grosor = max(2, px(2)) if self._foco else 1
        self.create_polygon(
            puntos_redondeados(1, 1, w - 1, h - 1, self.radio),
            smooth=True, splinesteps=16,
            fill=self.p["field"], outline=borde, width=grosor, tags="caja",
        )
        self.tag_lower("caja")
        pad_x = px(11)
        self.coords(self._win, pad_x, h / 2)
        self.itemconfigure(self._win, width=max(10, w - pad_x * 2))

    # --- API simple ---
    def get(self) -> str:
        return "" if self._sug_activa else self.entry.get()

    def limpiar(self):
        self._sug_activa = False
        self.entry.delete(0, tk.END)
        if not self._foco:
            self._mostrar_sugerencia()
        self._pintar_entry()


ESTILOS_BOTON = {
    # estilo: (color de fondo, color en hover, color de texto)
    "primario": ("accent", "accent_hover", "on_accent"),
    "suave": ("soft", "border", "text"),
    "ok": ("ok_soft", "ok_hover", "ok"),
    "peligro": ("alta_soft", "alta_hover", "alta"),
}


class Boton(tk.Canvas):
    """Botón de acción redondeado. Su ancho se ajusta al texto y puede deshabilitarse."""

    def __init__(self, parent, paleta, texto, comando, estilo="suave", fuente=None,
                 bg_key="surface", alto=38, radio=10, padx=22):
        super().__init__(parent, width=medir(fuente, texto) + px(padx) * 2, height=px(alto),
                         highlightthickness=0, bd=0, cursor="hand2")
        self.p = paleta
        self.texto = texto
        self.comando = comando
        self.estilo = estilo
        self.fuente = fuente
        self.bg_key = bg_key
        self.radio = px(radio)
        self._hover = False
        self._activo = True

        self.bind("<Enter>", lambda _e: self._set_hover(True))
        self.bind("<Leave>", lambda _e: self._set_hover(False))
        self.bind("<Button-1>", self._al_clic)
        self.bind("<Configure>", lambda _e: self._redibujar())
        self.aplicar_tema()

    def aplicar_tema(self):
        self.configure(bg=self.p[self.bg_key])
        self._redibujar()

    def set_activo(self, activo):
        self._activo = bool(activo)
        if not self._activo:
            self._hover = False
        self.configure(cursor="hand2" if self._activo else "arrow")
        self._redibujar()

    def _set_hover(self, valor):
        self._hover = valor and self._activo
        self._redibujar()

    def _al_clic(self, _e=None):
        if self._activo and callable(self.comando):
            self.comando()

    def _redibujar(self):
        w, h = tamano_real(self)
        self.delete("all")
        k_fondo, k_hover, k_texto = ESTILOS_BOTON[self.estilo]
        if self._activo:
            fondo = self.p[k_hover] if self._hover else self.p[k_fondo]
            texto = self.p[k_texto]
        else:
            fondo, texto = self.p["soft"], self.p["done_fg"]
        self.create_polygon(
            puntos_redondeados(0, 0, w, h, self.radio),
            smooth=True, splinesteps=16, fill=fondo, outline="",
        )
        self.create_text(w / 2, h / 2, text=self.texto, fill=texto, font=self.fuente)


class BotonOpcion(tk.Canvas):
    """
    Botón de selección (reemplaza a las listas desplegables). Muestra cuál valor de la
    variable está activo. 'color' es la clave de la paleta con la que se resalta
    ('accent', 'alta', 'media' o 'baja'); 'punto' dibuja un puntito de ese color.
    'fuente' debe ser una tupla (familia, tamaño); la versión en negrita se deriva sola.
    """

    def __init__(self, parent, paleta, texto, valor, variable, fuente, color="accent",
                 bg_key="surface", punto=False, alto=34, radio=10, padx=14):
        self.fuente = fuente
        self.fuente_b = fuente + ("bold",)
        ancho = medir(self.fuente_b, texto) + px(padx) * 2 + (px(16) if punto else 0)
        super().__init__(parent, width=ancho, height=px(alto), highlightthickness=0, bd=0, cursor="hand2")
        self.p = paleta
        self.texto = texto
        self.valor = valor
        self.variable = variable
        self.color = color
        self.bg_key = bg_key
        self.punto = punto
        self.radio = px(radio)
        self._hover = False

        self.bind("<Enter>", lambda _e: self._set_hover(True))
        self.bind("<Leave>", lambda _e: self._set_hover(False))
        self.bind("<Button-1>", lambda _e: self.variable.set(self.valor))
        self.bind("<Configure>", lambda _e: self._redibujar())
        self.variable.trace_add("write", lambda *_a: self._redibujar())
        self.aplicar_tema()

    def aplicar_tema(self):
        self.configure(bg=self.p[self.bg_key])
        self._redibujar()

    def _set_hover(self, valor):
        self._hover = valor
        self._redibujar()

    def _redibujar(self):
        w, h = tamano_real(self)
        self.delete("all")
        color = self.p[self.color]
        if self.variable.get() == self.valor:
            fondo, borde, grosor = self.p[self.color + "_soft"], color, max(2, px(2))
            texto, fuente = color, self.fuente_b
        else:
            fondo = self.p["soft"] if self._hover else self.p["field"]
            borde, grosor = self.p["border"], 1
            texto, fuente = self.p["text"], self.fuente
        self.create_polygon(
            puntos_redondeados(1, 1, w - 1, h - 1, self.radio),
            smooth=True, splinesteps=16, fill=fondo, outline=borde, width=grosor,
        )

        ancho_texto = medir(fuente, self.texto)
        d, hueco = px(8), px(8)
        total = ancho_texto + ((d + hueco) if self.punto else 0)
        x = (w - total) / 2
        if self.punto:
            self.create_oval(x, h / 2 - d / 2, x + d, h / 2 + d / 2, fill=color, outline="")
            x += d + hueco
        self.create_text(x, h / 2, text=self.texto, fill=texto, font=fuente, anchor="w")


class BarraDesplazamiento(tk.Canvas):
    """Barra de desplazamiento vertical fina; solo se dibuja cuando hay algo que desplazar."""

    def __init__(self, parent, paleta, comando, bg_key="surface", ancho=8):
        super().__init__(parent, width=px(ancho + 4), height=px(10), highlightthickness=0, bd=0)
        self.p = paleta
        self.bg_key = bg_key
        self.comando = comando
        self.lo, self.hi = 0.0, 1.0
        self._offset = None

        self.bind("<Configure>", lambda _e: self._redibujar())
        self.bind("<ButtonPress-1>", self._al_presionar)
        self.bind("<B1-Motion>", self._al_arrastrar)
        self.bind("<ButtonRelease-1>", lambda _e: self._soltar())
        self.aplicar_tema()

    def aplicar_tema(self):
        self.configure(bg=self.p[self.bg_key])
        self._redibujar()

    def set(self, lo, hi):
        self.lo, self.hi = float(lo), float(hi)
        self._redibujar()

    def _geometria(self):
        h = max(1, self.winfo_height())
        visible = self.hi - self.lo
        alto = min(h, max(visible * h, px(28)))
        recorrido = max(1.0, h - alto)
        libre = max(1e-6, 1.0 - visible)
        y1 = (self.lo / libre) * recorrido
        return alto, recorrido, libre, y1

    def _redibujar(self):
        self.delete("all")
        if self.lo <= 0.0 and self.hi >= 1.0:
            return
        w = max(self.winfo_width(), px(8))
        alto, _rec, _libre, y1 = self._geometria()
        self.create_polygon(
            puntos_redondeados(px(2), y1, w - px(2), y1 + alto, (w - px(4)) / 2),
            smooth=True, splinesteps=12, fill=self.p["scroll"], outline="",
        )

    def _al_presionar(self, e):
        alto, _rec, _libre, y1 = self._geometria()
        self._offset = (e.y - y1) if y1 <= e.y <= y1 + alto else alto / 2
        self._mover(e.y)

    def _al_arrastrar(self, e):
        if self._offset is not None:
            self._mover(e.y)

    def _soltar(self):
        self._offset = None

    def _mover(self, y):
        _alto, recorrido, libre, _y1 = self._geometria()
        fraccion = min(1.0, max(0.0, (y - self._offset) / recorrido))
        self.comando("moveto", fraccion * libre)


class ZonaDesplazable(tk.Frame):
    """Contenedor con desplazamiento vertical (para el formulario en pantallas pequeñas)."""

    def __init__(self, parent, paleta, bg_key="surface"):
        super().__init__(parent)
        self.p = paleta
        self.bg_key = bg_key
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        self.lienzo = tk.Canvas(self, width=px(10), height=px(10), highlightthickness=0, bd=0,
                                yscrollincrement=px(20))
        self.lienzo.grid(row=0, column=0, sticky="nsew")
        self.barra = BarraDesplazamiento(self, paleta, self.lienzo.yview, bg_key=bg_key)
        self.barra.grid(row=0, column=1, sticky="ns")
        self.lienzo.configure(yscrollcommand=self.barra.set)

        self.contenido = tk.Frame(self.lienzo)
        self._win = self.lienzo.create_window(0, 0, window=self.contenido, anchor="nw")
        self.contenido.bind("<Configure>", self._al_cambiar_contenido)
        self.lienzo.bind("<Configure>", self._al_cambiar_lienzo)
        self.aplicar_tema()

    def aplicar_tema(self):
        self.configure(bg=self.p[self.bg_key])
        self.lienzo.configure(bg=self.p[self.bg_key])
        self.contenido.configure(bg=self.p[self.bg_key])
        self.barra.aplicar_tema()

    def _al_cambiar_contenido(self, _e=None):
        self.lienzo.configure(scrollregion=self.lienzo.bbox("all"))

    def _al_cambiar_lienzo(self, e):
        self.lienzo.itemconfigure(self._win, width=e.width)

    def desplazar(self, unidades):
        self.lienzo.yview_scroll(unidades, "units")


class ListaTareas(tk.Frame):
    """
    Lista de tareas dibujada sobre Canvas. A diferencia de un Treeview, calcula el ancho de
    cada columna según lo que contiene (chips de prioridad, fechas, títulos largos...), reparte
    el espacio sobrante entre Título y Detalle, y hace saltar de línea el texto que no cabe.
    El círculo de la izquierda marca una o varias tareas; el del encabezado marca todas.
    """

    ENCABEZADOS = (
        ("sel", ""),
        ("id", "#"),
        ("categoria", "Categoría"),
        ("titulo", "Título"),
        ("info", "Detalle"),
        ("fecha", "Fecha / duración"),
        ("prioridad", "Prioridad"),
        ("estado", "Estado"),
    )
    # (mínimo, máximo deseado) en píxeles de diseño para las columnas que se estiran
    LIMITES = {"titulo": (110, 460), "info": (130, 520)}

    def __init__(self, parent, paleta, fuentes, al_seleccionar=None):
        super().__init__(parent)
        self.p = paleta
        self.f = fuentes
        self.al_seleccionar = al_seleccionar   # se llama con la lista de tareas marcadas
        self.pad = px(10)       # espacio interno de cada celda
        self.margen = px(6)     # margen lateral de la lista
        self.tareas = []
        self.mensaje_vacio = ("", "")
        self.sel_ids = set()
        self._ultimo = None     # última tarea tocada (para moverse con el teclado)
        self._xs, self._anchos = {}, {}
        self._hover = None
        self._filas = []
        self._alto_total = 0
        self._pendiente = None

        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        self.cab = tk.Canvas(self, width=px(10), height=px(36), highlightthickness=0, bd=0)
        self.cab.grid(row=0, column=0, sticky="ew")
        self.cuerpo = tk.Canvas(self, width=px(10), height=px(10), highlightthickness=0, bd=0,
                                yscrollincrement=px(20), takefocus=1)
        self.cuerpo.grid(row=1, column=0, sticky="nsew")

        self.barra = BarraDesplazamiento(self, paleta, self.cuerpo.yview)
        self.barra.grid(row=1, column=1, sticky="ns")
        self.relleno = tk.Frame(self, width=px(12))   # reserva el hueco de la barra bajo el encabezado
        self.relleno.grid(row=0, column=1, sticky="ns")
        self.cuerpo.configure(yscrollcommand=self.barra.set)

        self.cab.bind("<Button-1>", self._al_clic_cabecera)
        self.cuerpo.bind("<Configure>", self._al_redimensionar)
        self.cuerpo.bind("<Motion>", self._al_mover_mouse)
        self.cuerpo.bind("<Leave>", self._al_salir_mouse)
        self.cuerpo.bind("<Button-1>", self._al_clic)
        self.cuerpo.bind("<Up>", lambda _e: self._mover_seleccion(-1))
        self.cuerpo.bind("<Down>", lambda _e: self._mover_seleccion(1))
        self.aplicar_tema()

    # --- API pública ---
    def aplicar_tema(self):
        self.configure(bg=self.p["surface"])
        self.relleno.configure(bg=self.p["surface"])
        self.barra.aplicar_tema()
        self._dibujar()

    def cargar(self, tareas, mensaje_vacio=("No hay tareas", "")):
        self.tareas = tareas
        self.mensaje_vacio = mensaje_vacio
        self.sel_ids &= {t["id"] for t in tareas}     # descarta marcas de tareas que ya no están
        if self._ultimo not in self.sel_ids:
            self._ultimo = None
        self._dibujar()
        self._notificar()

    def tareas_seleccionadas(self):
        return [t for t in self.tareas if t["id"] in self.sel_ids]

    def desplazar(self, unidades):
        self.cuerpo.yview_scroll(unidades, "units")

    # --- cálculo de columnas ---
    def _columnas(self, ancho):
        f, pad = self.f, self.pad
        claves = [k for k, _ in self.ENCABEZADOS]
        cab = {k: medir(f["cabecera"], t) for k, t in self.ENCABEZADOS}
        mx = dict.fromkeys(claves, 0)
        chip_pad = px(10)

        for t in self.tareas:
            mx["id"] = max(mx["id"], medir(f["tabla"], str(t["id"])))
            mx["categoria"] = max(mx["categoria"], medir(f["chip"], t["categoria"]) + chip_pad * 2)
            mx["fecha"] = max(mx["fecha"], medir(f["tabla"], t["fecha"]))
            mx["prioridad"] = max(mx["prioridad"], medir(f["chip"], t["prioridad"]) + chip_pad * 2 + px(14))
            mx["estado"] = max(mx["estado"], medir(f["chip"], t["estado"]) + chip_pad * 2 + px(14))
            mx["titulo"] = max(mx["titulo"], medir(f["tabla_b"], t["titulo"]))
            mx["info"] = max(mx["info"], max(medir(f["tabla"], ln) for ln in t["info"].split("\n")))

        fijos = {"sel": px(40)}
        for k in ("id", "categoria", "fecha", "prioridad", "estado"):
            relleno = px(8) if k == "id" else pad
            fijos[k] = max(cab[k], mx[k]) + relleno * 2

        flexibles = {}
        for k in ("titulo", "info"):
            minimo, maximo = px(self.LIMITES[k][0]), px(self.LIMITES[k][1])
            deseado = min(maximo, max(cab[k], mx[k]) + pad * 2)
            flexibles[k] = (minimo, max(minimo, deseado))

        anchos = calcular_columnas(ancho - self.margen * 2, claves, fijos, flexibles)
        xs, x = {}, self.margen
        for k in claves:
            xs[k] = x
            x += anchos[k]
        return xs, anchos

    # --- dibujo ---
    def _dibujar(self):
        self._pendiente = None
        c, p = self.cuerpo, self.p
        fraccion = c.yview()[0] if self._filas else 0.0
        c.delete("all")
        self._filas = []
        c.configure(bg=p["surface"])

        ancho = max(c.winfo_width(), px(300))
        alto_vista = max(c.winfo_height(), px(100))
        xs, anchos = self._columnas(ancho)
        self._xs, self._anchos = xs, anchos
        self._dibujar_cabecera(ancho, xs, anchos)

        if not self.tareas:
            titulo, detalle = self.mensaje_vacio
            c.create_text(ancho / 2, alto_vista * 0.40, text=titulo, font=self.f["seccion"], fill=p["text"])
            c.create_text(ancho / 2, alto_vista * 0.40 + px(26), text=detalle, font=self.f["sub"], fill=p["muted"])
            self._alto_total = alto_vista
            c.configure(scrollregion=(0, 0, ancho, alto_vista))
            return

        y = 0
        for t in self.tareas:
            y = self._dibujar_fila(t, y, ancho, xs, anchos)
        self._alto_total = max(y, alto_vista)
        c.configure(scrollregion=(0, 0, ancho, self._alto_total))
        c.yview_moveto(fraccion)

    def _circulo(self, canvas, cx, cy, estado):
        """Círculo de selección. estado: 'no' (vacío), 'si' (con palomita) o 'parcial' (con raya)."""
        p, r = self.p, px(9)
        if estado == "no":
            canvas.create_oval(cx - r, cy - r, cx + r, cy + r, outline=p["ring"], width=max(2, px(2)))
            return
        canvas.create_oval(cx - r, cy - r, cx + r, cy + r, fill=p["accent"], outline="")
        ancho_linea = max(2, px(2))
        if estado == "si":
            canvas.create_line(cx - r * 0.45, cy + r * 0.02, cx - r * 0.10, cy + r * 0.40, cx + r * 0.50, cy - r * 0.35,
                               fill=p["on_accent"], width=ancho_linea, capstyle=tk.ROUND, joinstyle=tk.ROUND)
        else:
            canvas.create_line(cx - r * 0.42, cy, cx + r * 0.42, cy,
                               fill=p["on_accent"], width=ancho_linea, capstyle=tk.ROUND)

    def _dibujar_cabecera(self, ancho, xs, anchos):
        h, p = self.cab, self.p
        h.delete("all")
        h.configure(bg=p["surface"])
        alto = int(h.cget("height"))
        for clave, texto in self.ENCABEZADOS:
            if clave == "sel":
                marcadas = len(self.sel_ids)
                estado = "no" if not marcadas else ("si" if marcadas >= len(self.tareas) else "parcial")
                self._circulo(h, xs[clave] + anchos[clave] / 2, alto / 2, estado)
            elif clave == "id":
                h.create_text(xs[clave] + anchos[clave] / 2, alto / 2, text=texto,
                              font=self.f["cabecera"], fill=p["muted"])
            else:
                h.create_text(xs[clave] + self.pad, alto / 2, anchor="w", text=texto,
                              font=self.f["cabecera"], fill=p["muted"])
        h.create_line(self.margen, alto - 1, ancho - self.margen, alto - 1, fill=p["border"])

    def _chip(self, x, yc, texto, fondo, color, punto=None):
        c, f = self.cuerpo, self.f
        alto, pad = px(24), px(10)
        ancho = medir(f["chip"], texto) + pad * 2 + (px(14) if punto else 0)
        c.create_polygon(
            puntos_redondeados(x, yc - alto / 2, x + ancho, yc + alto / 2, alto / 2),
            smooth=True, splinesteps=16, fill=fondo, outline="",
        )
        tx = x + pad
        if punto:
            d = px(8)
            c.create_oval(tx, yc - d / 2, tx + d, yc + d / 2, fill=punto, outline="")
            tx += px(14)
        c.create_text(tx, yc, anchor="w", text=texto, font=f["chip"], fill=color)

    def _dibujar_fila(self, t, y0, ancho, xs, anchos):
        c, p, f, pad = self.cuerpo, self.p, self.f, self.pad
        hecha = t["estado"].lower() == "completada"
        color_txt = p["done_fg"] if hecha else p["text"]
        color_sec = p["done_fg"] if hecha else p["muted"]

        fondo = c.create_polygon(0, 0, 1, 1, 2, 2, smooth=True, fill=p["surface"], outline="")

        ancho_tit = max(px(20), int(anchos["titulo"] - pad * 2))
        ancho_inf = max(px(20), int(anchos["info"] - pad * 2))
        textos = [
            c.create_text(xs["titulo"] + pad, y0, anchor="nw", width=ancho_tit, text=t["titulo"],
                          font=f["tabla_tachado"] if hecha else f["tabla_b"], fill=color_txt),
            c.create_text(xs["info"] + pad, y0, anchor="nw", width=ancho_inf, text=t["info"],
                          font=f["tabla"], fill=color_sec),
            c.create_text(xs["fecha"] + pad, y0, anchor="nw", text=t["fecha"], font=f["tabla"], fill=color_sec),
            c.create_text(xs["id"] + anchos["id"] / 2, y0, anchor="n", text=str(t["id"]),
                          font=f["tabla"], fill=color_sec),
        ]
        altos = []
        for item in textos:
            bb = c.bbox(item) or (0, 0, 0, 0)
            altos.append(bb[3] - bb[1])

        alto_fila = max(px(48), max(altos) + px(24))
        for item, h_item in zip(textos, altos):
            c.move(item, 0, (alto_fila - h_item) / 2)

        yc = y0 + alto_fila / 2
        # círculo de selección
        self._circulo(c, xs["sel"] + anchos["sel"] / 2, yc, "si" if t["id"] in self.sel_ids else "no")
        # categoría (chip neutro)
        self._chip(xs["categoria"] + pad, yc, t["categoria"], p["chip"], p["done_fg"] if hecha else p["text"])
        # prioridad (chip con el color de su nivel)
        clave = t["prioridad"].lower()
        if clave in ("alta", "media", "baja") and not hecha:
            self._chip(xs["prioridad"] + pad, yc, t["prioridad"], p[clave + "_soft"], p[clave], punto=p[clave])
        elif clave in ("alta", "media", "baja"):
            self._chip(xs["prioridad"] + pad, yc, t["prioridad"], p["chip"], p["done_fg"], punto=p["done_fg"])
        else:
            self._chip(xs["prioridad"] + pad, yc, t["prioridad"], p["chip"], p["text"], punto=p["muted"])
        # estado (chip)
        if hecha:
            self._chip(xs["estado"] + pad, yc, t["estado"], p["ok_soft"], p["ok"], punto=p["ok"])
        else:
            self._chip(xs["estado"] + pad, yc, t["estado"], p["chip"], p["text"], punto=p["muted"])

        # separador y fondo redondeado (para hover / selección)
        c.create_line(self.margen + px(4), y0 + alto_fila - 1, ancho - self.margen - px(4), y0 + alto_fila - 1,
                      fill=p["border"])
        c.coords(fondo, *puntos_redondeados(self.margen, y0 + 2, ancho - self.margen, y0 + alto_fila - 2, px(10)))
        c.tag_lower(fondo)

        self._filas.append({"id": t["id"], "y0": y0, "y1": y0 + alto_fila, "fondo": fondo})
        self._pintar_fondo(len(self._filas) - 1)
        return y0 + alto_fila

    def _pintar_fondo(self, i):
        if i is None or not (0 <= i < len(self._filas)):
            return
        fila = self._filas[i]
        if fila["id"] in self.sel_ids:
            color = self.p["accent_soft"]
        elif i == self._hover:
            color = self.p["soft"]
        else:
            color = self.p["surface"]
        self.cuerpo.itemconfigure(fila["fondo"], fill=color)

    # --- interacción ---
    def _al_redimensionar(self, _e=None):
        if self._pendiente is not None:
            self.after_cancel(self._pendiente)
        self._pendiente = self.after(40, self._dibujar)

    def _fila_en(self, y_lienzo):
        for i, fila in enumerate(self._filas):
            if fila["y0"] <= y_lienzo < fila["y1"]:
                return i
        return None

    def _al_mover_mouse(self, e):
        i = self._fila_en(self.cuerpo.canvasy(e.y))
        if i != self._hover:
            anterior, self._hover = self._hover, i
            self._pintar_fondo(anterior)
            self._pintar_fondo(i)

    def _al_salir_mouse(self, _e=None):
        anterior, self._hover = self._hover, None
        self._pintar_fondo(anterior)

    def _refrescar_seleccion(self):
        self._dibujar()
        self._notificar()

    def _en_columna_sel(self, x):
        inicio = self._xs.get("sel")
        return inicio is not None and inicio <= x < inicio + self._anchos["sel"]

    def _al_clic(self, e):
        """Círculo: marca/desmarca esa tarea (varias a la vez). Resto de la fila: solo esa tarea."""
        self.cuerpo.focus_set()
        i = self._fila_en(self.cuerpo.canvasy(e.y))
        if i is None:
            self.sel_ids.clear()
            self._ultimo = None
        else:
            id_tarea = self._filas[i]["id"]
            if self._en_columna_sel(self.cuerpo.canvasx(e.x)):
                if id_tarea in self.sel_ids:
                    self.sel_ids.discard(id_tarea)
                else:
                    self.sel_ids.add(id_tarea)
            else:
                self.sel_ids = {id_tarea}
            self._ultimo = id_tarea
        self._refrescar_seleccion()

    def _al_clic_cabecera(self, e):
        """El círculo del encabezado marca todas las tareas visibles, o las desmarca si ya lo están."""
        if not self.tareas or not self._en_columna_sel(e.x):
            return
        if len(self.sel_ids) >= len(self.tareas):
            self.sel_ids.clear()
        else:
            self.sel_ids = {t["id"] for t in self.tareas}
        self._ultimo = None
        self._refrescar_seleccion()

    def _mover_seleccion(self, paso):
        if not self._filas:
            return "break"
        actual = next((i for i, fila in enumerate(self._filas) if fila["id"] == self._ultimo), None)
        if actual is None:
            nuevo = 0 if paso > 0 else len(self._filas) - 1
        else:
            nuevo = min(len(self._filas) - 1, max(0, actual + paso))
        self._ultimo = self._filas[nuevo]["id"]
        self.sel_ids = {self._ultimo}
        self._refrescar_seleccion()
        self._asegurar_visible(nuevo)
        return "break"

    def _asegurar_visible(self, i):
        fila = self._filas[i]
        arriba = self.cuerpo.canvasy(0)
        abajo = arriba + self.cuerpo.winfo_height()
        total = max(1, self._alto_total)
        if fila["y0"] < arriba:
            self.cuerpo.yview_moveto(fila["y0"] / total)
        elif fila["y1"] > abajo:
            self.cuerpo.yview_moveto((fila["y1"] - self.cuerpo.winfo_height()) / total)

    def _notificar(self):
        if self.al_seleccionar:
            self.al_seleccionar(self.tareas_seleccionadas())


# ---------------------------------------------------------------------------
# APLICACIÓN
# ---------------------------------------------------------------------------

CATEGORIAS = ("Académica", "Cotidiana", "Salud", "Pago")
PRIORIDADES = ("Alta", "Media", "Baja")


class AdministradorTareasApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Tareas")
        self._ajustar_ventana()

        self.nombre_paleta = "Océano"
        self.palette = dict(PALETAS[self.nombre_paleta])   # se modifica en el lugar al cambiar de tema
        self.root.configure(bg=self.palette["bg"])

        self._tematizados = []     # (widget tk, {opción: clave de paleta})
        self._personalizados = []  # widgets propios con aplicar_tema()
        self._swatches = {}
        self._feedback_clave = "ok"
        self._feedback_job = None
        self._base_contador = ""

        self.var_tipo = tk.StringVar(master=root, value=CATEGORIAS[0])
        self.var_prioridad = tk.StringVar(master=root, value="Media")
        self.var_filtro = tk.StringVar(master=root, value="Todas")

        dll_actual = os.path.join(os.path.dirname(os.path.abspath(__file__)), DLL_FILENAME)
        try:
            self.bridge = MotorTareasBridge(dll_actual)
        except Exception as e:
            messagebox.showerror("Error al cargar DLL", str(e))
            self.bridge = None

        self._configurar_fuentes()
        self._construir_ui()
        self._aplicar_paleta(self.nombre_paleta)

        # La rueda del mouse se despacha según el widget que esté bajo el cursor
        for evento in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.root.bind_all(evento, self._al_rueda)

        self.refrescar_lista()

    # --- ventana y fuentes ---
    def _ajustar_ventana(self):
        sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        ancho = min(px(1340), sw - px(40))
        alto = min(px(790), sh - px(80))
        x = max(0, (sw - ancho) // 2)
        y = max(0, (sh - alto) // 2 - px(20))
        self.root.geometry(f"{ancho}x{alto}+{x}+{y}")
        self.root.minsize(min(px(1240), ancho), min(px(660), alto))

    def _elegir_familia(self) -> str:
        try:
            familias = {f.lower(): f for f in tkfont.families(self.root)}
            for candidata in ("segoe ui variable text", "segoe ui", "sf pro text", "helvetica neue",
                              "inter", "dejavu sans", "arial"):
                if candidata in familias:
                    return familias[candidata]
        except Exception:
            pass
        return "Segoe UI" if os.name == "nt" else "Helvetica"

    def _configurar_fuentes(self):
        fam = self._elegir_familia()
        self.f = {
            "titulo": (fam, 22, "bold"),
            "seccion": (fam, 13, "bold"),
            "sub": (fam, 10),
            "etiqueta": (fam, 9, "bold"),
            "campo": (fam, 10),
            "btn": (fam, 10),
            "btn_b": (fam, 10, "bold"),
            "cabecera": (fam, 9, "bold"),
            "tabla": (fam, 10),
            "tabla_b": (fam, 10, "bold"),
            "tabla_tachado": (fam, 10, "bold", "overstrike"),
            "chip": (fam, 9, "bold"),
        }

    # --- registro de widgets para cambiar de tema ---
    def _reg(self, widget, **claves):
        """Registra un widget de Tk; sus opciones apuntan a claves de la paleta (ej. bg='surface')."""
        self._tematizados.append((widget, claves))
        self._pintar(widget, claves)
        return widget

    def _pintar(self, widget, claves):
        widget.configure(**{opcion: self.palette[clave] for opcion, clave in claves.items()})

    def _cust(self, widget):
        self._personalizados.append(widget)
        return widget

    # --- construcción de la interfaz ---
    def _construir_ui(self):
        main = self._reg(tk.Frame(self.root, padx=px(24), pady=px(18)), bg="bg")
        main.pack(fill=tk.BOTH, expand=True)

        self._construir_cabecera(main)

        content = self._reg(tk.Frame(main), bg="bg")
        content.pack(fill=tk.BOTH, expand=True)
        content.columnconfigure(0, weight=0, minsize=px(350))
        content.columnconfigure(1, weight=1)
        content.rowconfigure(0, weight=1)

        self._construir_formulario(content)
        self._construir_agenda(content)

        # Los campos cambian según la categoría; el filtro recarga la lista
        self.var_tipo.trace_add("write", lambda *_a: self._actualizar_campos_tipo())
        self.var_filtro.trace_add("write", lambda *_a: self.refrescar_lista())
        self._actualizar_campos_tipo()

    def _construir_cabecera(self, main):
        header = self._reg(tk.Frame(main), bg="bg")
        header.pack(fill=tk.X, pady=(0, px(14)))

        izq = self._reg(tk.Frame(header), bg="bg")
        izq.pack(side=tk.LEFT)
        self._reg(tk.Label(izq, text="Tareas", font=self.f["titulo"]), bg="bg", fg="text").pack(anchor=tk.W)
        self.lbl_resumen = self._reg(tk.Label(izq, text="", font=self.f["sub"]), bg="bg", fg="muted")
        self.lbl_resumen.pack(anchor=tk.W)

        der = self._reg(tk.Frame(header), bg="bg")
        der.pack(side=tk.RIGHT, anchor=tk.N)
        fila_tema = self._reg(tk.Frame(der), bg="bg")
        fila_tema.pack(anchor=tk.E)
        self._reg(tk.Label(fila_tema, text="Tema", font=self.f["etiqueta"]), bg="bg", fg="muted").pack(
            side=tk.LEFT, padx=(0, px(6)))
        self.lbl_tema = self._reg(tk.Label(fila_tema, text="", font=self.f["etiqueta"]), bg="bg", fg="text")
        self.lbl_tema.pack(side=tk.LEFT)

        fila_sw = self._reg(tk.Frame(der), bg="bg")
        fila_sw.pack(anchor=tk.E, pady=(px(6), 0))
        d = px(24)
        for nombre in PALETAS:
            c = tk.Canvas(fila_sw, width=d, height=d, highlightthickness=0, bd=0, cursor="hand2")
            c.pack(side=tk.LEFT, padx=px(3))
            c.bind("<Button-1>", lambda _e, n=nombre: self._aplicar_paleta(n))
            self._swatches[nombre] = c

    def _construir_formulario(self, content):
        tarjeta = self._cust(Tarjeta(content, self.palette, bg_key="bg", fill_key="surface", radio=18, pad=16))
        tarjeta.grid(row=0, column=0, sticky="nsew", padx=(0, px(16)))
        form = tarjeta.inner

        self._reg(tk.Label(form, text="Nueva tarea", font=self.f["seccion"], anchor="w"),
                  bg="surface", fg="text").pack(fill=tk.X, pady=(0, px(10)))

        # Se empaquetan primero los elementos de abajo para que siempre queden visibles
        self.btn_guardar = self._cust(Boton(form, self.palette, "Agregar tarea", self._guardar_tarea,
                                            estilo="primario", fuente=self.f["btn_b"], alto=40))
        self.btn_guardar.pack(side=tk.BOTTOM, fill=tk.X, pady=(px(4), 0))

        self.lbl_feedback = self._reg(
            tk.Label(form, text="", font=self.f["sub"], anchor="w", justify=tk.LEFT, wraplength=px(300)),
            bg="surface")
        self.lbl_feedback.pack(side=tk.BOTTOM, fill=tk.X, pady=(px(4), 0))

        self.zona_form = self._cust(ZonaDesplazable(form, self.palette, bg_key="surface"))
        self.zona_form.pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        cont = self.zona_form.contenido

        # Categoría
        self._etiqueta(cont, "Categoría").pack(anchor=tk.W)
        rejilla = self._reg(tk.Frame(cont), bg="surface")
        rejilla.pack(fill=tk.X, pady=(px(3), px(10)))
        rejilla.columnconfigure(0, weight=1, uniform="cat")
        rejilla.columnconfigure(1, weight=1, uniform="cat")
        for i, nombre in enumerate(CATEGORIAS):
            b = self._cust(BotonOpcion(rejilla, self.palette, nombre, nombre, self.var_tipo,
                                       self.f["btn"], color="accent", alto=34))
            b.grid(row=i // 2, column=i % 2, sticky="ew",
                   padx=(0, px(4)) if i % 2 == 0 else (px(4), 0),
                   pady=(0, px(6) if i < 2 else 0))

        self.entry_titulo = self._campo(cont, "Título *", sugerencia="¿Qué hay que hacer?")
        self.entry_desc = self._campo(cont, "Descripción", sugerencia="Opcional")

        # Prioridad
        self._etiqueta(cont, "Prioridad").pack(anchor=tk.W)
        fila_prio = self._reg(tk.Frame(cont), bg="surface")
        fila_prio.pack(fill=tk.X, pady=(px(3), px(10)))
        for i, nombre in enumerate(PRIORIDADES):
            fila_prio.columnconfigure(i, weight=1, uniform="prio")
            b = self._cust(BotonOpcion(fila_prio, self.palette, nombre, nombre, self.var_prioridad,
                                       self.f["btn"], color=nombre.lower(), punto=True, alto=34, padx=10))
            b.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else px(3), 0 if i == 2 else px(3)))

        self._reg(tk.Frame(cont, height=px(1)), bg="border").pack(fill=tk.X, pady=(0, px(10)))

        self.frame_dinamico = self._reg(tk.Frame(cont), bg="surface")
        self.frame_dinamico.pack(fill=tk.X)
        self._construir_campos_dinamicos()

    def _construir_agenda(self, content):
        tarjeta = self._cust(Tarjeta(content, self.palette, bg_key="bg", fill_key="surface", radio=18, pad=16))
        tarjeta.grid(row=0, column=1, sticky="nsew")
        r = tarjeta.inner
        r.columnconfigure(0, weight=1)
        r.rowconfigure(1, weight=1)

        # Barra superior: título y filtro de prioridad con botones
        top = self._reg(tk.Frame(r), bg="surface")
        top.grid(row=0, column=0, sticky="ew", pady=(0, px(12)))
        self._reg(tk.Label(top, text="Agenda", font=self.f["seccion"]), bg="surface", fg="text").pack(side=tk.LEFT)

        filtros = self._reg(tk.Frame(top), bg="surface")
        filtros.pack(side=tk.RIGHT)
        self._reg(tk.Label(filtros, text="Prioridad", font=self.f["etiqueta"]), bg="surface", fg="muted").pack(
            side=tk.LEFT, padx=(0, px(10)))
        for nombre in ("Todas",) + PRIORIDADES:
            color = "accent" if nombre == "Todas" else nombre.lower()
            b = self._cust(BotonOpcion(filtros, self.palette, nombre, nombre, self.var_filtro, self.f["btn"],
                                       color=color, punto=(nombre != "Todas"), alto=30, padx=12))
            b.pack(side=tk.LEFT, padx=(0, px(6)))

        # Lista dentro de un marco redondeado
        pozo = self._cust(Tarjeta(r, self.palette, bg_key="surface", fill_key="surface", radio=12, pad=2))
        pozo.grid(row=1, column=0, sticky="nsew")
        self.lista = self._cust(ListaTareas(pozo.inner, self.palette, self.f, al_seleccionar=self._al_cambiar_seleccion))
        self.lista.pack(fill=tk.BOTH, expand=True)
        self.lista.cuerpo.bind("<Delete>", lambda _e: self._eliminar_seleccionada())

        # Barra inferior: contador y acciones
        acciones = self._reg(tk.Frame(r), bg="surface")
        acciones.grid(row=2, column=0, sticky="ew", pady=(px(12), 0))
        self.lbl_contador = self._reg(tk.Label(acciones, text="", font=self.f["sub"]), bg="surface", fg="muted")
        self.lbl_contador.pack(side=tk.LEFT)

        self.btn_eliminar = self._cust(Boton(acciones, self.palette, "Eliminar", self._eliminar_seleccionada,
                                             estilo="peligro", fuente=self.f["btn_b"], alto=36))
        self.btn_eliminar.pack(side=tk.RIGHT)
        self.btn_completar = self._cust(Boton(acciones, self.palette, "Completar", self._completar_seleccionada,
                                              estilo="ok", fuente=self.f["btn_b"], alto=36))
        self.btn_completar.pack(side=tk.RIGHT, padx=(0, px(8)))
        self.btn_refrescar = self._cust(Boton(acciones, self.palette, "Actualizar", self.refrescar_lista,
                                              estilo="suave", fuente=self.f["btn"], alto=36))
        self.btn_refrescar.pack(side=tk.RIGHT, padx=(0, px(8)))

        self.btn_eliminar.set_activo(False)
        self.btn_completar.set_activo(False)

    # --- campos del formulario ---
    def _etiqueta(self, parent, texto):
        return self._reg(tk.Label(parent, text=texto, font=self.f["etiqueta"], anchor="w"),
                         bg="surface", fg="muted")

    def _campo(self, parent, etiqueta, valor="", sugerencia="", pack=True):
        """Etiqueta + campo de texto. El conjunto queda en campo.contenedor."""
        cont = self._reg(tk.Frame(parent), bg="surface")
        self._etiqueta(cont, etiqueta).pack(anchor=tk.W)
        campo = self._cust(CampoTexto(cont, self.palette, self.f["campo"], valor=valor, sugerencia=sugerencia))
        campo.pack(fill=tk.X, pady=(px(3), 0))
        campo.entry.bind("<Return>", lambda _e: self._guardar_tarea())
        campo.contenedor = cont
        if pack:
            cont.pack(fill=tk.X, pady=(0, px(8)))
        return campo

    def _campos_fecha(self, parent, etiqueta):
        """Tres campos (día / mes / año) con la fecha de hoy por defecto."""
        hoy = datetime.date.today()
        cont = self._reg(tk.Frame(parent), bg="surface")
        self._etiqueta(cont, etiqueta).pack(anchor=tk.W)
        fila = self._reg(tk.Frame(cont), bg="surface")
        fila.pack(anchor=tk.W, pady=(px(3), 0))

        def caja(ancho, valor):
            c = self._cust(CampoTexto(fila, self.palette, self.f["campo"], justify=tk.CENTER,
                                      valor=valor, ancho=ancho))
            c.entry.bind("<Return>", lambda _e: self._guardar_tarea())
            return c

        def barra():
            return self._reg(tk.Label(fila, text="/", font=self.f["campo"]), bg="surface", fg="muted")

        dia, mes, anio = caja(52, f"{hoy.day:02d}"), caja(52, f"{hoy.month:02d}"), caja(78, str(hoy.year))
        dia.pack(side=tk.LEFT)
        barra().pack(side=tk.LEFT, padx=px(6))
        mes.pack(side=tk.LEFT)
        barra().pack(side=tk.LEFT, padx=px(6))
        anio.pack(side=tk.LEFT)
        cont.pack(fill=tk.X, pady=(0, px(8)))
        return dia, mes, anio

    def _construir_campos_dinamicos(self):
        d = self.frame_dinamico

        self.f_acad = self._reg(tk.Frame(d), bg="surface")
        self.entry_materia = self._campo(self.f_acad, "Materia", sugerencia="General")
        self.e_acad_d, self.e_acad_m, self.e_acad_a = self._campos_fecha(self.f_acad, "Fecha de entrega")

        self.f_cotid = self._reg(tk.Frame(d), bg="surface")
        self.entry_actividad = self._campo(self.f_cotid, "Actividad", sugerencia="Compras, lavar ropa, trapear…")
        self.entry_responsable = self._campo(self.f_cotid, "Responsable", sugerencia="Sin asignar")

        self.f_salud = self._reg(tk.Frame(d), bg="surface")
        self.entry_ejercicio = self._campo(self.f_salud, "Rutina o ejercicio", sugerencia="Ejercicio")
        self.entry_horas = self._campo(self.f_salud, "Duración (horas)", valor="1.0", pack=False)
        self.entry_horas.contenedor.pack(anchor=tk.W, pady=(0, px(8)))

        self.f_pago = self._reg(tk.Frame(d), bg="surface")
        fila = self._reg(tk.Frame(self.f_pago), bg="surface")
        fila.pack(fill=tk.X)
        fila.columnconfigure(0, weight=1, uniform="pago")
        fila.columnconfigure(1, weight=1, uniform="pago")
        self.entry_monto = self._campo(fila, "Monto ($)", valor="0.00", pack=False)
        self.entry_monto.contenedor.grid(row=0, column=0, sticky="ew", padx=(0, px(5)), pady=(0, px(8)))
        self.entry_banco = self._campo(fila, "Banco", sugerencia="General", pack=False)
        self.entry_banco.contenedor.grid(row=0, column=1, sticky="ew", padx=(px(5), 0), pady=(0, px(8)))
        self.entry_tramite = self._campo(self.f_pago, "Trámite", sugerencia="Pago")
        self.e_pago_d, self.e_pago_m, self.e_pago_a = self._campos_fecha(self.f_pago, "Fecha límite")

    def _actualizar_campos_tipo(self):
        for frame in (self.f_acad, self.f_cotid, self.f_salud, self.f_pago):
            frame.pack_forget()
        mapa = {
            "Académica": self.f_acad,
            "Cotidiana": self.f_cotid,
            "Salud": self.f_salud,
            "Pago": self.f_pago,
        }
        mapa.get(self.var_tipo.get(), self.f_acad).pack(fill=tk.X)

    # --- temas ---
    def _aplicar_paleta(self, nombre):
        if nombre not in PALETAS:
            return
        self.nombre_paleta = nombre
        self.palette.clear()
        self.palette.update(PALETAS[nombre])

        self.root.configure(bg=self.palette["bg"])
        for widget, claves in self._tematizados:
            self._pintar(widget, claves)
        for widget in self._personalizados:
            widget.aplicar_tema()

        self.lbl_tema.configure(text=nombre)
        self._repintar_feedback()
        self._dibujar_swatches()

    def _dibujar_swatches(self):
        d = px(24)
        caja = (px(3), px(3), d - px(3), d - px(3))
        for nombre, c in self._swatches.items():
            base = PALETAS[nombre]
            activo = nombre == self.nombre_paleta
            c.configure(bg=self.palette["bg"])
            c.delete("all")
            # mitad izquierda = fondo del tema, mitad derecha = color de acento
            c.create_arc(*caja, start=90, extent=180, fill=base["surface"], outline="")
            c.create_arc(*caja, start=270, extent=180, fill=base["accent"], outline="")
            c.create_oval(*caja, outline=self.palette["text"] if activo else self.palette["border"],
                          width=max(2, px(2)) if activo else 1)

    # --- avisos del formulario ---
    def _avisar(self, texto, clave):
        self._feedback_clave = clave
        self.lbl_feedback.configure(text=texto, fg=self.palette[clave])
        if self._feedback_job is not None:
            self.root.after_cancel(self._feedback_job)
        self._feedback_job = self.root.after(4000, self._limpiar_aviso)

    def _limpiar_aviso(self):
        self._feedback_job = None
        self.lbl_feedback.configure(text="")

    def _repintar_feedback(self):
        self.lbl_feedback.configure(fg=self.palette[self._feedback_clave])

    # --- acciones ---
    @staticmethod
    def _parse_entero(campo: CampoTexto, nombre_campo: str):
        try:
            return int(campo.get().strip())
        except ValueError:
            raise ValueError(f"'{nombre_campo}' debe ser un número entero.")

    @staticmethod
    def _parse_flotante(campo: CampoTexto, nombre_campo: str):
        texto = campo.get().strip().replace(",", ".")
        try:
            return float(texto)
        except ValueError:
            raise ValueError(f"'{nombre_campo}' debe ser un número.")

    def _leer_fecha(self, e_d, e_m, e_a, nombre):
        d = self._parse_entero(e_d, "Día")
        m = self._parse_entero(e_m, "Mes")
        a = self._parse_entero(e_a, "Año")
        try:
            if not 1900 <= a <= 2100:
                raise ValueError
            datetime.date(a, m, d)
        except ValueError:
            raise ValueError(f"{nombre}: la fecha no es válida (usa día, mes y año de 4 dígitos).")
        return d, m, a

    def _guardar_tarea(self):
        if not self.bridge:
            self._avisar("No se pudo cargar gestor_tareas.dll.", "alta")
            return

        tipo = self.var_tipo.get()
        titulo = self.entry_titulo.get().strip()
        desc = self.entry_desc.get().strip()
        prioridad = self.var_prioridad.get().strip()

        if not titulo:
            self._avisar("Escribe un título para la tarea.", "alta")
            self.entry_titulo.entry.focus_set()
            return

        try:
            if tipo == "Académica":
                materia = self.entry_materia.get().strip() or "General"
                d, m, a = self._leer_fecha(self.e_acad_d, self.e_acad_m, self.e_acad_a, "Fecha de entrega")
                resultado = self.bridge.crear_academica(titulo, desc, prioridad, materia, d, m, a)

            elif tipo == "Cotidiana":
                actividad = self.entry_actividad.get().strip() or "General"
                responsable = self.entry_responsable.get().strip() or "Sin asignar"
                resultado = self.bridge.crear_cotidiana(titulo, desc, prioridad, actividad, responsable)

            elif tipo == "Salud":
                ejercicio = self.entry_ejercicio.get().strip() or "Ejercicio"
                horas = self._parse_flotante(self.entry_horas, "Duración")
                resultado = self.bridge.crear_salud(titulo, desc, prioridad, ejercicio, horas)

            else:
                monto = self._parse_flotante(self.entry_monto, "Monto")
                banco = self.entry_banco.get().strip() or "General"
                tramite = self.entry_tramite.get().strip() or "Pago"
                d, m, a = self._leer_fecha(self.e_pago_d, self.e_pago_m, self.e_pago_a, "Fecha límite")
                resultado = self.bridge.crear_pago(titulo, desc, prioridad, monto, banco, tramite, d, m, a)

        except ValueError as err:
            self._avisar(str(err), "alta")
            return

        if resultado.startswith("ERROR"):
            self._avisar(resultado.replace("ERROR:", "").strip(), "alta")
            return

        self.entry_titulo.limpiar()
        self.entry_desc.limpiar()
        self.entry_titulo.entry.focus_set()
        self._avisar("Tarea agregada.", "ok")
        self.refrescar_lista()

    def _al_cambiar_seleccion(self, seleccion):
        self.btn_eliminar.set_activo(bool(seleccion))
        self.btn_completar.set_activo(any(t["estado"].lower() != "completada" for t in seleccion))
        self._actualizar_contador(len(seleccion))

    def _actualizar_contador(self, marcadas=None):
        if marcadas is None:
            marcadas = len(self.lista.tareas_seleccionadas())
        texto = self._base_contador
        if marcadas:
            texto += f"  ·  {self._plural(marcadas, 'seleccionada', 'seleccionadas')}"
        self.lbl_contador.configure(text=texto)

    def _completar_seleccionada(self):
        pendientes = [t for t in self.lista.tareas_seleccionadas() if t["estado"].lower() != "completada"]
        if not self.bridge or not pendientes:
            return
        fallos = sum(1 for t in pendientes if not self.bridge.completar(t["id"]))
        self.refrescar_lista()
        if fallos:
            messagebox.showwarning("Aviso", f"No se pudo completar {self._plural(fallos, 'tarea', 'tareas')}.")

    def _eliminar_seleccionada(self):
        seleccion = self.lista.tareas_seleccionadas()
        if not self.bridge or not seleccion:
            return
        if len(seleccion) == 1:
            pregunta = f"¿Eliminar «{seleccion[0]['titulo']}»?"
        else:
            pregunta = f"¿Eliminar las {len(seleccion)} tareas seleccionadas?"
        if not messagebox.askyesno("Eliminar", pregunta + "\nEsta acción no se puede deshacer."):
            return
        fallos = sum(1 for t in seleccion if not self.bridge.eliminar(t["id"]))
        self.refrescar_lista()
        if fallos:
            messagebox.showwarning("Aviso", f"No se pudo eliminar {self._plural(fallos, 'tarea', 'tareas')}.")

    def _al_rueda(self, evento):
        try:
            w = self.root.winfo_containing(evento.x_root, evento.y_root)
        except (KeyError, tk.TclError):
            return
        if evento.num == 4:
            unidades = -3
        elif evento.num == 5:
            unidades = 3
        else:
            unidades = -3 if evento.delta > 0 else 3
        while w is not None:
            if w is self.lista or w is self.zona_form:
                w.desplazar(unidades)
                return
            w = getattr(w, "master", None)

    # --- lista ---
    @staticmethod
    def _a_dict(tarea_cruda, descripciones=None):
        id_val, detalles, estado, prioridad = tarea_cruda
        categoria, titulo, info, fecha = parsear_detalles(detalles)
        try:
            id_val = int(id_val)
        except ValueError:
            pass
        # Si se escribió descripción, se agrega como última línea del Detalle
        desc = (descripciones or {}).get(id_val)
        if desc and "descripci" not in info.lower():
            info = f"{info}\nDescripción: {desc}" if info != "—" else f"Descripción: {desc}"
        return {"id": id_val, "categoria": categoria, "titulo": titulo, "info": info,
                "fecha": fecha, "prioridad": prioridad, "estado": estado}

    @staticmethod
    def _plural(n, singular, plural):
        return f"{n} {singular if n == 1 else plural}"

    def refrescar_lista(self):
        if not self.bridge:
            self.lista.cargar([], ("Motor no disponible", f"No se encontró {DLL_FILENAME} junto a este script."))
            self._base_contador = "Sin conexión a la DLL"
            self._actualizar_contador(0)
            self.lbl_resumen.configure(text="Sin conexión a la DLL")
            return

        filtro = self.var_filtro.get()
        todas = self.bridge.obtener_o_filtrar("Todas")
        crudas = todas if filtro == "Todas" else self.bridge.obtener_o_filtrar(filtro)
        descripciones = leer_descripciones()
        tareas = [self._a_dict(t, descripciones) for t in crudas]

        if filtro == "Todas":
            vacio = ("Aún no hay tareas", "Agrega la primera desde el formulario.")
        else:
            vacio = (f"No hay tareas con prioridad {filtro.lower()}", "Prueba con otro filtro o agrega una tarea nueva.")
        self.lista.cargar(tareas, vacio)

        pendientes = sum(1 for _i, _d, estado, _p in todas if estado.lower() != "completada")
        hechas = len(todas) - pendientes
        if todas:
            self.lbl_resumen.configure(
                text=f"{self._plural(pendientes, 'pendiente', 'pendientes')}  ·  "
                     f"{self._plural(hechas, 'completada', 'completadas')}")
        else:
            self.lbl_resumen.configure(text="Sin tareas todavía")

        if filtro == "Todas":
            self._base_contador = self._plural(len(todas), "tarea", "tareas")
        else:
            self._base_contador = f"{len(tareas)} de {self._plural(len(todas), 'tarea', 'tareas')}"
        self._actualizar_contador()


def main():
    activar_dpi_awareness_windows()
    root = tk.Tk()
    configurar_escala(root)
    AdministradorTareasApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
