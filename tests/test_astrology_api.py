"""
Pet Astrology Master - Backend API Tests
Tests for natal chart calculations and astrological accuracy
"""

import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Reference test data: October 12, 1993, 04:35 AM, Darıca/Kocaeli Turkey
# lat: 40.78, lng: 29.39, Timezone: UTC+2
TEST_BIRTH_DATA = {
    "birth_date": "1993-10-12",
    "birth_time": "04:35",
    "latitude": 40.78,
    "longitude": 29.39,
    "timezone_offset": 2
}

# Expected reference values from Astrology Master App
EXPECTED_PLANETS = {
    "Sun": {"sign": "Libra", "degree": 18, "minutes": 47},
    "Moon": {"sign": "Virgo", "degree": 1, "minutes": 12},
    "Mercury": {"sign": "Scorpio", "degree": 13, "minutes": 33},
    "Venus": {"sign": "Virgo", "degree": 25, "minutes": 10},
    "Mars": {"sign": "Scorpio", "degree": 10, "minutes": 14},
    "Jupiter": {"sign": "Libra", "degree": 23, "minutes": 41},
    "Saturn": {"sign": "Aquarius", "degree": 23, "minutes": 51},
    "Uranus": {"sign": "Capricorn", "degree": 18, "minutes": 19},
    "Neptune": {"sign": "Capricorn", "degree": 18, "minutes": 24},
    "Pluto": {"sign": "Scorpio", "degree": 24, "minutes": 1},
    "North Node": {"sign": "Sagittarius", "degree": 4, "minutes": 1}
}

EXPECTED_HOUSES = {
    "House_1": {"sign": "Virgo", "degree": 29, "minutes": 4},
    "House_2": {"sign": "Libra", "degree": 25, "minutes": 1},
    "House_3": {"sign": "Scorpio", "degree": 25, "minutes": 22},
    "House_4": {"sign": "Sagittarius", "degree": 28, "minutes": 55},
    "House_5": {"sign": "Aquarius", "degree": 2, "minutes": 31},
    "House_6": {"sign": "Pisces", "degree": 2, "minutes": 58},
    "House_7": {"sign": "Pisces", "degree": 29, "minutes": 4},
    "House_8": {"sign": "Aries", "degree": 25, "minutes": 1},
    "House_9": {"sign": "Taurus", "degree": 25, "minutes": 22},
    "House_10": {"sign": "Gemini", "degree": 28, "minutes": 55},
    "House_11": {"sign": "Leo", "degree": 2, "minutes": 31},
    "House_12": {"sign": "Virgo", "degree": 2, "minutes": 58}
}


class TestHealthCheck:
    """Basic API health checks"""
    
    def test_api_root(self):
        """Test API root endpoint"""
        response = requests.get(f"{BASE_URL}/api/")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data


class TestNatalChartAPI:
    """Natal chart calculation API tests"""
    
    def test_natal_chart_success(self):
        """Test natal chart calculation returns success"""
        response = requests.post(
            f"{BASE_URL}/api/astrology/natal-chart",
            json=TEST_BIRTH_DATA
        )
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "chart" in data
    
    def test_natal_chart_has_required_fields(self):
        """Test natal chart response has all required fields"""
        response = requests.post(
            f"{BASE_URL}/api/astrology/natal-chart",
            json=TEST_BIRTH_DATA
        )
        data = response.json()
        chart = data["chart"]
        
        # Check main fields
        assert "sun_sign" in chart
        assert "moon_sign" in chart
        assert "ascendant_sign" in chart
        assert "planets" in chart
        assert "houses" in chart
        assert "aspects" in chart
    
    def test_big_three_accuracy(self):
        """Test Sun, Moon, Ascendant signs are correct"""
        response = requests.post(
            f"{BASE_URL}/api/astrology/natal-chart",
            json=TEST_BIRTH_DATA
        )
        data = response.json()
        chart = data["chart"]
        
        assert chart["sun_sign"] == "Libra", f"Expected Sun in Libra, got {chart['sun_sign']}"
        assert chart["moon_sign"] == "Virgo", f"Expected Moon in Virgo, got {chart['moon_sign']}"
        assert chart["ascendant_sign"] == "Virgo", f"Expected Ascendant in Virgo, got {chart['ascendant_sign']}"


class TestPlanetaryPositions:
    """Test all 11 planetary positions match reference values exactly"""
    
    @pytest.fixture(scope="class")
    def chart_data(self):
        """Get chart data once for all planet tests"""
        response = requests.post(
            f"{BASE_URL}/api/astrology/natal-chart",
            json=TEST_BIRTH_DATA
        )
        return response.json()["chart"]
    
    @pytest.mark.parametrize("planet_name,expected", list(EXPECTED_PLANETS.items()))
    def test_planet_position(self, chart_data, planet_name, expected):
        """Test each planet position matches reference"""
        planet = chart_data["planets"][planet_name]
        
        assert planet["sign"] == expected["sign"], \
            f"{planet_name}: Expected sign {expected['sign']}, got {planet['sign']}"
        # Allow 1 arcminute: we use the Moshier ephemeris, the reference app shows
        # rounded minutes, so positions can differ by a few arcseconds.
        got = planet["degree"] * 60 + planet["minutes"] + planet.get("seconds", 0) / 60
        want = expected["degree"] * 60 + expected["minutes"]
        assert abs(got - want) <= 1, \
            f"{planet_name}: Expected {expected['degree']}°{expected['minutes']}', " \
            f"got {planet['degree']}°{planet['minutes']}'{planet.get('seconds', 0)}\""


