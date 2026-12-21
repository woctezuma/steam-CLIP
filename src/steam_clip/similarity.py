import warnings

import numpy as np


def load_features(features_path: str, app_ids_path: str) -> tuple[np.ndarray, list[str]]:
    features = np.load(features_path)
    with open(app_ids_path) as f:
        app_ids = [line.strip() for line in f if line.strip()]
    return features, app_ids


def normalize_features(features: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(features, axis=1, keepdims=True)
    norms = np.where(norms == 0, 1.0, norms)
    return features / norms


def compute_clip_features(
    image_paths: list[str],
    model,
    preprocess,
    device: str | None = None,
    batch_size: int = 64,
    skip_errors: bool = False,
) -> np.ndarray:
    if len(image_paths) == 0:
        raise ValueError("image_paths must contain at least one image path")

    import torch
    from PIL import Image

    if device is None:
        device = "cuda" if torch.cuda.is_available() else "cpu"

    all_features = []
    with torch.no_grad():
        for i in range(0, len(image_paths), batch_size):
            batch_paths = image_paths[i : i + batch_size]
            images = []
            for p in batch_paths:
                try:
                    image = preprocess(Image.open(p).convert("RGB"))
                except Exception as e:
                    if not skip_errors:
                        raise
                    warnings.warn(f"Skipping image {p!r}: {e}", stacklevel=2)
                else:
                    images.append(image)
            if len(images) == 0:
                continue
            batch = torch.stack(images).to(device)
            features = model.encode_image(batch)
            features /= features.norm(dim=-1, keepdim=True)
            all_features.append(features.cpu().numpy())

    if len(all_features) == 0:
        raise ValueError("None of the images could be loaded")

    return np.vstack(all_features)


def find_most_similar(
    query_features: np.ndarray,
    database_features: np.ndarray,
    top_k: int = 10,
) -> tuple[np.ndarray, np.ndarray]:
    q = normalize_features(query_features)
    db = normalize_features(database_features)
    similarity = q @ db.T
    top_k = min(top_k, similarity.shape[1])
    indices = np.argsort(-similarity, axis=1)[:, :top_k]
    scores = np.take_along_axis(similarity, indices, axis=1)
    return indices, scores


def find_unique_games(
    features: np.ndarray,
    top_k: int = 1,
) -> tuple[np.ndarray, np.ndarray]:
    normalized = normalize_features(features)
    similarity = normalized @ normalized.T
    np.fill_diagonal(similarity, -np.inf)
    indices = np.argsort(-similarity, axis=1)[:, :top_k]
    scores = np.take_along_axis(similarity, indices, axis=1)
    uniqueness = scores[:, 0]
    order = np.argsort(uniqueness)
    return order, uniqueness[order]
