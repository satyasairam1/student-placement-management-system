"""ASGI config for Student Placement Management System."""
import os
from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'placement_project.settings')
application = get_asgi_application()
