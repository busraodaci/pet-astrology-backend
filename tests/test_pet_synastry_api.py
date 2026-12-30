"""
Pet Synastry API Tests
Tests for the generic Pet Synastry endpoints supporting both cats and dogs.
Covers: pet types, breeds, quick compatibility, full synastry calculations.
"""

import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials from previous iteration
TEST_EMAIL = "test@example.com"
TEST_PASSWORD = "test123"


class TestPetTypesAPI:
    """Tests for GET /api/astrology/pet/types endpoint"""
    
    def test_get_pet_types_success(self):
        """Should return list of supported pet types (cat and dog)"""
        response = requests.get(f"{BASE_URL}/api/astrology/pet/types")
        assert response.status_code == 200
        
        data = response.json()
        assert data["success"] is True
        assert "pet_types" in data
        assert "cat" in data["pet_types"]
        assert "dog" in data["pet_types"]
        assert len(data["pet_types"]) == 2
        
        # Verify counts
        assert "counts" in data
        assert data["counts"]["cat"] >= 35
        assert data["counts"]["dog"] >= 35
        print(f"Pet types: {data['pet_types']}, Cat breeds: {data['counts']['cat']}, Dog breeds: {data['counts']['dog']}")


class TestCatBreedsAPI:
    """Tests for GET /api/astrology/pet/breeds/cat endpoint"""
    
    def test_get_cat_breeds_success(self):
        """Should return 35+ cat breeds"""
        response = requests.get(f"{BASE_URL}/api/astrology/pet/breeds/cat")
        assert response.status_code == 200
        
        data = response.json()
        assert data["success"] is True
        assert data["pet_type"] == "cat"
        assert "breeds" in data
        assert len(data["breeds"]) >= 35
        assert data["count"] >= 35
        
        # Verify breed structure
        first_breed = data["breeds"][0]
        assert "name" in first_breed
        assert "description" in first_breed
        assert "energy_level" in first_breed
        assert "element_affinity" in first_breed
        
        print(f"Cat breeds count: {data['count']}")
        print(f"Sample breeds: {[b['name'] for b in data['breeds'][:5]]}")
    
    def test_get_specific_cat_breed(self):
        """Should return details for a specific cat breed"""
        response = requests.get(f"{BASE_URL}/api/astrology/pet/breeds/cat/Persian")
        assert response.status_code == 200
        
        data = response.json()
        assert data["success"] is True
        assert "breed" in data
        assert data["breed"]["name"] == "Persian"
        assert "description" in data["breed"]
        assert "energy_level" in data["breed"]
        assert "compatible_signs" in data["breed"]
        assert "challenging_signs" in data["breed"]
        assert "traits" in data["breed"]
        assert "needs" in data["breed"]
        assert "dislikes" in data["breed"]
        
        print(f"Persian cat details: {data['breed']['description']}")


class TestDogBreedsAPI:
    """Tests for GET /api/astrology/pet/breeds/dog endpoint"""
    
    def test_get_dog_breeds_success(self):
        """Should return 35+ dog breeds"""
        response = requests.get(f"{BASE_URL}/api/astrology/pet/breeds/dog")
        assert response.status_code == 200
        
        data = response.json()
        assert data["success"] is True
        assert data["pet_type"] == "dog"
        assert "breeds" in data
        assert len(data["breeds"]) >= 35
        assert data["count"] >= 35
        
        # Verify breed structure
        first_breed = data["breeds"][0]
        assert "name" in first_breed
        assert "description" in first_breed
        assert "energy_level" in first_breed
        assert "element_affinity" in first_breed
        
        print(f"Dog breeds count: {data['count']}")
        print(f"Sample breeds: {[b['name'] for b in data['breeds'][:5]]}")
    
    def test_get_specific_dog_breed_labrador(self):
        """Should return details for Labrador Retriever"""
        response = requests.get(f"{BASE_URL}/api/astrology/pet/breeds/dog/Labrador%20Retriever")
        assert response.status_code == 200
        
        data = response.json()
        assert data["success"] is True
        assert "breed" in data
        assert data["breed"]["name"] == "Labrador Retriever"
        assert "description" in data["breed"]
        assert "trainability" in data["breed"]  # Dog-specific field
        
        print(f"Labrador details: {data['breed']['description']}")
    
    def test_get_specific_dog_breed_german_shepherd(self):
        """Should return details for German Shepherd"""
        response = requests.get(f"{BASE_URL}/api/astrology/pet/breeds/dog/German%20Shepherd")
        assert response.status_code == 200
        
        data = response.json()
        assert data["success"] is True
        assert data["breed"]["name"] == "German Shepherd"
        
        print(f"German Shepherd details: {data['breed']['description']}")
    
    def test_get_specific_dog_breed_golden_retriever(self):
        """Should return details for Golden Retriever"""
        response = requests.get(f"{BASE_URL}/api/astrology/pet/breeds/dog/Golden%20Retriever")
        assert response.status_code == 200
        
        data = response.json()
        assert data["success"] is True
        assert data["breed"]["name"] == "Golden Retriever"
        
        print(f"Golden Retriever details: {data['breed']['description']}")


