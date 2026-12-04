from django.core.exceptions import ObjectDoesNotExist
from rest_framework.response import Response
from rest_framework.views import exception_handler


def handler(exc, context):
    if isinstance(exc, ObjectDoesNotExist):
        return Response({"detail": "not_found"}, status=404)
    if isinstance(exc, (KeyError, ValueError)):
        return Response({"detail": "invalid_request"}, status=400)
    return exception_handler(exc, context)
