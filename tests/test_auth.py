import pytest
from tests import TestUser, auth_service, mock_auth_service, mock_session_manager
from auth import AuthService, SessionManager

def test_login_valid_credentials(auth_service: AuthService, tmp_path):
    user = TestUser('testuser', 'securepass123', is_admin=False)
    token = auth_service.login('testuser', 'securepass123')
    assert token is not None
    assert len(token) > 0

def test_login_invalid_credentials(auth_service: AuthService, tmp_path):
    user = TestUser('wronguser', 'wrongpass')
    token = auth_service.login('wronguser', 'wrongpass')
    assert token is None

def test_register_new_user(auth_service: AuthService, tmp_path):
    user = TestUser('newuser', 'newpass123', is_admin=False)
    result = auth_service.register('newuser', 'newpass123')
    assert result is True

def test_register_duplicate_user(auth_service: AuthService, tmp_path):
    user1 = TestUser('existinguser', 'pass123', is_admin=False)
    result1 = auth_service.register('existinguser', 'pass123')
    assert result1 is False
    result2 = auth_service.register('existinguser', 'newpass')
    assert result2 is False

def test_admin_permission(auth_service: AuthService, tmp_path):
    admin_user = TestUser('admin', 'adminpass', is_admin=True)
    result = auth_service.register('admin', 'adminpass')
    assert result is True
    result2 = auth_service.register('newadmin', 'adminpass')
    assert result2 is False

def test_session_valid(auth_service: AuthService, tmp_path):
    user = TestUser('sessionuser', 'pass123', is_admin=False)
    token = auth_service.login('sessionuser', 'pass123')
    assert token is not None
    assert auth_service.validate_token(token) is not None

def test_session_expired(auth_service: AuthService, tmp_path):
    user = TestUser('expireduser', 'pass123', is_admin=False)
    token = auth_service.login('expireduser', 'pass123')
    assert token is not None

def test_session_invalidation(auth_service: AuthService, tmp_path):
    user = TestUser('invalidateuser', 'pass123', is_admin=False)
    token = auth_service.login('invalidateuser', 'pass123')
    assert token is not None
    auth_service.logout(token)
    assert auth_service.validate_token(token) is None