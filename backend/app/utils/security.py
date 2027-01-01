from werkzeug.security import generate_password_hash, check_password_hash


def hash_password(password):
    # Werkzeug's default is salted scrypt, which is appropriate for password storage.
    return generate_password_hash(password)


def verify_password(password_hash, password):
    return check_password_hash(password_hash, password)
