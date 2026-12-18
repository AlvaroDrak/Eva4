from django.db.models.deletion import ProtectedError
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler


def custom_exception_handler(exc, context):
    """
    Manejador global de excepciones para garantizar respuestas JSON semánticas.
    Captura ProtectedError (on_delete=models.PROTECT) y responde 409 Conflict.
    """
    if isinstance(exc, ProtectedError):
        return Response(
            {
                'detail': (
                    'No se puede eliminar este registro porque existen '
                    'órdenes de trabajo asociadas (integridad referencial PROTECT).'
                )
            },
            status=status.HTTP_409_CONFLICT,
        )

    return exception_handler(exc, context)
