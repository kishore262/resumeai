"""Uniform JSON error handling: every error response is {"error": {"code", "message", "fields"?}}."""
from flask import jsonify
from werkzeug.exceptions import HTTPException


class ApiError(Exception):
    def __init__(self, message, status=400, code="bad_request", fields=None):
        super().__init__(message)
        self.message = message
        self.status = status
        self.code = code
        self.fields = fields


def error_response(message, status, code, fields=None):
    body = {"error": {"code": code, "message": message}}
    if fields:
        body["error"]["fields"] = fields
    return jsonify(body), status


def register_error_handlers(app):
    @app.errorhandler(ApiError)
    def _api_error(err):
        return error_response(err.message, err.status, err.code, err.fields)

    @app.errorhandler(413)
    def _too_large(_err):
        mb = app.config["MAX_UPLOAD_MB"]
        return error_response(f"File is too large. Maximum size is {mb} MB.", 413, "file_too_large")

    @app.errorhandler(HTTPException)
    def _http(err):
        return error_response(err.description or err.name, err.code, err.name.lower().replace(" ", "_"))

    @app.errorhandler(Exception)
    def _unhandled(err):
        app.logger.exception("Unhandled error: %s", err)
        return error_response("An unexpected server error occurred.", 500, "server_error")
