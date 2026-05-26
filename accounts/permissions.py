from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from functools import wraps
from django.shortcuts import redirect


class PerfilRequiredMixin(LoginRequiredMixin):
    perfis_permitidos = []

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        if self.perfis_permitidos and request.user.perfil not in self.perfis_permitidos + ['admin']:
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)


def perfil_required(*perfis):
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('accounts:login')
            if request.user.perfil not in list(perfis) + ['admin']:
                raise PermissionDenied
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator
