"""Role-based access control decorators."""
from functools import wraps
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect


def role_required(*allowed_roles):
    """Restrict view access to authenticated users whose role matches allowed_roles."""

    def decorator(view_func):
        @login_required
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            user = request.user
            user_role = 'admin' if user.is_superuser else getattr(user, 'role', None)
            if user_role in allowed_roles:
                return view_func(request, *args, **kwargs)
            messages.error(request, 'You do not have permission to access that page.')
            return redirect('placement:dashboard_redirect')

        return _wrapped

    return decorator
