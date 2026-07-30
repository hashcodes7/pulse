"""
Authentication — stdlib-only (PBKDF2 via hashlib), no extra dependency to
install. Two roles: 'submitter' (can log checks) and 'admin' (submitter
permissions plus the Admin: * pages). Self-service sign-up creates a
'submitter' account; promotion to 'admin' happens on the Admin: users page.
"""

import hashlib
import os
import secrets

import db
import config
import validators

ROLES = ["submitter", "admin"]


def _hash_password(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), 200_000).hex()


def create_account(username, password, display_name="", role="submitter"):
    username = validators.validate_username(username)
    password = validators.validate_password(password)
    display_name = validators.validate_display_name(display_name) if display_name else username
    if role not in ROLES:
        raise ValueError("Invalid role specified.")
    salt = secrets.token_hex(16)
    password_hash = _hash_password(password, salt)
    db.create_user(username, display_name, password_hash, salt, role=role)


def verify_login(username, password):
    username = username.strip().lower()
    user = db.get_user(username)
    if not user or not user["active"]:
        return None
    if _hash_password(password, user["salt"]) != user["password_hash"]:
        return None
    return {"username": user["username"], "display_name": user["display_name"], "role": user["role"]}


def ensure_bootstrap_admin():
    """First run only: if there are no users at all, create one admin account
    from env vars (or the documented defaults) so someone can log in and start
    granting access — otherwise it's a chicken-and-egg problem."""
    if db.count_users() > 0:
        return
    username = config.BOOTSTRAP_ADMIN_USER
    password = config.BOOTSTRAP_ADMIN_PASSWORD
    try:
        create_account(username, password, display_name="Admin", role="admin")
    except ValueError:
        pass
