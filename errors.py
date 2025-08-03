from werkzeug.exceptions import HTTPException
from flask import jsonify

class HttpError(HTTPException):
    def __init__(self, status_code: int, message: str):
        self.code = status_code
        self.description = message
        super().__init__(description=message)

def register_error_handlers(app):
    @app.errorhandler(HttpError)
    def handle_http_error(err: HttpError):
        response = jsonify({"status": "error", "message": err.description})
        response.status_code = err.code
        return response

    @app.errorhandler(404)
    def handle_not_found(err):
        return jsonify({"status": "error", "message": "Not found"}), 404

    @app.errorhandler(400)
    def handle_bad_request(err):
        return (
            jsonify(
                {"status": "error", "message": getattr(err, "description", "Bad request")}
            ),
            400,
        )
