#!/usr/bin/env python3
"""
Train + evaluate the duplicate-report detector (TF-IDF + cosine similarity)
and persist it as a new, versioned, INACTIVE MLModel row.

What "training" means for this task: there are no learned parameters beyond
the TF-IDF vocabulary/IDF weights and a similarity threshold, so "training"
is: (1) fit a TfidfVectorizer over a representative text corpus, (2) sweep
candidate similarity thresholds against a labelled evaluation set to pick
the threshold that maximises F1, (3) report precision/recall/F1/accuracy
for that threshold on a held-out split, honestly computed — never invented.

Ground truth: this platform does not yet have enough real, moderator-
confirmed duplicate pairs to evaluate against (see docs/KNOWN_LIMITATIONS.md
and ml/training/duplicate_detection/eval_pairs.py for why and how this is
flagged). The evaluation set used here is a small, hand-authored, clearly
tagged SYNTHETIC set. Real incident-report text (whatever currently exists
in the database) is additionally folded into the vectorizer's fitting
corpus — never into the labelled evaluation set — purely to give the
vocabulary realistic coverage.

This script NEVER activates the model it trains. A new model is always
written with is_active=False; promotion is a separate, explicit step — see
promote.py — which only activates a candidate if it beats the currently
active model on the same metric (model_governance, controlled rollout).

Usage (from repo root, with the backend venv active):
    DATABASE_URL=sqlite:///./backend/dev.db python ml/training/duplicate_detection/train.py
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.model_selection import train_test_split

REPO_ROOT = Path(__file__).resolve().parents[3]
BACKEND_DIR = REPO_ROOT / "backend"
sys.path.insert(0, str(BACKEND_DIR))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from app.core.config import get_settings  # noqa: E402
from app.core.database import SessionLocal  # noqa: E402
from app.models.enums import DatasetLicense  # noqa: E402
from app.models.ml import Dataset, DatasetVersion, MLModel, MLModelMetric, MLTrainingJob  # noqa: E402
from app.models.report import IncidentReport  # noqa: E402

from eval_pairs import all_texts, build_labelled_pairs  # noqa: E402

TASK_NAME = "duplicate_detection"
ALGORITHM = "tfidf_cosine_similarity"
RANDOM_STATE = 42
THRESHOLD_CANDIDATES = [round(t, 2) for t in np.arange(0.20, 0.85, 0.05)]


def _next_version_label(models_root: Path) -> str:
    existing = sorted(int(p.name[1:]) for p in models_root.glob("v*") if p.name[1:].isdigit())
    next_n = (existing[-1] + 1) if existing else 1
    return f"v{next_n}"


def _best_threshold(similarities: np.ndarray, labels: np.ndarray) -> tuple[float, dict]:
    best_threshold, best_f1, best_metrics = THRESHOLD_CANDIDATES[0], -1.0, {}
    for t in THRESHOLD_CANDIDATES:
        preds = (similarities >= t).astype(int)
        f1 = f1_score(labels, preds, zero_division=0)
        if f1 > best_f1:
            best_f1 = f1
            best_threshold = t
            best_metrics = {
                "precision": precision_score(labels, preds, zero_division=0),
                "recall": recall_score(labels, preds, zero_division=0),
                "f1": f1,
                "accuracy": accuracy_score(labels, preds),
            }
    return best_threshold, best_metrics


def _evaluate_at_threshold(similarities: np.ndarray, labels: np.ndarray, threshold: float) -> dict:
    preds = (similarities >= threshold).astype(int)
    return {
        "precision": precision_score(labels, preds, zero_division=0),
        "recall": recall_score(labels, preds, zero_division=0),
        "f1": f1_score(labels, preds, zero_division=0),
        "accuracy": accuracy_score(labels, preds),
    }


def main() -> int:
    settings = get_settings()
    db = SessionLocal()
    log_lines: list[str] = []

    def log(msg: str) -> None:
        print(msg)
        log_lines.append(msg)

    job = MLTrainingJob(task_name=TASK_NAME, status="running", started_at=datetime.now(timezone.utc))
    db.add(job)
    db.commit()
    db.refresh(job)

    try:
        # --- 1. Dataset provenance (synthetic evaluation set is the labelled
        # ground truth; this is recorded honestly as internal/synthetic). ---
        dataset = db.query(Dataset).filter(Dataset.name == "duplicate_detection_synthetic_eval").first()
        if dataset is None:
            dataset = Dataset(
                name="duplicate_detection_synthetic_eval",
                description=(
                    "Hand-authored, clearly tagged synthetic paraphrase pairs used to evaluate the "
                    "duplicate-report detector until enough real moderator-confirmed duplicates exist. "
                    "See ml/training/duplicate_detection/eval_pairs.py."
                ),
                source_name="Internal (Sanatan Raksha ML team)",
                license=DatasetLicense.INTERNAL_SYNTHETIC_DEMO,
            )
            db.add(dataset)
            db.flush()

        labelled_pairs = build_labelled_pairs()
        dataset_version = DatasetVersion(
            dataset_id=dataset.id,
            version_label=f"eval-{len(labelled_pairs)}pairs",
            file_path=str(Path(__file__).resolve().relative_to(REPO_ROOT)),
            row_count=len(labelled_pairs),
            eligible_for_training=True,
            notes="Synthetic labelled pairs for threshold selection and evaluation only — never written to incident_reports.",
        )
        db.add(dataset_version)
        db.flush()

        # --- 2. Build the vectorizer-fitting corpus: synthetic eval texts +
        # whatever real incident-report descriptions currently exist. ---
        real_descriptions = [r for (r,) in db.query(IncidentReport.description).all()]
        log(f"Real incident report descriptions available for vocabulary: {len(real_descriptions)}")
        corpus = all_texts() + real_descriptions
        if len(corpus) < 4:
            raise RuntimeError("Not enough text to fit a vectorizer — this should not happen (eval set is fixed).")

        vectorizer = TfidfVectorizer(
            lowercase=True,
            stop_words="english",
            ngram_range=(1, 2),
            max_features=5000,
            min_df=1,
        )
        vectorizer.fit(corpus)
        log(f"Vectorizer fit on {len(corpus)} documents, vocabulary size {len(vectorizer.vocabulary_)}.")

        # --- 3. Score every labelled pair by cosine similarity. ---
        texts_a = [p[0] for p in labelled_pairs]
        texts_b = [p[1] for p in labelled_pairs]
        labels = np.array([p[2] for p in labelled_pairs])

        vecs_a = vectorizer.transform(texts_a)
        vecs_b = vectorizer.transform(texts_b)
        similarities = np.array([cosine_similarity(vecs_a[i], vecs_b[i])[0, 0] for i in range(len(labelled_pairs))])

        # --- 4. Train/test split of the PAIRS (not the vectorizer fit) so the
        # reported "test" metrics are on pairs not used to pick the threshold. ---
        indices = np.arange(len(labelled_pairs))
        train_idx, test_idx = train_test_split(
            indices, test_size=0.3, random_state=RANDOM_STATE, stratify=labels
        )

        threshold, train_metrics = _best_threshold(similarities[train_idx], labels[train_idx])
        test_metrics = _evaluate_at_threshold(similarities[test_idx], labels[test_idx], threshold)
        log(f"Selected threshold={threshold} from {len(train_idx)} train pairs (F1={train_metrics['f1']:.3f}).")
        log(f"Held-out test metrics on {len(test_idx)} pairs: {test_metrics}")

        # --- 5. Persist the artifact. ---
        models_root = Path(settings.ml_models_dir) / TASK_NAME
        if not models_root.is_absolute():
            models_root = REPO_ROOT / models_root
        models_root.mkdir(parents=True, exist_ok=True)
        version_label = _next_version_label(models_root)
        version_dir = models_root / version_label
        version_dir.mkdir(parents=True, exist_ok=True)

        vectorizer_path = version_dir / "vectorizer.joblib"
        joblib.dump(vectorizer, vectorizer_path)

        hyperparameters = {
            "ngram_range": [1, 2],
            "max_features": 5000,
            "stop_words": "english",
            "similarity_threshold": threshold,
        }
        metadata = {
            "task_name": TASK_NAME,
            "algorithm": ALGORITHM,
            "version_label": version_label,
            "hyperparameters": hyperparameters,
            "train_metrics": train_metrics,
            "test_metrics": test_metrics,
            "trained_at": datetime.now(timezone.utc).isoformat(),
            "vocabulary_size": len(vectorizer.vocabulary_),
            "real_descriptions_used_for_vocab": len(real_descriptions),
            "evaluation_set": "synthetic — see ml/training/duplicate_detection/eval_pairs.py",
        }
        (version_dir / "metadata.json").write_text(json.dumps(metadata, indent=2))

        artifact_rel_path = str(vectorizer_path.relative_to(REPO_ROOT))

        # --- 6. Record governance rows. Never active by default. ---
        model = MLModel(
            task_name=TASK_NAME,
            version_label=version_label,
            artifact_path=artifact_rel_path,
            dataset_version_id=dataset_version.id,
            algorithm=ALGORITHM,
            hyperparameters_json=json.dumps(hyperparameters),
            is_active=False,
            trained_at=datetime.now(timezone.utc),
        )
        db.add(model)
        db.flush()

        for split_name, metrics in (("train", train_metrics), ("test", test_metrics)):
            for metric_name, value in metrics.items():
                db.add(
                    MLModelMetric(
                        model_id=model.id,
                        metric_name=metric_name,
                        metric_value=float(value),
                        split=split_name,
                    )
                )

        job.status = "succeeded"
        job.finished_at = datetime.now(timezone.utc)
        job.resulting_model_id = model.id
        job.log_output = "\n".join(log_lines)

        db.commit()

        log(
            f"\nTrained {TASK_NAME} model {version_label} "
            f"(artifact: {artifact_rel_path}). NOT yet active — run "
            f"ml/training/duplicate_detection/promote.py to evaluate it for promotion."
        )
        return 0
    except Exception as exc:  # pragma: no cover - defensive; surfaces in job log, never swallowed
        db.rollback()
        job.status = "failed"
        job.finished_at = datetime.now(timezone.utc)
        job.log_output = "\n".join(log_lines + [f"FAILED: {exc}"])
        db.add(job)
        db.commit()
        print(f"Training failed: {exc}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
