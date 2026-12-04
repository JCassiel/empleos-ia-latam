#!/usr/bin/env python3
"""Re-verificación semiautomatizada de roles (P2-2).

Lee las URLs de los roles abiertos de data/roles.json, las pide con un
User-Agent identificable y clasifica cada una. NO escribe datos: solo
produce un informe (Markdown + JSON) para la revisión humana. Nada se
cierra ni se marca verificado sin que una persona lo confirme.

Uso:
  python3 scripts/reverify_roles.py check [--roles data/roles.json]
      [--out-dir docs] [--date AAAA-MM-DD]
  python3 scripts/reverify_roles.py apply --confirmations FILE
      [--roles data/roles.json] [--date AAAA-MM-DD] [--dry-run]

El archivo de confirmaciones es un JSON {role_id: {...}} escrito por la
persona que revisó cada rol en el navegador:
  {
    "rubrics-expert-generalist-mercor": {
      "still_open": true,
      "evidence": "La publicación sigue activa en work.mercor.com (revisado en el navegador)",
      "checked_on": "2026-12-02"
    },
    "search-engine-evaluator-spanish-rws": {
      "still_open": false,
      "evidence": "Lever muestra 'This job is no longer available'",
      "checked_on": "2026-12-02"
    }
  }
'still_open: true' actualiza last_verified a checked_on. 'still_open:
false' cierra el rol con closed_reason = evidence (vía ingest.py, que
exige el motivo). Los roles que no están en el archivo no se tocan.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
import unicodedata
from dataclasses import dataclass
from fechas import hoy_mexico
from pathlib import Path
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_ROLES_PATH = ROOT_DIR / "data" / "roles.json"
DEFAULT_OUT_DIR = ROOT_DIR / "docs"

USER_AGENT = "TrabajaIA/1.0 (+https://trabajaia.com)"
FETCH_TIMEOUT_SECONDS = 20
FETCH_DELAY_SECONDS = 0.5

# Señales de que la publicación ya cerró (texto visible de la página).
CLOSED_MARKERS = (
    "no longer accepting",
    "no longer available",
    "this job is closed",
    "this position has been filled",
    "this job has expired",
    "job is no longer",
    "ya no está disponible",
    "ya no acepta solicitudes",
    "esta vacante ya no está disponible",
    "oferta cerrada",
)

# Rutas que indican que la URL del rol redirigió a un índice genérico.
INDEX_PATHS = ("/", "/jobs", "/jobs/", "/empleos", "/empleos/")


@dataclass
class FetchResult:
    status: int | None
    final_url: str
    text: str
    error: str | None = None


def fetch_url(url: str) -> FetchResult:
    """Pide una URL siguiendo redirecciones. Nunca lanza excepciones."""
    req = Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urlopen(req, timeout=FETCH_TIMEOUT_SECONDS) as resp:
            raw = resp.read()
            text = raw.decode("utf-8", errors="ignore")
            return FetchResult(resp.status, resp.geturl(), text)
    except HTTPError as exc:
        try:
            text = exc.read().decode("utf-8", errors="ignore")
        except Exception:
            text = ""
        return FetchResult(exc.code, exc.geturl() if hasattr(exc, "geturl") else url, text)
    except (URLError, TimeoutError, OSError, ValueError) as exc:
        return FetchResult(None, url, "", error=str(exc))


def norm_text(text: str) -> str:
    """Minúsculas sin acentos para comparar títulos y marcadores."""
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    return text.lower()


def title_words(title: str, limit: int = 4) -> list[str]:
    """Palabras significativas del título para buscarlas en la página."""
    stop = {"de", "en", "y", "el", "la", "los", "las", "un", "una", "for", "and", "the", "a"}
    words = re.findall(r"[a-z0-9]+", norm_text(title))
    return [w for w in words if w not in stop and len(w) > 2][:limit]


def is_index_url(final_url: str, original_url: str) -> bool:
    """True si la URL final es un índice genérico distinto de la original."""
    from urllib.parse import urlparse

    parsed = urlparse(final_url)
    if parsed.path in INDEX_PATHS:
        return True
    return final_url.rstrip("/") != original_url.rstrip("/") and parsed.path in (
        "/jobs",
        "/jobs/",
    )


def visible_text(html: str) -> str:
    """Texto visible de una página: sin scripts, estilos ni etiquetas.

    Los marcadores de cierre solo valen en el texto que ve el visitante:
    los catálogos de mensajes de la interfaz (p. ej. el JSON de
    talent.com con "no_longer_accepting") viven en <script> y no dicen
    nada del rol.
    """
    no_scripts = re.sub(
        r"<(script|style)[^>]*>.*?</\1>", " ", html, flags=re.S | re.I
    )
    no_tags = re.sub(r"<[^>]+>", " ", no_scripts)
    return re.sub(r"\s+", " ", no_tags)


def classify(role: dict[str, Any], result: FetchResult) -> tuple[str, str]:
    """Clasifica un rol a partir del fetch. Devuelve (veredicto, evidencia).

    Veredictos: listed | likely_closed | gone | redirected | blocked |
    uncertain. 'listed' solo dice que el rol sigue listado en la fuente;
    no es prueba de que siga abierto en la plataforma: eso lo confirma
    la persona en el paso humano.
    """
    url = role["url"]
    if result.error is not None or result.status is None:
        return "blocked", f"no se pudo pedir la página ({result.error})"
    if result.status in (404, 410):
        return "gone", f"la página devuelve HTTP {result.status}"
    if result.status in (401, 403, 429) or result.status >= 500:
        return "blocked", f"la página devuelve HTTP {result.status} (anti-bot o error)"
    if result.status != 200:
        return "uncertain", f"la página devuelve HTTP {result.status}"

    body = norm_text(visible_text(result.text))
    for marker in CLOSED_MARKERS:
        if marker in body:
            return "likely_closed", f"la página dice '{marker}'"
    if is_index_url(result.final_url, url):
        return "redirected", f"la URL redirige a {result.final_url}"
    words = title_words(role["title"])
    if words and all(w in body for w in words):
        return "listed", "el título del rol aparece en la página"
    return "uncertain", "HTTP 200 pero sin señales claras (ni título ni cierre)"


def check_role(role: dict[str, Any], fetch: Callable[[str], FetchResult]) -> dict[str, Any]:
    """Revisa un rol y devuelve su resultado de clasificación."""
    result = fetch(role["url"])
    verdict, evidence = classify(role, result)
    return {
        "id": role["id"],
        "title": role["title"],
        "platform": role["platform"],
        "url": role["url"],
        "http_status": result.status,
        "final_url": result.final_url,
        "verdict": verdict,
        "evidence": evidence,
    }


def check_roles(
    roles: list[dict[str, Any]],
    fetch: Callable[[str], FetchResult],
    delay: float = FETCH_DELAY_SECONDS,
) -> list[dict[str, Any]]:
    """Revisa todos los roles abiertos, en orden, con pausa entre peticiones."""
    results = []
    open_roles = [r for r in roles if r.get("status") == "open"]
    for idx, role in enumerate(open_roles):
        if idx:
            time.sleep(delay)
        results.append(check_role(role, fetch))
    return results


def render_report(results: list[dict[str, Any]], today: str) -> str:
    """Informe Markdown para la revisión humana."""
    counts: dict[str, int] = {}
    for r in results:
        counts[r["verdict"]] = counts.get(r["verdict"], 0) + 1
    lines = [
        f"# Re-verificación de roles — {today}",
        "",
        "Lectura semiautomatizada de los tableros (P2-2). Este informe NO "
        "cierra roles ni actualiza `last_verified`: eso solo lo hace una "
        "persona con `apply` y sus confirmaciones.",
        "",
        "## Resumen",
        "",
    ]
    for verdict in ("listed", "likely_closed", "gone", "redirected", "blocked", "uncertain"):
        if verdict in counts:
            lines.append(f"- **{verdict}**: {counts[verdict]}")
    lines += [
        "",
        "## Qué hacer con cada veredicto",
        "",
        "- **listed**: el rol sigue listado en la fuente. Confirmar en el navegador que sigue abierto en la plataforma y anotarlo en las confirmaciones.",
        "- **likely_closed / gone**: candidato a cierre. Verificar en el navegador (el tablero lo dice o la página da 404) antes de cerrar.",
        "- **redirected / blocked / uncertain**: no se puede saber desde aquí. Revisar en el navegador.",
        "",
        "## Roles",
        "",
    ]
    for r in results:
        lines.append(
            f"### {r['title']} ({r['platform']}) — `{r['verdict']}`"
        )
        lines.append("")
        lines.append(f"- id: `{r['id']}`")
        lines.append(f"- URL: {r['url']}")
        lines.append(f"- HTTP: {r['http_status']} → {r['final_url']}")
        lines.append(f"- Evidencia: {r['evidence']}")
        lines.append("")
    return "\n".join(lines)


def load_json_list(path: Path) -> list[dict[str, Any]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError(f"{path} debe contener un arreglo JSON.")
    return data


def write_json(path: Path, data: Any) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def apply_confirmations(
    roles: list[dict[str, Any]],
    confirmations: dict[str, dict[str, Any]],
    today: str,
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    """Aplica confirmaciones humanas a roles.json.

    Devuelve (roles_actualizados, stats). No toca los roles que no están
    en el archivo de confirmaciones. Un cierre sin evidencia se rechaza.
    """
    import ingest as I

    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", today):
        raise ValueError(f"Fecha inválida: {today}")
    stats = {"verified": 0, "closed": 0, "skipped": 0}
    by_id = {r["id"]: dict(r) for r in roles}
    incoming_closed: list[dict[str, Any]] = []

    for rid, conf in confirmations.items():
        if rid not in by_id:
            raise ValueError(f"Confirmación para un rol que no existe: '{rid}'.")
        role = by_id[rid]
        if role.get("status") != "open":
            stats["skipped"] += 1
            continue
        if not isinstance(conf, dict) or "still_open" not in conf:
            raise ValueError(f"Confirmación de '{rid}': falta 'still_open'.")
        evidence = conf.get("evidence")
        if not isinstance(evidence, str) or not evidence.strip():
            raise ValueError(
                f"Confirmación de '{rid}': falta 'evidence' (qué se vio y dónde)."
            )
        checked_on = conf.get("checked_on") or today
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(checked_on)):
            raise ValueError(f"Confirmación de '{rid}': 'checked_on' inválido.")
        if checked_on > today:
            raise ValueError(f"Confirmación de '{rid}': 'checked_on' en el futuro.")
        if conf["still_open"] is True:
            role["last_verified"] = str(checked_on)
            stats["verified"] += 1
        elif conf["still_open"] is False:
            closed = dict(role)
            closed["status"] = "closed"
            closed["closed_reason"] = evidence.strip()
            closed["closed_on"] = str(checked_on)
            incoming_closed.append(closed)
            stats["closed"] += 1
        else:
            raise ValueError(f"Confirmación de '{rid}': 'still_open' debe ser true/false.")

    merged = list(by_id.values())
    if incoming_closed:
        # El cierre pasa por ingest.py, que exige el motivo (P2-6).
        merged, ingest_stats = I.merge_roles(merged, incoming_closed, today=today)
        stats["closed"] = ingest_stats["closed"]

    # Mantener el orden original de roles.json.
    order = {r["id"]: i for i, r in enumerate(roles)}
    merged.sort(key=lambda r: order.get(r["id"], len(order)))
    return merged, stats


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Re-verificación semiautomatizada de roles (P2-2).")
    sub = parser.add_subparsers(dest="command", required=True)

    p_check = sub.add_parser("check", help="Pide las URLs de los roles abiertos y escribe el informe.")
    p_check.add_argument("--roles", type=Path, default=DEFAULT_ROLES_PATH)
    p_check.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    p_check.add_argument("--date", default=hoy_mexico().isoformat())

    p_apply = sub.add_parser("apply", help="Aplica confirmaciones humanas a data/roles.json.")
    p_apply.add_argument("--confirmations", type=Path, required=True)
    p_apply.add_argument("--roles", type=Path, default=DEFAULT_ROLES_PATH)
    p_apply.add_argument("--date", default=hoy_mexico().isoformat())
    p_apply.add_argument("--dry-run", action="store_true")

    args = parser.parse_args(argv)
    try:
        roles = load_json_list(args.roles)
        if args.command == "check":
            results = check_roles(roles, fetch_url)
            md = render_report(results, args.date)
            md_path = args.out_dir / f"REVERIFY_{args.date}.md"
            json_path = args.out_dir / f"reverify-{args.date}.json"
            args.out_dir.mkdir(parents=True, exist_ok=True)
            md_path.write_text(md, encoding="utf-8")
            write_json(json_path, {"date": args.date, "results": results})
            counts: dict[str, int] = {}
            for r in results:
                counts[r["verdict"]] = counts.get(r["verdict"], 0) + 1
            print(f"Revisados {len(results)} roles abiertos.")
            for verdict in ("listed", "likely_closed", "gone", "redirected", "blocked", "uncertain"):
                if verdict in counts:
                    print(f"  {verdict}: {counts[verdict]}")
            print(f"Informe: {md_path}")
            print("Nada se cerró ni se marcó verificado: revisa el informe y usa 'apply'.")
            return 0

        confirmations = json.loads(args.confirmations.read_text(encoding="utf-8"))
        if not isinstance(confirmations, dict):
            raise ValueError("El archivo de confirmaciones debe ser un objeto JSON.")
        merged, stats = apply_confirmations(roles, confirmations, args.date)
        if args.dry_run:
            print(
                f"[simulación] {stats['verified']} verificados, "
                f"{stats['closed']} cerrados, {stats['skipped']} ya cerrados."
            )
            return 0
        write_json(args.roles, merged)
        print(
            f"Aplicado: {stats['verified']} verificados "
            f"(last_verified={args.date}), {stats['closed']} cerrados, "
            f"{stats['skipped']} ya cerrados."
        )
        return 0
    except (ValueError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
