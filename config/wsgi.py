"""
WSGI config for Inventory Management System.

Exposes the WSGI callable as a module-level variable named ``application``.
Used by synchronous WSGI servers (e.g. Gunicorn, uWSGI).

https://docs.djangoproject.com/en/4.2/howto/deployment/wsgi/
"""

import os
from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.production")

application = get_wsgi_application()
