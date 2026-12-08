"""
CONTROL DE GASTOS DEL ESTUDIANTE UNIVERSITARIO

Archivos que usa (en la misma carpeta que este script):
  - reporte_diario.txt   -> cada día registrado (opción 1)
  - reporte_semana.txt   -> cada reporte semanal (opción 2)
  - historial_exel.txt   -> tabla con todo el historial (opción 3)
  - historial_exel.csv   -> el mismo historial para abrir en Excel
"""

import os
import re
from datetime import date

CARPETA = os.path.dirname(os.path.abspath(__file__))
ARCHIVO_DIARIO = os.path.join(CARPETA, "reporte_diario.txt")
ARCHIVO_SEMANA = os.path.join(CARPETA, "reporte_semana.txt")
ARCHIVO_HISTORIAL = os.path.join(CARPETA, "historial_exel.txt")
ARCHIVO_CSV = os.path.join(CARPETA, "historial_exel.csv")

DIAS_POR_SEMANA = 7

# (clave interna, etiqueta en el reporte)
CATEGORIAS = [
    ("comida", "Comida"),
    ("pasaje", "Pasaje"),
    ("copias", "Copias"),
    ("imprevistos", "Gastos imprevistos"),
]


# ----------------------------------------------------------------------
#  Utilidades de entrada
# ----------------------------------------------------------------------
def pedir_monto(mensaje, vacio_es_cero=False):
    """Pide un número >= 0. Acepta coma o punto como decimal."""
    while True:
        texto = input(mensaje).strip().replace(",", ".")
        if texto == "" and vacio_es_cero:
            return 0.0
        try:
            valor = float(texto)
        except ValueError:
            print("  ⚠ Escribe un número válido (ej: 7 o 3.50).")
            continue
        if valor < 0:
            print("  ⚠ El monto no puede ser negativo.")
            continue
        return round(valor, 2)


def pedir_gastos(sufijo=""):
    gastos = {}
    for clave, etiqueta in CATEGORIAS:
        gastos[clave] = pedir_monto(
            f"  ¿Cuánto gastaste en {etiqueta.lower()}{sufijo}? (Enter = 0): S/ ",
            vacio_es_cero=True,
        )
    return gastos


# ----------------------------------------------------------------------
#  Formato del reporte
# ----------------------------------------------------------------------
def linea(etiqueta, valor, ancho=22):
    puntos = " " + "." * max(3, ancho - len(etiqueta) - 1)
    return f"  {etiqueta}{puntos} S/ {valor:8.2f}"


def barra(porcentaje, largo=20):
    llenos = round(min(max(porcentaje, 0), 100) / 100 * largo)
    return "█" * llenos + "░" * (largo - llenos)


def armar_reporte(titulo, etiqueta_dinero, dinero, gastos, decimales, extra=None):
    total = round(sum(gastos.values()), 2)
    queda = round(dinero - total, 2)
    porcentaje = (total / dinero * 100) if dinero > 0 else 0.0

    ancho = max(22, len(etiqueta_dinero) + 4)
    lineas = [titulo, "  " + "=" * 40]
    if extra:
        lineas += [f"  {t}" for t in extra]
    lineas.append(linea(etiqueta_dinero, dinero, ancho))
    for clave, etiqueta in CATEGORIAS:
        lineas.append(linea(etiqueta, gastos[clave], ancho))
    lineas.append("  " + "-" * 40)
    lineas.append(linea("Total gastado", total, ancho))
    lineas.append(linea("Te queda", queda, ancho))
    lineas.append("")
    lineas.append(f"  Uso del dinero  {barra(porcentaje)}  {porcentaje:6.{decimales}f}%")
    if queda < 0:
        lineas.append(f"  ⚠ Gastaste S/ {-queda:.2f} más de lo que tenías.")
    return "\n".join(lineas)


# ----------------------------------------------------------------------
#  Lectura de los archivos de reporte
# ----------------------------------------------------------------------
def _numero(patron, bloque):
    m = re.search(patron + r"\s*\.*\s*S/\s*(-?[\d.]+)", bloque)
    return float(m.group(1)) if m else 0.0


def _leer_bloques(ruta, inicio):
    if not os.path.exists(ruta):
        return []
    with open(ruta, encoding="utf-8") as f:
        contenido = f.read()
    partes = re.split(rf"(?m)^(?={re.escape(inicio)})", contenido)
    return [p for p in partes if p.strip().startswith(inicio)]


