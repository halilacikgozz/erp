"""Run via Docker Compose stdin. Keep the database and uploaded files separate."""
import os
import secrets
import tempfile
import time
from wsgiref.simple_server import make_server

import django

os.environ["DJANGO_SETTINGS_MODULE"] = "core.settings"
django.setup()

from django.conf import settings
from django.contrib.auth.models import User
from django.core.management import call_command
from django.core.wsgi import get_wsgi_application
from django.db import connection

from core.models import MaterialLot, Order

password = os.environ["TEMP_BROWSER_PASS"]
if not password or connection.vendor != "postgresql":
    raise RuntimeError("Bu test ayrı bir PostgreSQL veritabanı gerektirir.")
original = connection.settings_dict["NAME"]
name = "test_browser_" + secrets.token_hex(12)
connection.settings_dict["TEST"]["NAME"] = name
connection.creation.create_test_db(verbosity=0, autoclobber=False)
if connection.settings_dict["NAME"] != name:
    raise RuntimeError("Test veritabanı doğrulanamadı.")
try:
    with tempfile.TemporaryDirectory() as temp:
        settings.MEDIA_ROOT = temp
        call_command("seed_demo")
        order = Order.objects.get(number="5444")
        MaterialLot.objects.create(material=order.product.recipe_lines.get().material, code="E2E", available=20)
        User.objects.create_superuser("test_user", password=password)
        with make_server("0.0.0.0", 18963, get_wsgi_application()) as server:
            server.timeout = 1
            print("Browser fixture ready", flush=True)
            end = time.monotonic() + 100
            while time.monotonic() < end:
                server.handle_request()
                req = order.requirements.first()
                if req and req.shortage == 0:
                    end = min(end, time.monotonic() + 32)
finally:
    connection.creation.destroy_test_db(old_database_name=original, verbosity=0)
    print("Test DB removed")
