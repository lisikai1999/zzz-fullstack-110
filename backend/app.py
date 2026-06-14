"""Flask application entry point."""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import Flask
from flask_cors import CORS


def create_app():
    app = Flask(__name__)
    CORS(app)

    from api.routes_network import bp as network_bp
    from api.routes_solver import bp as solver_bp
    from api.routes_leak import bp as leak_bp
    from api.routes_pressure import bp as pressure_bp

    app.register_blueprint(network_bp)
    app.register_blueprint(solver_bp)
    app.register_blueprint(leak_bp)
    app.register_blueprint(pressure_bp)

    return app


if __name__ == '__main__':
    app = create_app()
    app.run(debug=True, host='0.0.0.0', port=5000)
