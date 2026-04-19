"""
ASGI config for Snapleaner_Ai_powered_Image_query_IRS project.

It exposes the ASGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/5.2/howto/deployment/asgi/
"""

import os

from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Snapleaner_Ai_powered_Image_query_IRS.settings')

application = get_asgi_application()
