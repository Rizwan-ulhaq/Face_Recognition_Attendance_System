# Create an admin account:  python add_admin.py
from proface import create_app
from proface.extensions import db
from proface.models import Faculty
from proface.routes.auth_routes import hash_password

app = create_app()
with app.app_context():
    admin = Faculty(name="Admin", email="admin@dev.com",
                    password=hash_password("admin123"),
                    is_admin=True, approved=True)
    db.session.add(admin)
    db.session.commit()
    print("Admin added!")
