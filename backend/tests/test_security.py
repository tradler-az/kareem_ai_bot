"""
KAREEM AI — Security & Authentication Tests
Unit tests for security/auth module.
"""

import pytest
import time
from unittest.mock import patch, MagicMock

from security.auth import (
    hash_password,
    verify_password,
    validate_password_strength,
    create_access_token,
    create_refresh_token,
    decode_token,
    PIIDetector,
    RateLimiter,
    User,
    UserRole,
)


class TestPasswordHashing:
    """Test suite for password hashing functions."""

    def test_hash_password(self):
        """Test password hashing produces a valid hash."""
        password = "SecurePass123!"
        hashed = hash_password(password)
        
        assert hashed is not None
        assert hashed != password
        assert len(hashed) > 50  # bcrypt hashes are long

    def test_verify_password_correct(self):
        """Test password verification with correct password."""
        password = "SecurePass123!"
        hashed = hash_password(password)
        
        assert verify_password(password, hashed) is True

    def test_verify_password_incorrect(self):
        """Test password verification with incorrect password."""
        password = "SecurePass123!"
        wrong_password = "WrongPassword456!"
        hashed = hash_password(password)
        
        assert verify_password(wrong_password, hashed) is False

    def test_verify_password_empty(self):
        """Test password verification with empty password."""
        password = "SecurePass123!"
        hashed = hash_password(password)
        
        assert verify_password("", hashed) is False


class TestPasswordValidation:
    """Test suite for password strength validation."""

    def test_valid_password(self):
        """Test that valid password passes validation."""
        password = "SecurePass123!"
        issues = validate_password_strength(password)
        
        assert issues == []

    def test_password_too_short(self):
        """Test password that is too short."""
        password = "Short1!"
        issues = validate_password_strength(password)
        
        assert "At least 8 characters required" in issues

    def test_password_no_uppercase(self):
        """Test password without uppercase letter."""
        password = "lowercase123!"
        issues = validate_password_strength(password)
        
        assert "At least one uppercase letter required" in issues

    def test_password_no_digit(self):
        """Test password without digit."""
        password = "NoDigits!!!"
        issues = validate_password_strength(password)
        
        assert "At least one digit required" in issues

    def test_password_no_special(self):
        """Test password without special character."""
        password = "NoSpecial123"
        issues = validate_password_strength(password)
        
        assert "At least one special character required" in issues

    def test_password_multiple_issues(self):
        """Test password with multiple validation issues."""
        password = "weak"
        issues = validate_password_strength(password)
        
        assert len(issues) >= 2
        assert "At least 8 characters required" in issues
        assert "At least one uppercase letter required" in issues

    def test_password_minimum_valid(self):
        """Test minimum valid password."""
        password = "Ab1!abcd"
        issues = validate_password_strength(password)
        
        assert issues == []


class TestJWT:
    """Test suite for JWT token functions."""

    def test_create_access_token(self):
        """Test access token creation."""
        user = User(
            id="test-user-123",
            email="test@example.com",
            username="testuser",
            role=UserRole.USER,
            is_active=True,
        )
        
        token = create_access_token(user)
        
        assert token is not None
        assert isinstance(token, str)
        assert len(token) > 0

    def test_create_refresh_token(self):
        """Test refresh token creation."""
        user_id = "test-user-123"
        
        token = create_refresh_token(user_id)
        
        assert token is not None
        assert isinstance(token, str)

    def test_decode_access_token(self):
        """Test access token decoding."""
        user = User(
            id="test-user-123",
            email="test@example.com",
            username="testuser",
            role=UserRole.USER,
            is_active=True,
        )
        
        token = create_access_token(user)
        payload = decode_token(token)
        
        assert payload["sub"] == "test-user-123"
        assert payload["email"] == "test@example.com"
        assert payload["role"] == "user"
        assert payload["type"] == "access"

    def test_decode_refresh_token(self):
        """Test refresh token decoding."""
        user_id = "test-user-123"
        
        token = create_refresh_token(user_id)
        payload = decode_token(token)
        
        assert payload["sub"] == user_id
        assert payload["type"] == "refresh"

    def test_decode_invalid_token(self):
        """Test decoding invalid token."""
        with pytest.raises(Exception):  # jwt.InvalidTokenError
            decode_token("invalid-token")

    def test_token_contains_expected_fields(self):
        """Test that token contains all expected fields."""
        user = User(
            id="test-user-123",
            email="test@example.com",
            username="testuser",
            role=UserRole.ADMIN,
            is_active=True,
        )
        
        token = create_access_token(user)
        payload = decode_token(token)
        
        assert "sub" in payload
        assert "email" in payload
        assert "role" in payload
        assert "exp" in payload
        assert "iat" in payload
        assert "jti" in payload
        assert "type" in payload