def leer_diarios():
    """Devuelve la lista de días registrados en reporte_diario.txt."""
    dias = []
    for bloque in _leer_bloques(ARCHIVO_DIARIO, "REPORTE DEL DÍA"):
        fecha = re.search(r"REPORTE DEL DÍA\s+(\S+)", bloque).group(1)
        dia = {"fecha": fecha, "dinero": _numero(r"Dinero del día", bloque)}
        for clave, etiqueta in CATEGORIAS:
            dia[clave] = _numero(re.escape(etiqueta), bloque)
        dias.append(dia)
    return sorted(dias, key=lambda d: d["fecha"])


def leer_semanas():
    """Devuelve la lista de reportes semanales guardados en reporte_semana.txt."""
    semanas = []
    for bloque in _leer_bloques(ARCHIVO_SEMANA, "REPORTE DE LA SEMANA"):
        periodo = re.search(r"REPORTE DE LA SEMANA\s+(.+)", bloque).group(1).strip()
        tipo = re.search(r"Origen:\s*(\w+)", bloque)
        semana = {
            "periodo": periodo,
            "origen": tipo.group(1) if tipo else "manual",
            "dinero": _numero(r"Dinero de la semana", bloque),
        }
        for clave, etiqueta in CATEGORIAS:
            semana[clave] = _numero(re.escape(etiqueta), bloque)
        semanas.append(semana)
    return semanas


def guardar_diarios(dias):
    with open(ARCHIVO_DIARIO, "w", encoding="utf-8") as f:
        for d in dias:
            gastos = {c: d[c] for c, _ in CATEGORIAS}
            texto = armar_reporte(f"REPORTE DEL DÍA {d['fecha']}", "Dinero del día",
                                  d["dinero"], gastos, decimales=1)
            f.write(texto + "\n\n")


def agregar_semana(texto):
    with open(ARCHIVO_SEMANA, "a", encoding="utf-8") as f:
        f.write(texto + "\n\n")


# ----------------------------------------------------------------------
#  Opción 1: registrar el día
# ----------------------------------------------------------------------
def registrar_dia():
    hoy = date.today().isoformat()
    dias = leer_diarios()

    existente = next((i for i, d in enumerate(dias) if d["fecha"] == hoy), None)
    if existente is not None:
        r = input(f"\n  Ya registraste el día {hoy}. ¿Quieres reemplazarlo? (s/n): ")
        if r.strip().lower() != "s":
            print("  No se hicieron cambios.")
            return

    print(f"\n  --- Registro del día {hoy} ---")
    dinero = pedir_monto("  ¿Cuánto dinero tenías hoy? S/ ")
    gastos = pedir_gastos()

    dia = {"fecha": hoy, "dinero": dinero, **gastos}
    if existente is not None:
        dias[existente] = dia
    else:
        dias.append(dia)
    guardar_diarios(dias)
    actualizar_historial()

    print()
    print(armar_reporte(f"  REPORTE DEL DÍA {hoy}", "Dinero del día", dinero, gastos, 1))
    print(f"\n  ✔ Guardado en reporte_diario.txt  (llevas {dias_pendientes(dias, leer_semanas())}"
          f"/{DIAS_POR_SEMANA} días para el reporte semanal)")


# ----------------------------------------------------------------------
#  Opción 2: reporte de la semana
# ----------------------------------------------------------------------
def dias_pendientes(dias, semanas):
    usados = DIAS_POR_SEMANA * sum(1 for s in semanas if s["origen"] == "automatico")
    return len(dias) - usados


def reporte_semana():
    dias = leer_diarios()
    semanas = leer_semanas()
    usados = DIAS_POR_SEMANA * sum(1 for s in semanas if s["origen"] == "automatico")
    pendientes = dias[usados:]

    if len(pendientes) >= DIAS_POR_SEMANA:
        # --- Automático: se suman los 7 días acumulados ---
        semana = pendientes[:DIAS_POR_SEMANA]
        dinero = round(sum(d["dinero"] for d in semana), 2)
        gastos = {c: round(sum(d[c] for d in semana), 2) for c, _ in CATEGORIAS}
        periodo = f"{semana[0]['fecha']} al {semana[-1]['fecha']}"
        print(f"\n  Tienes {DIAS_POR_SEMANA} días acumulados: reporte generado automáticamente.")
        origen = "automatico"
    else:
        # --- Manual: el usuario ingresa los datos de la semana ---
        if pendientes:
            print(f"\n  Llevas {len(pendientes)}/{DIAS_POR_SEMANA} días registrados; "
                  f"aún no completas la semana.")
        else:
            print("\n  No tienes reportes diarios acumulados.")
        print("  Ingresa los datos de la semana:")
        dinero = pedir_monto("  ¿Cuánto dinero tuviste en la semana? S/ ")
        gastos = pedir_gastos(" en la semana")
        periodo = date.today().isoformat()
        origen = "manual"

    texto = armar_reporte(f"REPORTE DE LA SEMANA {periodo}", "Dinero de la semana",
                          dinero, gastos, decimales=2, extra=[f"Origen: {origen}"])
    agregar_semana(texto)
    actualizar_historial()

    print()
    print("  " + texto)
    print("\n  ✔ Guardado en reporte_semana.txt")


