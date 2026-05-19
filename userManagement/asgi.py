"""
ASGI config for userManagement project.

It exposes the ASGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/5.1/howto/deployment/asgi/
"""

# import os

# from django.core.asgi import get_asgi_application

# os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'userManagement.settings')

# application = get_asgi_application()


import os

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'userManagement.settings')

import django
django.setup()   # ✅ VERY IMPORTANT

from channels.routing import ProtocolTypeRouter, URLRouter
from django.core.asgi import get_asgi_application
from channels.auth import AuthMiddlewareStack

from channels.auth import AuthMiddlewareStack
from channels.sessions import SessionMiddlewareStack

import user.routing

application = ProtocolTypeRouter({   #It acts as a traffic controller. "Is this HTTP? Go to Django. Is this a WebSocket? Go to Channels."
    "http": get_asgi_application(),

    "websocket": SessionMiddlewareStack(
        AuthMiddlewareStack(
            URLRouter(
                user.routing.websocket_urlpatterns
            )
        )
    ),
})







