#!/usr/bin/env python3
"""Foto fechada de precios verificados de Gangaka para la Calculadora de
Poder Adquisitivo Local (TrabajaIA).

Lee SOLO (nunca escribe) ~/workspace/gangaka/data/products.json y genera
data/gangaka_snapshot.json dentro de este repo: solo productos con precio
verificado en MXN. La fecha del snapshot es el día en que se genera la
foto; cada producto conserva su propia source_date de Gangaka.

La página de poder adquisitivo NUNCA presenta esta foto como precio
actual: muestra la fecha del snapshot y enlaza cada producto a su ficha
en gangaka.com para el precio vivo.

Uso:
    python3 scripts/snapshot_gangaka.py [--date YYYY-MM-DD]
Para refrescar la foto, volver a correrlo y commitear el JSON resultante.
"""

import argparse
import json
import sys
from fechas import hoy_mexico
from pathlib import Path

REPO_DIR = Path(__file__).resolve().parent.parent
GANGAKA_PRODUCTS = REPO_DIR.parent / "gangaka" / "data" / "products.json"
SNAPSHOT_PATH = REPO_DIR / "data" / "gangaka_snapshot.json"


def build_snapshot(snapshot_date: str) -> dict:
    if not GANGAKA_PRODUCTS.is_file():
        raise SystemExit(f"No se encontró {GANGAKA_PRODUCTS}")
    products = json.loads(GANGAKA_PRODUCTS.read_text(encoding="utf-8"))
    kept = []
    skipped = []
    for product in products:
        price = product.get("price") or {}
        amount = price.get("amount")
        if (
            price.get("status") != "verified"
            or price.get("currency") != "MXN"
            or not isinstance(amount, (int, float))
            or amount <= 0
        ):
            skipped.append(product.get("id"))
            continue
        kept.append(
            {
                "id": product["id"],
                "name": product["name"],
                "category": product["category"],
                "price_mxn": amount,
                "source_date": price.get("source_date"),
            }
        )
    kept.sort(key=lambda p: (p["price_mxn"], p["name"].casefold()))
    missing_date = [p["id"] for p in kept if not p.get("source_date")]
    return {
        "snapshot_date": snapshot_date,
        "source": "gangaka.com — data/products.json (solo lectura)",
        "source_note": (
            "Foto de precios verificados por Gangaka: cada precio es el "
            "verificado en su source_date; snapshot_date es el día en que "
            "se copió la foto a este repo. El precio vivo está en la ficha "
            "de cada producto en gangaka.com."
        ),
        "currency": "MXN",
        "products": kept,
    }, skipped, missing_date


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--date", default=hoy_mexico().isoformat())
    args = parser.parse_args()
    snapshot, skipped, missing_date = build_snapshot(args.date)
    SNAPSHOT_PATH.write_text(
        json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Snapshot {args.date}: {len(snapshot['products'])} productos verificados en MXN")
    print(f"Descartados (sin verificar, sin MXN o sin precio): {len(skipped)}: {skipped}")
    if missing_date:
        print(f"AVISO: sin source_date en Gangaka: {missing_date}")
    print(f"Escrito en {SNAPSHOT_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
