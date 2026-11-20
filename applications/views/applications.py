from django.http import HttpResponse
from django.views.decorators.http import require_POST


@require_POST
def quick_add(request):
    # Stub: Task 10 implements quick add.
    return HttpResponse(status=501)
