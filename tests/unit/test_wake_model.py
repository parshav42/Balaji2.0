import pytest


def test_synthetic_classifier_training_and_inference(tmp_path):
    np = pytest.importorskip("numpy")
    from balaji.wake_model import WINDOW, LinearWake, train

    t = np.arange(WINDOW) / 16000
    samples = [(np.sin(2 * np.pi * hz * t) * 10000).astype(np.int16) for hz in [400, 420, 3500, 3600]]
    path = tmp_path / "synthetic.npz"
    train(samples, [1, 1, 0, 0], path)
    model = LinearWake(path)
    scores = []
    for clip in (samples[0], samples[2]):
        model.reset()
        for frame in clip.reshape(-1, 1280):
            score = model.predict(frame)["wake"]
        scores.append(score)
    assert scores[0] > scores[1]
