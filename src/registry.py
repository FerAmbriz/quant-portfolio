"""Registro de experimentos (Fase 0 v3): memoria auditable de ensayos.

Append-only JSONL en reports/experiment_registry.jsonl. Cada entrada:
id, fecha/corte, fuente (historical|live), origen, etapa, estrategia,
universo, ventana, descriptor de configuración canónico + su hash
(config_hash = dedupe_key), hiperparámetros, semilla, métricas OOS
(Sharpe y las disponibles), estado (success|failed|discarded), git SHA
si se conoce y nota.

REGLA DE CONTEO DE ENSAYOS (para DSR): un ensayo = una configuración
DISTINTA evaluada fuera de muestra, identificada por su descriptor
canónico (universo, ventana, estrategia, variante mu/Sigma/motor,
tau/gamma relevantes). Re-evaluar la misma configuración como baseline
en otra fase, en otro corte semanal o como fila "ancla" de una
comparación NO crea un ensayo nuevo (misma dedupe_key). Benchmarks
buy&hold idénticos (mismo Sharpe exacto = misma serie OOS) cuentan una
vez. Ensayos fallidos/descartados cuentan: también fueron selección.
El conteo es una COTA INFERIOR: la exploración v1 previa al registro y
cualquier ensayo no documentado no están; por eso el DSR honesto sigue
siendo optimista, solo menos que con N=35 de memoria (auditoría §3.4).
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PATH = ROOT / "reports" / "experiment_registry.jsonl"
ESTADOS = ("success", "failed", "discarded")


def config_hash(descriptor: dict) -> str:
    canon = json.dumps(descriptor, sort_keys=True, ensure_ascii=False,
                       default=str)
    return hashlib.sha256(canon.encode()).hexdigest()[:16]


def git_sha() -> str | None:
    try:
        out = subprocess.run(["git", "rev-parse", "--short", "HEAD"],
                             cwd=ROOT, capture_output=True, text=True,
                             timeout=5)
        return out.stdout.strip() or None
    except Exception:  # noqa: BLE001 - SHA opcional, nunca tumba una corrida
        return None


def make_entry(*, fecha, fuente, origen, estrategia, universo, ventana,
               descriptor, metricas=None, hiperparams=None, semilla=None,
               estado="success", etapa=None, nota=None, sha=None) -> dict:
    if estado not in ESTADOS:
        raise ValueError(f"estado desconocido: {estado!r} (usar {ESTADOS})")
    dedupe = config_hash(descriptor)
    ident = hashlib.sha256(json.dumps(
        [origen, etapa, estrategia, universo, ventana, str(fecha), dedupe],
        ensure_ascii=False, default=str).encode()).hexdigest()[:12]
    return {
        "id": f"{origen}:{estrategia}:{ident}",
        "fecha": str(fecha), "fuente": fuente, "origen": origen,
        "etapa": etapa, "estrategia": estrategia, "universo": universo,
        "ventana": ventana, "config": descriptor, "config_hash": dedupe,
        "dedupe_key": dedupe, "hiperparams": hiperparams or {},
        "semilla": semilla, "metricas": metricas or {}, "estado": estado,
        "git_sha": sha, "nota": nota,
    }


def load_registry(path=None) -> list[dict]:
    path = Path(path) if path else DEFAULT_PATH
    if not path.exists():
        return []
    out = []
    for linea in path.read_text().splitlines():
        linea = linea.strip()
        if linea:
            out.append(json.loads(linea))
    return out


def append_entries(entries, path=None) -> dict:
    """Append-only e idempotente por id: re-correr el backfill o la
    corrida semanal del mismo corte no duplica entradas."""
    path = Path(path) if path else DEFAULT_PATH
    existentes = {e["id"] for e in load_registry(path)}
    nuevas = [e for e in entries if e["id"] not in existentes]
    if nuevas:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a") as f:
            for e in nuevas:
                f.write(json.dumps(e, ensure_ascii=False, default=float)
                        + "\n")
    return {"agregadas": len(nuevas),
            "omitidas_ya_existian": len(entries) - len(nuevas),
            "total": len(existentes) + len(nuevas)}


def trial_entries(entries) -> list[dict]:
    """Primera entrada por dedupe_key: los ensayos distintos."""
    vistos, out = set(), []
    for e in entries:
        if e["dedupe_key"] not in vistos:
            vistos.add(e["dedupe_key"])
            out.append(e)
    return out


def count_trials(entries) -> int:
    return len(trial_entries(entries))


def trial_sharpe_var_daily(entries) -> float | None:
    """V de Bailey-López de Prado: varianza de los Sharpe DIARIOS entre
    ensayos distintos con Sharpe registrado (anual^2 / 252)."""
    sharpes = [e["metricas"]["sharpe"] for e in trial_entries(entries)
               if isinstance(e.get("metricas", {}).get("sharpe"),
                             (int, float))]
    if len(sharpes) < 2:
        return None
    import numpy as np
    return float(np.var(sharpes, ddof=1) / 252.0)


def registry_summary(entries) -> dict:
    trials = trial_entries(entries)
    por_origen, por_fuente = {}, {}
    for e in entries:
        por_origen[e["origen"]] = por_origen.get(e["origen"], 0) + 1
        por_fuente[e["fuente"]] = por_fuente.get(e["fuente"], 0) + 1
    trials_origen = {}
    for e in trials:
        trials_origen[e["origen"]] = trials_origen.get(e["origen"], 0) + 1
    sharpes = [e["metricas"]["sharpe"] for e in trials
               if isinstance(e.get("metricas", {}).get("sharpe"),
                             (int, float))]
    return {
        "n_entradas": len(entries), "n_ensayos": len(trials),
        "entradas_por_origen": por_origen,
        "ensayos_por_origen_primera_vez": trials_origen,
        "entradas_por_fuente": por_fuente,
        "n_ensayos_con_sharpe": len(sharpes),
        "var_sharpe_ensayos_diaria": trial_sharpe_var_daily(entries),
        "regla_conteo": "configuración distinta evaluada OOS "
                        "(dedupe_key); re-evaluaciones baseline/corte "
                        "no cuentan; fallidos/descartados sí; cota "
                        "inferior (exploración pre-registro no incluida)",
    }


def resolve_path(cfg: dict | None) -> Path:
    rel = ((cfg or {}).get("validation", {}) or {}).get(
        "registry_path", "reports/experiment_registry.jsonl")
    p = Path(rel)
    return p if p.is_absolute() else ROOT / p


def dsr_inputs(cfg: dict | None) -> dict | None:
    """N y V honestos desde el registro; None si no hay registro
    utilizable (el llamador cae al conteo legacy de config, etiquetado)."""
    entries = load_registry(resolve_path(cfg))
    if not entries:
        return None
    n = count_trials(entries)
    v = trial_sharpe_var_daily(entries)
    if n < 2 or v is None:
        return None
    return {"n_trials": n, "var_sharpe_diaria": v,
            "resumen": registry_summary(entries)}