# ----------------------------------------------------------------------
#  Opción 3: historial (txt + csv para Excel)
# ----------------------------------------------------------------------
def filas_historial():
    filas = []
    for d in leer_diarios():
        filas.append(["Diario", d["fecha"], d["dinero"]] + [d[c] for c, _ in CATEGORIAS])
    for s in leer_semanas():
        filas.append([f"Semanal ({s['origen']})", s["periodo"], s["dinero"]]
                     + [s[c] for c, _ in CATEGORIAS])
    for f in filas:
        total = round(sum(f[3:]), 2)
        dinero = f[2]
        f += [total, round(dinero - total, 2),
              round(total / dinero * 100, 2) if dinero > 0 else 0.0]
    return filas


ENCABEZADOS = ["Tipo", "Fecha / Periodo", "Dinero"] + [e for _, e in CATEGORIAS] + \
              ["Total gastado", "Te queda", "% Uso"]


def actualizar_historial():
    filas = filas_historial()

    # CSV con ';' para que Excel en español lo abra en columnas
    with open(ARCHIVO_CSV, "w", encoding="utf-8-sig") as f:
        f.write(";".join(ENCABEZADOS) + "\n")
        for fila in filas:
            f.write(";".join(str(v).replace(".", ",") if isinstance(v, float) else str(v)
                             for v in fila) + "\n")

    # Tabla legible en historial_exel.txt
    anchos = [max(len(ENCABEZADOS[i]),
                  *(len(_celda(fila[i])) for fila in filas)) if filas else len(ENCABEZADOS[i])
              for i in range(len(ENCABEZADOS))]
    sep = "+" + "+".join("-" * (a + 2) for a in anchos) + "+"
    lineas = ["HISTORIAL DE GASTOS", sep,
              "|" + "|".join(f" {h:<{a}} " for h, a in zip(ENCABEZADOS, anchos)) + "|", sep]
    for fila in filas:
        celdas = []
        for i, v in enumerate(fila):
            txt = _celda(v)
            celdas.append(f" {txt:>{anchos[i]}} " if isinstance(v, float) else f" {txt:<{anchos[i]}} ")
        lineas.append("|" + "|".join(celdas) + "|")
    lineas.append(sep)
    with open(ARCHIVO_HISTORIAL, "w", encoding="utf-8") as f:
        f.write("\n".join(lineas) + "\n")
    return lineas


def _celda(v):
    return f"{v:.2f}" if isinstance(v, float) else str(v)


def ver_historial():
    lineas = actualizar_historial()
    if len(lineas) <= 5:
        print("\n  Aún no hay registros. Usa la opción 1 o 2 primero.")
        return
    print()
    print("\n".join(lineas))
    print("\n  ✔ Guardado en historial_exel.txt y historial_exel.csv (ábrelo con Excel)")


# ----------------------------------------------------------------------
#  Menú principal
# ----------------------------------------------------------------------
def mostrar_menu():
    print()
    print("=" * 50)
    print("   CONTROL DE GASTOS DEL ESTUDIANTE UNIVERSITARIO")
    print("=" * 50)
    print("   1. Registrar el día (dinero y gastos)")
    print("   2. Reporte de la semana")
    print("   3. Historial_ exel")
    print("   0. Salir")
    print("-" * 50)


def main():
    acciones = {"1": registrar_dia, "2": reporte_semana, "3": ver_historial}
    while True:
        mostrar_menu()
        opcion = input("  Elige una opción: ").strip()
        if opcion == "0":
            print("\n  ¡Hasta luego! Cuida tu dinero.\n")
            break
        accion = acciones.get(opcion)
        if accion:
            accion()
        else:
            print("  ⚠ Opción no válida. Elige 1, 2, 3 o 0.")


if __name__ == "__main__":
    main()