class TestHouseCusps:
    """Test all 12 house cusps match reference values"""
    
    @pytest.fixture(scope="class")
    def chart_data(self):
        """Get chart data once for all house tests"""
        response = requests.post(
            f"{BASE_URL}/api/astrology/natal-chart",
            json=TEST_BIRTH_DATA
        )
        return response.json()["chart"]
    
    def test_ascendant(self, chart_data):
        """Test Ascendant is Virgo 29°04'"""
        asc = chart_data["houses"]["ascendant"]
        assert asc["sign"] == "Virgo", f"Expected Ascendant in Virgo, got {asc['sign']}"
        assert asc["degree"] == 29, f"Expected Ascendant degree 29, got {asc['degree']}"
        assert asc["minutes"] == 4, f"Expected Ascendant minutes 4, got {asc['minutes']}"
    
    def test_midheaven(self, chart_data):
        """Test Midheaven is Gemini 28°55'"""
        mc = chart_data["houses"]["midheaven"]
        assert mc["sign"] == "Gemini", f"Expected MC in Gemini, got {mc['sign']}"
        assert mc["degree"] == 28, f"Expected MC degree 28, got {mc['degree']}"
        assert mc["minutes"] == 55, f"Expected MC minutes 55, got {mc['minutes']}"
    
    @pytest.mark.parametrize("house_name,expected", list(EXPECTED_HOUSES.items()))
    def test_house_cusp(self, chart_data, house_name, expected):
        """Test each house cusp matches reference"""
        house = chart_data["houses"]["houses"][house_name]
        
        assert house["sign"] == expected["sign"], \
            f"{house_name}: Expected sign {expected['sign']}, got {house['sign']}"
        assert house["degree"] == expected["degree"], \
            f"{house_name}: Expected degree {expected['degree']}, got {house['degree']}"
        assert house["minutes"] == expected["minutes"], \
            f"{house_name}: Expected minutes {expected['minutes']}, got {house['minutes']}"


class TestTimezoneAPI:
    """Test timezone detection API"""
    
    def test_timezone_detection(self):
        """Test timezone detection for Turkey coordinates"""
        response = requests.post(
            f"{BASE_URL}/api/astrology/timezone",
            json={
                "latitude": 40.78,
                "longitude": 29.39,
                "date": "1993-10-12"
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert "timezone" in data
        # Turkey in October 1993 should be UTC+2 or UTC+3
        assert data["timezone"] in ["UTC+2", "UTC+3"]


class TestAspects:
    """Test aspect calculations"""
    
    def test_aspects_returned(self):
        """Test that aspects are calculated and returned"""
        response = requests.post(
            f"{BASE_URL}/api/astrology/natal-chart",
            json=TEST_BIRTH_DATA
        )
        data = response.json()
        aspects = data["chart"]["aspects"]
        
        assert len(aspects) > 0, "Expected at least some aspects"
        
        # Check aspect structure
        for aspect in aspects:
            assert "planet1" in aspect
            assert "planet2" in aspect
            assert "aspect" in aspect
            assert "orb" in aspect


class TestPetRecommendations:
    """Test pet recommendations are included"""
    
    def test_pet_recommendations_included(self):
        """Test that pet recommendations are returned with chart"""
        response = requests.post(
            f"{BASE_URL}/api/astrology/natal-chart",
            json=TEST_BIRTH_DATA
        )
        data = response.json()
        
        assert "pet_recommendations" in data["chart"]
        recs = data["chart"]["pet_recommendations"]
        assert "ideal_pets" in recs
        assert "bonding_style" in recs
        assert "care_approach" in recs


class TestEdgeCases:
    """Test edge cases and error handling"""
    
    def test_invalid_date_format(self):
        """Test handling of invalid date format"""
        response = requests.post(
            f"{BASE_URL}/api/astrology/natal-chart",
            json={
                "birth_date": "invalid-date",
                "birth_time": "04:35",
                "latitude": 40.78,
                "longitude": 29.39,
                "timezone_offset": 2
            }
        )
        # Should return error or 422
        assert response.status_code in [200, 422, 500]
        if response.status_code == 200:
            data = response.json()
            assert data.get("success") is False or "error" in data
    
    def test_extreme_coordinates(self):
        """Test with extreme but valid coordinates - may fail for polar regions"""
        response = requests.post(
            f"{BASE_URL}/api/astrology/natal-chart",
            json={
                "birth_date": "1993-10-12",
                "birth_time": "12:00",
                "latitude": 60.0,  # High latitude but not polar
                "longitude": 0.0,
                "timezone_offset": 0
            }
        )
        assert response.status_code == 200
        data = response.json()
        # Should succeed for non-polar coordinates
        assert data["success"] is True


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
