from fastapi.testclient import TestClient

from haido_api.main import create_app
from haido_core.data_policy import crawler_user_agent


def test_fr47_policy_shares_contact_with_crawler() -> None:
    response = TestClient(create_app()).get("/api/v1/data-policy")
    assert response.status_code == 200
    data = response.json()
    assert data["team"]
    assert data["updated_on"]
    assert set(data["sources"]) >= {"itnavi", "momo"}
    assert data["contact_email"] in crawler_user_agent()