class TestPIIDetector:
    """Test suite for PII detection."""

    def test_detect_email(self):
        """Test email detection."""
        detector = PIIDetector()
        text = "Contact me at john.doe@example.com"
        
        result = detector.scan(text)
        
        assert "email" in result
        assert result["email"] == 1

    def test_detect_multiple_emails(self):
        """Test multiple email detection."""
        detector = PIIDetector()
        text = "Email john@example.com and jane@example.com"
        
        result = detector.scan(text)
        
        assert result["email"] == 2

    def test_detect_phone(self):
        """Test phone number detection."""
        detector = PIIDetector()
        text = "Call me at 555-123-4567"
        
        result = detector.scan(text)
        
        assert "phone" in result
        assert result["phone"] == 1

    def test_detect_ssn(self):
        """Test SSN detection."""
        detector = PIIDetector()
        text = "My SSN is 123-45-6789"
        
        result = detector.scan(text)
        
        assert "ssn" in result
        assert result["ssn"] == 1

    def test_detect_credit_card(self):
        """Test credit card detection."""
        detector = PIIDetector()
        text = "Card: 4532-1234-5678-9012"
        
        result = detector.scan(text)
        
        assert "credit_card" in result
        assert result["credit_card"] == 1

    def test_detect_ip_address(self):
        """Test IP address detection."""
        detector = PIIDetector()
        text = "Server IP: 192.168.1.1"
        
        result = detector.scan(text)
        
        assert "ip_address" in result
        assert result["ip_address"] == 1

    def test_detect_multiple_pii(self):
        """Test detection of multiple PII types."""
        detector = PIIDetector()
        text = """
        Name: John Doe
        Email: john@example.com
        Phone: 555-123-4567
        SSN: 123-45-6789
        Card: 4532-1234-5678-9012
        IP: 192.168.1.1
        """
        
        result = detector.scan(text)
        
        assert "email" in result
        assert "phone" in result
        assert "ssn" in result
        assert "credit_card" in result
        assert "ip_address" in result

    def test_detect_no_pii(self):
        """Test text without PII."""
        detector = PIIDetector()
        text = "This is a normal text without any personal information."
        
        result = detector.scan(text)
        
        assert result == {}

    def test_redact_email(self):
        """Test email redaction."""
        detector = PIIDetector()
        text = "Email john@example.com please"
        
        redacted = detector.redact(text)
        
        assert "[EMAIL]" in redacted
        assert "john@example.com" not in redacted

    def test_redact_phone(self):
        """Test phone redaction."""
        detector = PIIDetector()
        text = "Call 555-123-4567"
        
        redacted = detector.redact(text)
        
        assert "[PHONE]" in redacted

    def test_redact_ssn(self):
        """Test SSN redaction."""
        detector = PIIDetector()
        text = "SSN: 123-45-6789"
        
        redacted = detector.redact(text)
        
        assert "[SSN]" in redacted

    def test_redact_credit_card(self):
        """Test credit card redaction."""
        detector = PIIDetector()
        text = "Card: 4532-1234-5678-9012"
        
        redacted = detector.redact(text)
        
        assert "[CARD]" in redacted

    def test_redact_all_pii(self):
        """Test redacting all PII types."""
        detector = PIIDetector()
        text = """
        Email: john@example.com
        Phone: 555-123-4567
        SSN: 123-45-6789
        Card: 4532-1234-5678-9012
        IP: 192.168.1.1
        """
        
        redacted = detector.redact(text)
        
        assert "[EMAIL]" in redacted
        assert "[PHONE]" in redacted
        assert "[SSN]" in redacted
        assert "[CARD]" in redacted
        assert "[IP]" in redacted
        assert "john@example.com" not in redacted
        assert "555-123-4567" not in redacted


class TestRateLimiter:
    """Test suite for rate limiter."""

    def test_rate_limiter_allows_first_request(self):
        """Test that first request is allowed."""
        limiter = RateLimiter(max_requests=5, window_seconds=60)
        
        assert limiter.is_allowed("user1") is True

    def test_rate_limiter_allows_within_limit(self):
        """Test requests within limit are allowed."""
        limiter = RateLimiter(max_requests=5, window_seconds=60)
        
        # First 5 requests should be allowed
        for i in range(5):
            assert limiter.is_allowed("user1") is True

    def test_rate_limiter_blocks_over_limit(self):
        """Test that requests over limit are blocked."""
        limiter = RateLimiter(max_requests=5, window_seconds=60)
        
        # First 5 requests allowed
        for i in range(5):
            limiter.is_allowed("user1")
        
        # 6th request should be blocked
        assert limiter.is_allowed("user1") is False

    def test_rate_limiter_separate_users(self):
        """Test that rate limits are per-user."""
        limiter = RateLimiter(max_requests=2, window_seconds=60)
        
        # User 1 at limit
        limiter.is_allowed("user1")
        limiter.is_allowed("user1")
        
        # User 2 should still be allowed
        assert limiter.is_allowed("user2") is True
        assert limiter.is_allowed("user2") is True

    def test_rate_limiter_window_reset(self):
        """Test that rate limit resets after window."""
        limiter = RateLimiter(max_requests=2, window_seconds=1)
        
        # Exhaust limit
        limiter.is_allowed("user1")
        limiter.is_allowed("user1")
        assert limiter.is_allowed("user1") is False
        
        # Wait for window to expire
        time.sleep(1.1)
        
        # Should be allowed again
        assert limiter.is_allowed("user1") is True


class TestUserRole:
    """Test suite for user roles."""

    def test_user_role_values(self):
        """Test that all user roles have correct values."""
        assert UserRole.ADMIN.value == "admin"
        assert UserRole.POWER_USER.value == "power_user"
        assert UserRole.USER.value == "user"
        assert UserRole.READONLY.value == "readonly"
        assert UserRole.GUEST.value == "guest"

    def test_user_model(self):
        """Test User model creation."""
        user = User(
            id="test-123",
            email="test@example.com",
            username="testuser",
            role=UserRole.USER,
            is_active=True,
        )
        
        assert user.id == "test-123"
        assert user.email == "test@example.com"
        assert user.username == "testuser"
        assert user.role == UserRole.USER
        assert user.is_active is True


# Mark all tests as unit and security tests
pytestmark = [pytest.mark.unit, pytest.mark.security]

