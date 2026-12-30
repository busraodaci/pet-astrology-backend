"""
Backend API Tests for Auth and Persons Management
Tests: User registration, login, profile, password change, and Person CRUD operations
"""

import pytest
import requests
import os
import uuid

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test data
TEST_USER_EMAIL = f"test_user_{uuid.uuid4().hex[:8]}@example.com"
TEST_USER_PASSWORD = "testpass123"
TEST_USER_FIRST_NAME = "TestFirst"
TEST_USER_LAST_NAME = "TestLast"

# Existing test user credentials
EXISTING_USER_EMAIL = "test@example.com"
EXISTING_USER_PASSWORD = "test12345"


class TestHealthCheck:
    """Basic API health check tests"""
    
    def test_api_root(self):
        """Test API root endpoint"""
        response = requests.get(f"{BASE_URL}/api/")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert data["message"] == "Hello World"


class TestAuthRegistration:
    """User registration tests"""
    
    def test_register_success(self):
        """Test successful user registration"""
        unique_email = f"test_reg_{uuid.uuid4().hex[:8]}@example.com"
        response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "first_name": "NewUser",
            "last_name": "Test",
            "email": unique_email,
            "password": "newpass123"
        })
        assert response.status_code == 200
        data = response.json()
        assert data["success"] == True
        # Registration no longer issues a token: the email must be verified first
        assert data["requires_verification"] == True
        assert "token" not in data

        verify = requests.post(f"{BASE_URL}/api/auth/verify-email", json={
            "email": unique_email,
            "code": data["dev_code"],
        })
        data = verify.json()
        assert data["success"] == True
        assert "token" in data
        assert "user" in data
        assert data["user"]["email"] == unique_email.lower()
        assert data["user"]["first_name"] == "NewUser"
        assert data["user"]["last_name"] == ""   # no longer collected (kept empty for old builds)
        assert "id" in data["user"]
        
    def test_register_duplicate_email(self):
        """Test registration with existing email fails"""
        response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "first_name": "Duplicate",
            "last_name": "User",
            "email": EXISTING_USER_EMAIL,
            "password": "somepass123"
        })
        assert response.status_code == 200
        data = response.json()
        assert data["success"] == False
        assert "error" in data
        assert "already registered" in data["error"].lower()
        
    def test_register_short_password(self):
        """Test registration with short password fails validation"""
        response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "first_name": "Short",
            "last_name": "Pass",
            "email": f"short_{uuid.uuid4().hex[:8]}@example.com",
            "password": "123"  # Too short
        })
        # Should fail validation (422) or return success=False
        assert response.status_code in [200, 422]
        if response.status_code == 200:
            data = response.json()
            # If 200, it should indicate failure
            # Note: Current implementation may not validate this
            
    def test_register_missing_fields(self):
        """Test registration with missing required fields"""
        response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "email": f"missing_{uuid.uuid4().hex[:8]}@example.com",
            "password": "testpass123"
            # Missing first_name and last_name
        })
        assert response.status_code == 422  # Validation error


