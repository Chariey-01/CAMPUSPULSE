def register_error_handlers(app):
    @app.errorhandler(404)
    def not_found(error):
        return {"error": "resource not found"}, 404

    @app.errorhandler(405)
    def method_not_allowed(error):
        return {"error": "method not allowed"}, 405

    @app.errorhandler(413)
    def payload_too_large(error):
        return {"error": "request body is too large"}, 413

    @app.errorhandler(429)
    def ratelimit_handler(error):
        return {"error": "too many requests, please try again later"}, 429

    @app.errorhandler(500)
    def internal_server_error(error):
        return {"error": "an unexpected error occurred"}, 500
