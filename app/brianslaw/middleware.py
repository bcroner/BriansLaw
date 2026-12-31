from django.conf import settings


class PrivatePages:
    """No page may be cached, framed or load anything from another site."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        response["Cache-Control"] = "no-store"
        response["Content-Security-Policy"] = (
            "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'"
        )
        return response


def side(request):
    return {"side": settings.SIDE, "demo": settings.DEBUG}
