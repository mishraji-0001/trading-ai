"""CORS configuration."""
from flask_cors import CORS

cors_config = {
    "origins": ["http://localhost:5000", "http://127.0.0.1:5000"],
    "methods": ["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],
    "allow_headers": ["Content-Type", "Authorization", "X-CSRF-Token"],
    "expose_headers": ["Content-Type", "X-Total-Count"],
    "supports_credentials": True,
    "max_age": 3600
}


def configure_cors(app):
    """Configure CORS for Flask app."""
    CORS(app, resources={
        r"/api/*": cors_config,
        r"/": cors_config
    })
