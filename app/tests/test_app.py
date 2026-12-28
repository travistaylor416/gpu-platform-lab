import pytest

from main import create_app
from model import ModelLoadError, load_model


@pytest.fixture
def client():
    return create_app().test_client()


@pytest.mark.parametrize(
    "text,label",
    [
        ("GPU 3 reports Xid 79 and NVLink errors", "gpu"),
        ("Switch port is down, replaced the optic", "network"),
        ("PSU 2 failed on the PDU B side", "power"),
        ("Please update my badge photo", "other"),
    ],
)
def test_predict(client, text, label):
    r = client.post("/predict", json={"text": text})
    assert r.status_code == 200
    assert r.get_json()["label"] == label


@pytest.mark.parametrize("body", [{}, {"text": ""}, {"text": 5}, {"text": "x" * 5001}, ["text"]])
def test_bad_input_is_rejected(client, body):
    assert client.post("/predict", json=body).status_code == 400


def test_health_and_readiness(client):
    assert client.get("/healthz").status_code == 200
    assert client.get("/readyz").get_json()["model"] == "keyword-v1"


def test_metrics_are_exposed(client):
    client.post("/predict", json={"text": "fan failure"})
    body = client.get("/metrics").get_data(as_text=True)
    assert 'model_api_requests_total{status="200"}' in body
    assert "model_api_request_duration_seconds_bucket" in body


def test_injected_errors_return_500():
    client = create_app(error_rate=1.0).test_client()
    assert client.post("/predict", json={"text": "fan"}).status_code == 500


def test_missing_model_blocks_startup():
    with pytest.raises(ModelLoadError):
        load_model("/does/not/exist")