class TestInvalidPetType:
    """Tests for invalid pet type handling"""
    
    def test_invalid_pet_type_breeds(self):
        """Should return error for invalid pet type"""
        response = requests.get(f"{BASE_URL}/api/astrology/pet/breeds/hamster")
        assert response.status_code == 422  # pet errors: 4xx + localized message
        
        data = response.json()
        assert data["success"] is False
        assert "error" in data
        assert "hamster" in data["error"]
        tr = requests.get(f"{BASE_URL}/api/astrology/pet/breeds/hamster", headers={"Accept-Language": "tr"}).json()
        assert "Kedi ya da köpek" in tr["error"]
        
        print(f"Invalid pet type error: {data['error']}")


class TestQuickCompatibilityAPI:
    """Tests for POST /api/astrology/pet/quick-compatibility endpoint"""
    
    def test_quick_compatibility_cat_success(self):
        """Should return quick compatibility for cat"""
        payload = {
            "pet_type": "cat",
            "owner_sun_sign": "Leo",
            "pet_breed": "Persian",
            "pet_birth_month": 6
        }
        
        response = requests.post(
            f"{BASE_URL}/api/astrology/pet/quick-compatibility",
            json=payload
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["success"] is True
        assert data["pet_type"] == "cat"
        assert "compatibility" in data
        
        compat = data["compatibility"]
        assert "score" in compat
        assert "level" in compat
        assert "element_match" in compat
        assert "quick_tips" in compat
        assert isinstance(compat["score"], int)
        assert 60 <= compat["score"] <= 100   # harmony index (scoring.py)
        
        print(f"Cat quick compatibility: Score={compat['score']}, Level={compat['level']}")
        print(f"Tips: {compat['quick_tips']}")
    
    def test_quick_compatibility_dog_success(self):
        """Should return quick compatibility for dog"""
        payload = {
            "pet_type": "dog",
            "owner_sun_sign": "Aries",
            "pet_breed": "Labrador Retriever",
            "pet_birth_month": 4
        }
        
        response = requests.post(
            f"{BASE_URL}/api/astrology/pet/quick-compatibility",
            json=payload
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["success"] is True
        assert data["pet_type"] == "dog"
        assert "compatibility" in data
        
        compat = data["compatibility"]
        assert "score" in compat
        assert "level" in compat
        assert isinstance(compat["score"], int)
        
        print(f"Dog quick compatibility: Score={compat['score']}, Level={compat['level']}")
    
    def test_quick_compatibility_german_shepherd(self):
        """Should return quick compatibility for German Shepherd"""
        payload = {
            "pet_type": "dog",
            "owner_sun_sign": "Capricorn",
            "pet_breed": "German Shepherd",
            "pet_birth_month": 3
        }
        
        response = requests.post(
            f"{BASE_URL}/api/astrology/pet/quick-compatibility",
            json=payload
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["success"] is True
        assert data["pet_type"] == "dog"
        
        print(f"German Shepherd compatibility: {data['compatibility']['score']}")
    
    def test_quick_compatibility_invalid_sign(self):
        """Should return error for invalid sun sign"""
        payload = {
            "pet_type": "cat",
            "owner_sun_sign": "InvalidSign",
            "pet_breed": "Persian"
        }
        
        response = requests.post(
            f"{BASE_URL}/api/astrology/pet/quick-compatibility",
            json=payload
        )
        assert response.status_code == 422  # pet errors: 4xx + localized message
        
        data = response.json()
        assert data["success"] is False
        assert "error" in data
        
        print(f"Invalid sign error: {data['error']}")
    
    def test_quick_compatibility_invalid_breed(self):
        """Should return error for invalid breed"""
        payload = {
            "pet_type": "dog",
            "owner_sun_sign": "Leo",
            "pet_breed": "NonExistentBreed"
        }
        
        response = requests.post(
            f"{BASE_URL}/api/astrology/pet/quick-compatibility",
            json=payload
        )
        assert response.status_code == 422  # pet errors: 4xx + localized message
        
        data = response.json()
        assert data["success"] is False
        assert "error" in data
        assert "available_breeds" in data
        assert data["code"] == "unknown_breed" and data["mixed_breed"]["name"] == "Mixed Breed Dog"

        print(f"Invalid breed error: {data['error']}")


class TestFullSynastryAPI:
    """Tests for POST /api/astrology/pet/synastry endpoint"""
    
    def test_full_synastry_cat_success(self):
        """Should calculate full synastry for cat"""
        payload = {
            "owner": {
                "birth_date": "1990-06-15",
                "birth_time": "14:30",
                "latitude": 41.0082,
                "longitude": 28.9784,
                "timezone_offset": 3
            },
            "pet": {
                "pet_type": "cat",
                "breed": "Persian",
                "birth_month": 6,
                "birth_year": 2020,
                "birth_day": 15,
                "latitude": 41.0082,
                "longitude": 28.9784,
                "timezone_offset": 3
            }
        }
        
        response = requests.post(
            f"{BASE_URL}/api/astrology/pet/synastry",
            json=payload
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["success"] is True
        assert data["pet_type"] == "cat"
        assert "compatibility_score" in data
        assert "owner_chart" in data
        assert "pet_chart" in data
        assert "synastry" in data
        
        # Verify owner chart
        assert "sun_sign" in data["owner_chart"]
        assert "moon_sign" in data["owner_chart"]
        
        # Verify pet chart
        assert "sun_sign" in data["pet_chart"]
        assert "breed" in data["pet_chart"]
        
        # Verify synastry details
        synastry = data["synastry"]
        assert "compatibility_score" in synastry
        assert "summary" in synastry
        assert "element_compatibility" in synastry
        assert "sign_compatibility" in synastry
        
        print(f"Cat synastry score: {data['compatibility_score']}")
        print(f"Owner: {data['owner_chart']['sun_sign']}, Pet: {data['pet_chart']['sun_sign']}")
    
    def test_full_synastry_dog_success(self):
        """Should calculate full synastry for dog"""
        payload = {
            "owner": {
                "birth_date": "1985-03-20",
                "birth_time": "10:00",
                "latitude": 40.7128,
                "longitude": -74.0060,
                "timezone_offset": -5
            },
            "pet": {
                "pet_type": "dog",
                "breed": "Golden Retriever",
                "birth_month": 4,
                "birth_year": 2021,
                "birth_day": 10,
                "latitude": 40.7128,
                "longitude": -74.0060,
                "timezone_offset": -5
            }
        }
        
        response = requests.post(
            f"{BASE_URL}/api/astrology/pet/synastry",
            json=payload
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["success"] is True
        assert data["pet_type"] == "dog"
        assert "compatibility_score" in data
        assert "owner_chart" in data
        assert "pet_chart" in data
        assert "synastry" in data
        
        print(f"Dog synastry score: {data['compatibility_score']}")
        print(f"Owner: {data['owner_chart']['sun_sign']}, Pet: {data['pet_chart']['sun_sign']}")
    
    def test_full_synastry_labrador(self):
        """Should calculate full synastry for Labrador Retriever"""
        payload = {
            "owner": {
                "birth_date": "1992-12-25",
                "birth_time": "08:00",
                "latitude": 51.5074,
                "longitude": -0.1278,
                "timezone_offset": 0
            },
            "pet": {
                "pet_type": "dog",
                "breed": "Labrador Retriever",
                "birth_month": 7,
                "birth_year": 2022,
                "birth_day": 4,
                "latitude": 51.5074,
                "longitude": -0.1278,
                "timezone_offset": 0
            }
        }
        
        response = requests.post(
            f"{BASE_URL}/api/astrology/pet/synastry",
            json=payload
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["success"] is True
        assert data["pet_type"] == "dog"
        
        print(f"Labrador synastry score: {data['compatibility_score']}")
    
    def test_full_synastry_invalid_pet_type(self):
        """Should return error for invalid pet type in synastry"""
        payload = {
            "owner": {
                "birth_date": "1990-06-15",
                "birth_time": "14:30",
                "latitude": 41.0082,
                "longitude": 28.9784,
                "timezone_offset": 3
            },
            "pet": {
                "pet_type": "hamster",
                "breed": "Syrian",
                "birth_month": 6,
                "birth_year": 2020
            }
        }
        
        response = requests.post(
            f"{BASE_URL}/api/astrology/pet/synastry",
            json=payload
        )
        assert response.status_code == 422  # pet errors: 4xx + localized message
        
        data = response.json()
        assert data["success"] is False
        assert "error" in data
        
        print(f"Invalid pet type synastry error: {data['error']}")


class TestPetChartAPI:
    """Tests for POST /api/astrology/pet/chart endpoint"""
    
    def test_pet_chart_cat(self):
        """Should calculate natal chart for cat"""
        payload = {
            "pet_type": "cat",
            "breed": "Siamese",
            "birth_month": 5,
            "birth_year": 2021,
            "birth_day": 20,
            "latitude": 13.7563,
            "longitude": 100.5018,
            "timezone_offset": 7
        }
        
        response = requests.post(
            f"{BASE_URL}/api/astrology/pet/chart",
            json=payload
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["success"] is True
        assert "chart" in data
        
        chart = data["chart"]
        assert chart["pet_type"] == "cat"
        assert chart["breed"] == "Siamese"
        assert "sun_sign" in chart
        assert "moon_sign" in chart
        assert "dominant_element" in chart
        assert "planets" in chart
        
        print(f"Cat chart: Sun={chart['sun_sign']}, Moon={chart['moon_sign']}")
    
    def test_pet_chart_dog(self):
        """Should calculate natal chart for dog"""
        payload = {
            "pet_type": "dog",
            "breed": "Siberian Husky",
            "birth_month": 1,
            "birth_year": 2020,
            "birth_day": 15,
            "latitude": 55.7558,
            "longitude": 37.6173,
            "timezone_offset": 3
        }
        
        response = requests.post(
            f"{BASE_URL}/api/astrology/pet/chart",
            json=payload
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["success"] is True
        assert "chart" in data
        
        chart = data["chart"]
        assert chart["pet_type"] == "dog"
        assert chart["breed"] == "Siberian Husky"
        assert "sun_sign" in chart
        
        print(f"Dog chart: Sun={chart['sun_sign']}, Moon={chart['moon_sign']}")


class TestBirthMonthInfluence:
    """Tests for GET /api/astrology/pet/birth-month/{month} endpoint"""
    
    def test_birth_month_influence_valid(self):
        """Should return birth month influence"""
        response = requests.get(f"{BASE_URL}/api/astrology/pet/birth-month/6")
        assert response.status_code == 200
        
        data = response.json()
        assert data["success"] is True
        assert data["month"] == 6
        assert "influence" in data
        
        influence = data["influence"]
        assert "sun_sign_range" in influence
        assert "traits" in influence
        assert "personality_notes" in influence
        
        print(f"June birth influence: {influence['personality_notes']}")
    
    def test_birth_month_influence_invalid(self):
        """Should return error for invalid month"""
        response = requests.get(f"{BASE_URL}/api/astrology/pet/birth-month/13")
        assert response.status_code == 422  # pet errors: 4xx + localized message
        
        data = response.json()
        assert data["success"] is False
        assert "error" in data
        
        print(f"Invalid month error: {data['error']}")


class TestLegacyCatRoutesRemoved:
    """The old /astrology/cat/* routes (untyped bodies, 500 on bad input) were
    removed: no app build calls them; /astrology/pet/* covers cats."""

    @pytest.mark.parametrize("method,path", [
        ("get", "/api/astrology/cat/breeds"),
        ("post", "/api/astrology/cat/quick-compatibility"),
        ("post", "/api/astrology/cat/cat-chart"),
        ("post", "/api/astrology/cat/synastry"),
    ])
    def test_cat_route_is_gone(self, method, path):
        r = getattr(requests, method)(f"{BASE_URL}{path}", **({"json": {"x": 1}} if method == "post" else {}))
        assert r.status_code in (404, 405)


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
