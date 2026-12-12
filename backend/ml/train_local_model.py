"""Entrenamiento local del modelo predictivo comunitario (simulando Amazon SageMaker).

Genera un dataset sintético de 2.500 registros con variables de contexto barrial,
entrena clasificadores GradientBoostingClassifier (por pilar y categoría dominante)
y guarda el artefacto entrenado en `modelo_comunitario.joblib`.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score
from sklearn.model_selection import train_test_split

ML_DIR = Path(__file__).resolve().parent
DATASET_PATH = ML_DIR / "dataset_comunidad.csv"
MODEL_PATH = ML_DIR / "modelo_comunitario.joblib"

FEATURE_NAMES = [
    "temperatura",
    "lluvia",
    "hora_del_dia",
    "dia_semana",
    "dias_sin_contacto_mayor",
    "cierre_comercio_proximo",
    "solicitudes_abiertas",
]

PILLAR_TARGETS = {
    "Cuidado Mayor": "target_cuidado_mayor",
    "Mesa Compartida": "target_mesa_compartida",
    "Manos del Barrio": "target_manos_barrio",
}


def _sigmoid(x: np.ndarray) -> np.ndarray:
    """Calcula la función sigmoide de manera numéricamente estable."""
    clipped = np.clip(x, -30.0, 30.0)
    return 1.0 / (1.0 + np.exp(-clipped))


def generate_synthetic_dataset(n_samples: int = 2500, seed: int = 42) -> pd.DataFrame:
    """Genera el dataset sintético comunitario de `n_samples` registros."""
    rng = np.random.default_rng(seed)

    temperatura = np.round(rng.uniform(4.0, 34.0, size=n_samples), 1)
    lluvia = rng.binomial(1, 0.28, size=n_samples)
    hora_del_dia = rng.integers(7, 23, size=n_samples)
    dia_semana = rng.integers(0, 7, size=n_samples)  # 0=Lunes ... 6=Domingo
    dias_sin_contacto_mayor = rng.integers(0, 8, size=n_samples)

    # El cierre próximo ocurre con mucha mayor probabilidad entre 18:00 y 21:00 hrs.
    prob_cierre = np.where((hora_del_dia >= 18) & (hora_del_dia <= 21), 0.78, 0.12)
    cierre_comercio_proximo = rng.binomial(1, prob_cierre)
    solicitudes_abiertas = rng.integers(0, 11, size=n_samples)

    frio_extremo = np.maximum(0.0, (14.0 - temperatura) / 10.0)
    calor_extremo = np.maximum(0.0, (temperatura - 29.0) / 5.0)
    horario_cierre = ((hora_del_dia >= 18) & (hora_del_dia <= 21)).astype(float)
    horario_diurno = ((hora_del_dia >= 9) & (hora_del_dia <= 18)).astype(float)
    es_fin_semana = (dia_semana >= 5).astype(float)

    # Reglas log-odds realistas para los 3 pilares comunitarios
    score_cuidado_mayor = (
        -3.15
        + 2.25 * lluvia
        + 1.85 * frio_extremo
        + 1.25 * calor_extremo
        + 0.85 * dias_sin_contacto_mayor
        + 0.14 * solicitudes_abiertas
        + rng.normal(0.0, 0.55, size=n_samples)
    )

    score_mesa_compartida = (
        -3.55
        + 3.10 * cierre_comercio_proximo
        + 2.20 * horario_cierre
        + 0.12 * solicitudes_abiertas
        - 0.35 * lluvia
        + rng.normal(0.0, 0.55, size=n_samples)
    )

    score_manos_barrio = (
        -3.35
        + 2.35 * es_fin_semana
        + 1.35 * horario_diurno
        + 0.44 * solicitudes_abiertas
        + 0.95 * lluvia
        - 0.40 * horario_cierre
        + rng.normal(0.0, 0.55, size=n_samples)
    )

    prob_mayor = _sigmoid(score_cuidado_mayor)
    prob_mesa = _sigmoid(score_mesa_compartida)
    prob_manos = _sigmoid(score_manos_barrio)

    target_cuidado_mayor = (prob_mayor >= 0.5).astype(int)
    target_mesa_compartida = (prob_mesa >= 0.5).astype(int)
    target_manos_barrio = (prob_manos >= 0.5).astype(int)

    scores_stack = np.vstack([score_cuidado_mayor, score_mesa_compartida, score_manos_barrio])
    pillar_labels = np.array(["Cuidado Mayor", "Mesa Compartida", "Manos del Barrio"])
    categoria_dominante = pillar_labels[np.argmax(scores_stack, axis=0)]

    df = pd.DataFrame(
        {
            "temperatura": temperatura,
            "lluvia": lluvia,
            "hora_del_dia": hora_del_dia,
            "dia_semana": dia_semana,
            "dias_sin_contacto_mayor": dias_sin_contacto_mayor,
            "cierre_comercio_proximo": cierre_comercio_proximo,
            "solicitudes_abiertas": solicitudes_abiertas,
            "target_cuidado_mayor": target_cuidado_mayor,
            "target_mesa_compartida": target_mesa_compartida,
            "target_manos_barrio": target_manos_barrio,
            "categoria_dominante": categoria_dominante,
        }
    )
    return df


def train_and_save_model(
    n_samples: int = 2500,
    seed: int = 42,
    save_dataset: bool = True,
) -> dict[str, Any]:
    """Genera datos, valida calidad, entrena GradientBoostingClassifier y guarda artefactos."""
    ML_DIR.mkdir(parents=True, exist_ok=True)
    df = generate_synthetic_dataset(n_samples=n_samples, seed=seed)

    # Validación explícita de nulos antes del entrenamiento
    null_counts = int(df.isna().sum().sum())
    if null_counts > 0:
        raise ValueError(f"El dataset sintético contiene {null_counts} valores nulos inesperados.")

    if save_dataset:
        df.to_csv(DATASET_PATH, index=False, encoding="utf-8")

    X = df[FEATURE_NAMES].copy()
    y_dominant = df["categoria_dominante"].copy()

    # Split previo al ajuste de modelos para evitar fuga de información
    train_idx, test_idx = train_test_split(
        df.index,
        test_size=0.20,
        random_state=seed,
        stratify=y_dominant,
    )

    X_train, X_test = X.loc[train_idx], X.loc[test_idx]

    pillar_models: dict[str, GradientBoostingClassifier] = {}
    metrics: dict[str, dict[str, float]] = {}

    for pillar_name, target_col in PILLAR_TARGETS.items():
        y_train = df.loc[train_idx, target_col]
        y_test = df.loc[test_idx, target_col]

        clf = GradientBoostingClassifier(
            n_estimators=120,
            max_depth=4,
            learning_rate=0.08,
            random_state=seed,
        )
        clf.fit(X_train, y_train)

        preds = clf.predict(X_test)
        probs = clf.predict_proba(X_test)[:, 1]

        pillar_models[pillar_name] = clf
        metrics[pillar_name] = {
            "accuracy": round(float(accuracy_score(y_test, preds)), 4),
            "f1": round(float(f1_score(y_test, preds)), 4),
            "roc_auc": round(float(roc_auc_score(y_test, probs)), 4),
        }

    dominant_model = GradientBoostingClassifier(
        n_estimators=140,
        max_depth=4,
        learning_rate=0.08,
        random_state=seed,
    )
    dominant_model.fit(X_train, y_dominant.loc[train_idx])
    dom_preds = dominant_model.predict(X_test)
    metrics["categoria_dominante"] = {
        "accuracy": round(float(accuracy_score(y_dominant.loc[test_idx], dom_preds)), 4),
        "f1_macro": round(
            float(f1_score(y_dominant.loc[test_idx], dom_preds, average="macro")), 4
        ),
    }

    artifact = {
        "model_type": "GradientBoostingClassifier",
        "feature_names": FEATURE_NAMES,
        "pillar_models": pillar_models,
        "dominant_model": dominant_model,
        "metrics": metrics,
        "n_samples": len(df),
        "trained_at": datetime.now(timezone.utc).isoformat(),
    }

    joblib.dump(artifact, MODEL_PATH)
    return artifact


if __name__ == "__main__":
    resultado = train_and_save_model()
    print(f"Dataset guardado en: {DATASET_PATH} ({resultado['n_samples']} registros)")
    print(f"Modelo guardado en: {MODEL_PATH}")
    print("Métricas en conjunto de prueba (20%):")
    for clave, valores in resultado["metrics"].items():
        print(f"  - {clave}: {valores}")
