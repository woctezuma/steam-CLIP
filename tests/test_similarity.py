import numpy as np
import pytest
from PIL import Image

from steam_clip.similarity import (
    compute_clip_features,
    find_most_similar,
    find_unique_games,
    load_features,
    normalize_features,
)


def test_load_features(tmp_path):
    features = np.array([[1.0, 2.0], [3.0, 4.0]])
    features_path = tmp_path / "features.npy"
    app_ids_path = tmp_path / "app_ids.txt"
    np.save(features_path, features)
    app_ids_path.write_text("10\n20\n\n30\n")

    loaded_features, app_ids = load_features(str(features_path), str(app_ids_path))

    np.testing.assert_array_equal(loaded_features, features)
    assert app_ids == ["10", "20", "30"]


def test_normalize_features():
    features = np.array([[3.0, 4.0], [0.0, 0.0]])

    normalized = normalize_features(features)

    np.testing.assert_allclose(normalized[0], [0.6, 0.8])
    np.testing.assert_array_equal(normalized[1], [0.0, 0.0])
    norms = np.linalg.norm(normalized, axis=1)
    np.testing.assert_allclose(norms[0], 1.0)


def test_find_most_similar():
    query = np.array([[1.0, 0.0]])
    database = np.array([[1.0, 0.0], [0.0, 1.0], [1.0, 1.0]])

    indices, scores = find_most_similar(query, database, top_k=2)

    assert indices.shape == (1, 2)
    np.testing.assert_array_equal(indices[0], [0, 2])
    np.testing.assert_allclose(scores[0], [1.0, 1.0 / np.sqrt(2.0)])


def test_find_most_similar_clamps_top_k():
    query = np.array([[1.0, 0.0]])
    database = np.array([[1.0, 0.0], [0.0, 1.0]])

    indices, scores = find_most_similar(query, database, top_k=10)

    assert indices.shape == (1, 2)
    assert scores.shape == (1, 2)


def test_find_unique_games():
    features = np.array([[1.0, 0.0], [0.0, 1.0], [1.0, 0.0]])

    order, uniqueness = find_unique_games(features, top_k=1)

    assert order.shape == (3,)
    assert uniqueness.shape == (3,)
    np.testing.assert_allclose(uniqueness, np.sort(uniqueness))
    assert order[0] == 1
    assert uniqueness[0] == pytest.approx(0.0)
    assert set(order[1:]) == {0, 2}


def test_compute_clip_features_rejects_empty_input():
    with pytest.raises(ValueError, match="at least one image"):
        compute_clip_features([], model=None, preprocess=None)


class FakeModel:
    def encode_image(self, batch):
        return batch


def fake_preprocess(image):
    import torch

    pixels = np.asarray(image, dtype=np.float32)
    return torch.tensor([pixels.mean(), 1.0])


def make_image(path, color):
    Image.new("RGB", (8, 8), color).save(path)


def test_compute_clip_features(tmp_path):
    pytest.importorskip("torch")
    paths = []
    for i, color in enumerate([(255, 0, 0), (0, 255, 0), (0, 0, 255)]):
        path = tmp_path / f"{i}.jpg"
        make_image(path, color)
        paths.append(str(path))

    features = compute_clip_features(
        paths, FakeModel(), fake_preprocess, device="cpu", batch_size=2
    )

    assert features.shape == (3, 2)
    norms = np.linalg.norm(features, axis=1)
    np.testing.assert_allclose(norms, np.ones(3))


def test_compute_clip_features_raises_on_unreadable_image(tmp_path):
    pytest.importorskip("torch")
    good_path = tmp_path / "good.jpg"
    make_image(good_path, (255, 0, 0))
    bad_path = tmp_path / "bad.jpg"
    bad_path.write_text("not an image")

    with pytest.raises(Exception):
        compute_clip_features(
            [str(good_path), str(bad_path)],
            FakeModel(),
            fake_preprocess,
            device="cpu",
        )


def test_compute_clip_features_skip_errors(tmp_path):
    pytest.importorskip("torch")
    good_path = tmp_path / "good.jpg"
    make_image(good_path, (255, 0, 0))
    bad_path = tmp_path / "bad.jpg"
    bad_path.write_text("not an image")

    with pytest.warns(UserWarning, match="Skipping image"):
        features = compute_clip_features(
            [str(good_path), str(bad_path)],
            FakeModel(),
            fake_preprocess,
            device="cpu",
            skip_errors=True,
        )

    assert features.shape == (1, 2)


def test_compute_clip_features_skip_errors_all_bad(tmp_path):
    pytest.importorskip("torch")
    bad_path = tmp_path / "bad.jpg"
    bad_path.write_text("not an image")

    with pytest.warns(UserWarning, match="Skipping image"):
        with pytest.raises(ValueError, match="None of the images"):
            compute_clip_features(
                [str(bad_path)],
                FakeModel(),
                fake_preprocess,
                device="cpu",
                skip_errors=True,
            )
