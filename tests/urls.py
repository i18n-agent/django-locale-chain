"""Minimal URL configuration for tests."""

from django.http import HttpResponse

urlpatterns = []


def simple_view(request):
    """A trivial view for middleware integration tests."""
    return HttpResponse("OK")
