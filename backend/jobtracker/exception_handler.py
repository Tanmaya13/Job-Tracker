from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler

from jobtracker.constants import DEFAULT_EXCEPTION_MESSAGE
from jobtracker.errors import report_error


def first_error_message(data, key=""):
    """Walk dicts and lists for the first error string; prefix it with its field name if any."""
    if isinstance(data, str):
        return f"{key}: {data}" if key and key not in ("detail", "non_field_errors") else data
    if isinstance(data, dict):
        for child_key, child in data.items():
            found = first_error_message(child, str(child_key))
            if found:
                return found
    elif isinstance(data, (list, tuple)):
        for item in data:
            found = first_error_message(item, key)
            if found:
                return found
    return ""


def custom_exception_handler(exc, context):
    """Every error answers {"message", "error"}; 401/403/404 keep their status codes."""
    response = exception_handler(exc, context)

    if response is None:
        # Unexpected failure: answered as 400 (the frontend has no 500 screen), details only in the log.
        return Response({"message": DEFAULT_EXCEPTION_MESSAGE, "error": report_error(exc)},
                        status=status.HTTP_400_BAD_REQUEST)

    if response.status_code == status.HTTP_400_BAD_REQUEST:
        data = response.data
        response.data = {"message": first_error_message(data) or "Something went wrong", "error": data}
    elif isinstance(response.data, dict) and "detail" in response.data:
        response.data["message"] = str(response.data.pop("detail"))
    return response
