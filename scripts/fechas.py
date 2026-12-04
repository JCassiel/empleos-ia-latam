"""Fecha del build en hora de México (America/Mexico_City).

El build corre en una VM con reloj en UTC. Sin esto, un build hecho
entre las 00:00 y las 05:59 UTC fecha las páginas con el día siguiente
al de México (p. ej. «4 dic» aunque en México aún es 3 dic).

TODA fecha que produce el build —frescura de roles, ventana del índice
de saturación, lastmod del sitemap, fecha por defecto de snapshot y de
re-verificación— sale de `hoy_mexico()`. Las fechas de los DATOS
(first_seen, fechas de guías, fechas de pago, source_date) son fechas
reales y NO pasan por aquí.
"""

from __future__ import annotations

from datetime import date, datetime
from zoneinfo import ZoneInfo

ZONA_MEXICO = ZoneInfo("America/Mexico_City")


def hoy_mexico() -> date:
    """Fecha actual en America/Mexico_City (sin hora de verano desde 2022)."""
    return datetime.now(ZONA_MEXICO).date()
