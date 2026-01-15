from app.routes import _get_request_args, client
from app.routes import _get_weather_or_404
from flask import Request
import pytest

def test_get_request_args(mocker):
    # Simuler une requête Flask avec des arguments
    mock_request = mocker.Mock(spec=Request)
    mock_request.args = {
        "lat": "48.8566",
        "lng": "2.3522",
        "d_start": "2024-01-01",
        "d_end": "2024-01-02",
        "params": "temperature_2m"
    }
    mocker.patch("flask.request", mock_request)

    # Appeler la fonction
    args = _get_request_args()

    # Vérifier le résultat
    assert args == {
        "lat": "48.8566",
        "lng": "2.3522",
        "d_start": "2024-01-01",
        "d_end": "2024-01-02",
        "params": "temperature_2m"
    }

def test_get_weather_or_404_success(mocker):
    # Simuler une réponse réussie de l'API
    mock_data = {
        "hourly": {"time": ["2024-01-01T00:00"], "temperature_2m": [10.0]}
    }
    mocker.patch.object(client, "fetch_weather_data", return_value=mock_data)

    # Arguments valides
    args = {
        "lat": "48.8566",
        "lng": "2.3522",
        "d_start": "2024-01-01",
        "d_end": "2024-01-02"
    }

    # Appeler la fonction
    data, error = _get_weather_or_404(args)

    # Vérifier le résultat
    assert data == mock_data
    assert error is None

def test_get_weather_or_404_missing_args():
    # Arguments manquants
    args = {"lat": "48.8566"}  # Il manque lng, d_start, d_end

    # Appeler la fonction
    data, error = _get_weather_or_404(args)

    # Vérifier l'erreur
    assert data is None
    assert error[1] == 400  # Code HTTP 400 (Bad Request)

def test_get_weather_or_404_api_error(mocker):
    # Simuler une erreur de l'API
    mocker.patch.object(
        client, "fetch_weather_data",
        side_effect=Exception("API Error")
    )

    args = {
        "lat": "48.8566",
        "lng": "2.3522",
        "d_start": "2024-01-01",
        "d_end": "2024-01-02"
    }

    # Appeler la fonction
    data, error = _get_weather_or_404(args)

    # Vérifier l'erreur
    assert data is None
    assert error[1] == 500  # Code HTTP 500 (Internal Server Error)
