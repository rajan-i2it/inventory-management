"""
ASGI config for Inventory Management System.

Exposes the ASGI callable as a module-level variable named ``application``.
Used by asynchronous ASGI servers (e.g. Uvicorn, Daphne).

https://docs.djangoproject.com/en/4.2/howto/deployment/asgi/
"""

import os
from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.production")

application = get_asgi_application()
