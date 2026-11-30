"""HTTP routes, grouped by concern.

Plain functions registered on the app (no blueprint name prefixes),
so every endpoint name - and therefore every template url_for call -
is unchanged from the original monolith.
"""
from . import main_routes, auth_routes, admin_routes, attendance_routes


def register_routes(app):
    main_routes.register(app)
    auth_routes.register(app)
    admin_routes.register(app)
    attendance_routes.register(app)