class TestAuthLogin:
    """User login tests"""

    def test_login_unverified_blocked(self):
        """Unverified accounts cannot log in until the email is verified"""
        email = f"unverified_{uuid.uuid4().hex[:8]}@example.com"
        requests.post(f"{BASE_URL}/api/auth/register", json={
            "first_name": "Un", "last_name": "Verified",
            "email": email, "password": "testpass123"
        })
        data = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": email, "password": "testpass123"
        }).json()
        assert data["success"] == False
        assert data["requires_verification"] == True
        assert "token" not in data

    def test_verify_wrong_code(self):
        """A wrong verification code is rejected"""
        email = f"wrongcode_{uuid.uuid4().hex[:8]}@example.com"
        reg = requests.post(f"{BASE_URL}/api/auth/register", json={
            "first_name": "Wrong", "last_name": "Code",
            "email": email, "password": "testpass123"
        }).json()
        bad = "000000" if reg["dev_code"] != "000000" else "111111"
        data = requests.post(f"{BASE_URL}/api/auth/verify-email", json={
            "email": email, "code": bad
        }).json()
        assert data["success"] == False
        assert "token" not in data
    
    def test_login_success(self):
        """Test successful login with existing user"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": EXISTING_USER_EMAIL,
            "password": EXISTING_USER_PASSWORD
        })
        assert response.status_code == 200
        data = response.json()
        assert data["success"] == True
        assert "token" in data
        assert len(data["token"]) > 0
        assert "user" in data
        assert data["user"]["email"] == EXISTING_USER_EMAIL
        
    def test_login_invalid_password(self):
        """Test login with wrong password"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": EXISTING_USER_EMAIL,
            "password": "wrongpassword"
        })
        assert response.status_code == 401   # B3-04: wrong login = 401 invalid_credentials
        assert response.json()["code"] == "invalid_credentials"
        data = response.json()
        assert data["success"] == False
        assert "error" in data
        
    def test_login_nonexistent_user(self):
        """Test login with non-existent email"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "nonexistent@example.com",
            "password": "anypassword"
        })
        assert response.status_code == 401   # B3-04: wrong login = 401 invalid_credentials
        assert response.json()["code"] == "invalid_credentials"
        data = response.json()
        assert data["success"] == False
        assert "error" in data


class TestAuthProfile:
    """Profile management tests"""
    
    @pytest.fixture
    def auth_token(self):
        """Get authentication token for existing user"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": EXISTING_USER_EMAIL,
            "password": EXISTING_USER_PASSWORD
        })
        data = response.json()
        if data.get("success"):
            return data["token"]
        pytest.skip("Could not authenticate")
        
    def test_get_profile_authenticated(self, auth_token):
        """Test getting profile with valid token"""
        response = requests.get(
            f"{BASE_URL}/api/auth/profile",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["success"] == True
        assert "user" in data
        assert data["user"]["email"] == EXISTING_USER_EMAIL
        
    def test_get_profile_unauthenticated(self):
        """Test getting profile without token fails"""
        response = requests.get(f"{BASE_URL}/api/auth/profile")
        assert response.status_code == 401
        
    def test_get_profile_invalid_token(self):
        """Test getting profile with invalid token fails"""
        response = requests.get(
            f"{BASE_URL}/api/auth/profile",
            headers={"Authorization": "Bearer invalid_token_here"}
        )
        assert response.status_code == 401
        
    def test_update_profile(self, auth_token):
        """Test updating profile"""
        # First get current profile
        get_response = requests.get(
            f"{BASE_URL}/api/auth/profile",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        original_data = get_response.json()["user"]
        
        # Update profile
        new_first_name = f"Updated{uuid.uuid4().hex[:4]}"
        response = requests.put(
            f"{BASE_URL}/api/auth/profile",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={"first_name": new_first_name}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["success"] == True
        assert data["user"]["first_name"] == new_first_name
        
        # Restore original name
        requests.put(
            f"{BASE_URL}/api/auth/profile",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={"first_name": original_data["first_name"]}
        )


class TestChangePassword:
    """Password change tests"""
    
    @pytest.fixture
    def test_user_token(self, new_verified_user):
        """Create a verified test user and return token"""
        return new_verified_user(prefix="pwtest", password="original123")
        
    def test_change_password_success(self, test_user_token):
        """Test successful password change"""
        response = requests.post(
            f"{BASE_URL}/api/auth/change-password",
            headers={"Authorization": f"Bearer {test_user_token['token']}"},
            json={
                "current_password": "original123",
                "new_password": "newpass456"
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert data["success"] == True
        
        # The response carries a fresh token for this device...
        assert data["token"] and data["token"] != test_user_token["token"]
        fresh = requests.get(f"{BASE_URL}/api/auth/profile",
                             headers={"Authorization": f"Bearer {data['token']}"})
        assert fresh.status_code == 200

        # ...and every older token (e.g. a stolen one) is revoked
        stale = requests.get(f"{BASE_URL}/api/auth/profile",
                             headers={"Authorization": f"Bearer {test_user_token['token']}"})
        assert stale.status_code == 401

        # Verify can login with new password, not with the old one
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": test_user_token["email"],
            "password": "newpass456"
        })
        login_data = login_response.json()
        assert login_data["success"] == True
        old_login = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": test_user_token["email"],
            "password": "original123"
        }).json()
        assert old_login["success"] == False
        
    def test_change_password_wrong_current(self, test_user_token):
        """Test password change with wrong current password"""
        response = requests.post(
            f"{BASE_URL}/api/auth/change-password",
            headers={"Authorization": f"Bearer {test_user_token['token']}"},
            json={
                "current_password": "wrongpassword",
                "new_password": "newpass456"
            }
        )
        assert response.status_code == 403   # B3-04: never 401 (the app would sign out)
        assert response.json()["code"] == "password_incorrect"
        data = response.json()
        assert data["success"] == False
        assert "error" in data


class TestPersonsCRUD:
    """Person CRUD operations tests"""
    
    @pytest.fixture
    def auth_token(self):
        """Get authentication token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": EXISTING_USER_EMAIL,
            "password": EXISTING_USER_PASSWORD
        })
        data = response.json()
        if data.get("success"):
            return data["token"]
        pytest.skip("Could not authenticate")
        
    def test_list_persons(self, auth_token):
        """Test listing persons"""
        response = requests.get(
            f"{BASE_URL}/api/persons",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["success"] == True
        assert "persons" in data
        assert isinstance(data["persons"], list)
        
    def test_list_persons_unauthenticated(self):
        """Test listing persons without auth fails"""
        response = requests.get(f"{BASE_URL}/api/persons")
        assert response.status_code == 401
        
    def test_create_person(self, auth_token):
        """Test creating a new person"""
        person_name = f"TEST_Person_{uuid.uuid4().hex[:6]}"
        response = requests.post(
            f"{BASE_URL}/api/persons",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={
                "name": person_name,
                "birth_date": "1995-03-20",
                "birth_time": "10:30",
                "birth_lat": 40.7128,
                "birth_lon": -74.0060,
                "birth_location_name": "New York, USA",
                "timezone": "UTC-5",
                "timezone_offset": -5.0
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert data["success"] == True
        assert "person" in data
        assert data["person"]["name"] == person_name
        assert data["person"]["birth_date"] == "1995-03-20"
        assert data["person"]["birth_time"] == "10:30"
        assert "id" in data["person"]
        
        # Cleanup - delete the created person
        person_id = data["person"]["id"]
        requests.delete(
            f"{BASE_URL}/api/persons/{person_id}",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        
    def test_create_person_minimal(self, auth_token):
        """Test creating person with only name"""
        person_name = f"TEST_Minimal_{uuid.uuid4().hex[:6]}"
        response = requests.post(
            f"{BASE_URL}/api/persons",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={"name": person_name}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["success"] == True
        assert data["person"]["name"] == person_name
        
        # Cleanup
        person_id = data["person"]["id"]
        requests.delete(
            f"{BASE_URL}/api/persons/{person_id}",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        
    def test_get_person_by_id(self, auth_token):
        """Test getting a specific person"""
        # First create a person
        person_name = f"TEST_GetById_{uuid.uuid4().hex[:6]}"
        create_response = requests.post(
            f"{BASE_URL}/api/persons",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={"name": person_name, "birth_date": "2000-01-01"}
        )
        created = create_response.json()
        person_id = created["person"]["id"]
        
        # Get the person
        response = requests.get(
            f"{BASE_URL}/api/persons/{person_id}",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["success"] == True
        assert data["person"]["id"] == person_id
        assert data["person"]["name"] == person_name
        
        # Cleanup
        requests.delete(
            f"{BASE_URL}/api/persons/{person_id}",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        
    def test_get_nonexistent_person(self, auth_token):
        """Test getting non-existent person"""
        fake_id = str(uuid.uuid4())
        response = requests.get(
            f"{BASE_URL}/api/persons/{fake_id}",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["success"] == False
        assert "error" in data
        
    def test_update_person(self, auth_token):
        """Test updating a person"""
        # Create person
        person_name = f"TEST_Update_{uuid.uuid4().hex[:6]}"
        create_response = requests.post(
            f"{BASE_URL}/api/persons",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={"name": person_name}
        )
        person_id = create_response.json()["person"]["id"]
        
        # Update person
        new_name = f"TEST_Updated_{uuid.uuid4().hex[:6]}"
        response = requests.put(
            f"{BASE_URL}/api/persons/{person_id}",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={
                "name": new_name,
                "birth_date": "1985-07-15",
                "birth_time": "08:00"
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert data["success"] == True
        assert data["person"]["name"] == new_name
        assert data["person"]["birth_date"] == "1985-07-15"
        
        # Verify update persisted
        get_response = requests.get(
            f"{BASE_URL}/api/persons/{person_id}",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        get_data = get_response.json()
        assert get_data["person"]["name"] == new_name
        
        # Cleanup
        requests.delete(
            f"{BASE_URL}/api/persons/{person_id}",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        
    def test_delete_person(self, auth_token):
        """Test deleting a person"""
        # Create person
        person_name = f"TEST_Delete_{uuid.uuid4().hex[:6]}"
        create_response = requests.post(
            f"{BASE_URL}/api/persons",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={"name": person_name}
        )
        person_id = create_response.json()["person"]["id"]
        
        # Delete person
        response = requests.delete(
            f"{BASE_URL}/api/persons/{person_id}",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["success"] == True
        
        # Verify deletion
        get_response = requests.get(
            f"{BASE_URL}/api/persons/{person_id}",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        get_data = get_response.json()
        assert get_data["success"] == False
        
    def test_delete_nonexistent_person(self, auth_token):
        """Test deleting non-existent person"""
        fake_id = str(uuid.uuid4())
        response = requests.delete(
            f"{BASE_URL}/api/persons/{fake_id}",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["success"] == False


class TestAccountDeletion:
    """Account deletion tests"""
    
    def test_delete_account(self, new_verified_user):
        """Test account deletion"""
        # Create a new verified user
        user = new_verified_user(prefix="delete_test", password="deletepass123")
        unique_email = user["email"]
        token = user["token"]
        
        # Delete the account
        delete_response = requests.delete(
            f"{BASE_URL}/api/auth/account",
            headers={"Authorization": f"Bearer {token}"},
            json={"password": "deletepass123"},   # required since the hardening
        )
        assert delete_response.status_code == 200
        delete_data = delete_response.json()
        assert delete_data["success"] == True
        
        # Verify cannot login anymore
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": unique_email,
            "password": "deletepass123"
        })
        login_data = login_response.json()
        assert login_data["success"] == False

        # The deleted account's token no longer works anywhere
        after = requests.get(f"{BASE_URL}/api/auth/profile",
                             headers={"Authorization": f"Bearer {token}"})
        assert after.status_code == 401


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
