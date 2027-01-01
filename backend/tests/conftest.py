import pytest

from app import create_app
from app.config import TestConfig
from app.extensions import db
from app.models import User, Profile, Category, Place
from app.utils.security import hash_password


@pytest.fixture
def app():
    application = create_app(TestConfig)
    with application.app_context():
        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def _create_user(username, email, password, role="student"):
    user = User(
        username=username,
        email=email,
        password_hash=hash_password(password),
        role=role,
    )
    db.session.add(user)
    db.session.flush()
    db.session.add(Profile(user_id=user.id))
    db.session.commit()
    return user


@pytest.fixture
def student(app):
    return _create_user("jane_doe", "jane@campuspulse.com", "student-pass")


@pytest.fixture
def other_student(app):
    return _create_user("john_smith", "john@campuspulse.com", "student-pass")


@pytest.fixture
def admin(app):
    return _create_user("admin", "admin@campuspulse.com", "admin-pass", role="admin")


@pytest.fixture
def category(app):
    category = Category(name="Cafeteria", icon="utensils", description="Places to eat")
    db.session.add(category)
    db.session.commit()
    return category


@pytest.fixture
def approved_place(app, category, student):
    place = Place(
        name="Java House",
        description="Campus coffee shop",
        address="Main Gate",
        category_id=category.id,
        submitted_by=student.id,
        status="Approved",
    )
    db.session.add(place)
    db.session.commit()
    return place


@pytest.fixture
def pending_place(app, category, student):
    place = Place(
        name="Sunrise Hostel",
        description="Off-campus housing",
        category_id=category.id,
        submitted_by=student.id,
        status="Pending",
    )
    db.session.add(place)
    db.session.commit()
    return place


def login(client, username, password):
    response = client.post("/api/auth/login", json={"username": username, "password": password})
    assert response.status_code == 200, response.get_json()
    return response.get_json()["access_token"]


def auth_header(token):
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def student_token(client, student):
    return login(client, "jane_doe", "student-pass")


@pytest.fixture
def other_token(client, other_student):
    return login(client, "john_smith", "student-pass")


@pytest.fixture
def admin_token(client, admin):
    return login(client, "admin", "admin-pass")
