import uuid
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def _register_user(role: str = "citizen"):
    email = f"{role}_{uuid.uuid4().hex[:6]}@example.com"
    res = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "Password@123",
            "full_name": f"Test {role.title()}",
            "role": role,
        },
    )
    assert res.status_code == 201, res.text
    return res.json()["access_token"]


def test_chat_requires_authentication():
    res = client.post("/api/v1/chat", json={"message": "hello"})
    assert res.status_code == 401

    sug_res = client.get("/api/v1/chat/suggestions")
    assert sug_res.status_code == 401


def test_citizen_guided_report_and_status_rbac():
    citizen_a = _register_user("citizen")
    citizen_b = _register_user("citizen")
    headers_a = {"Authorization": f"Bearer {citizen_a}"}
    headers_b = {"Authorization": f"Bearer {citizen_b}"}

    # 1. Guided complaint draft
    draft_res = client.post(
        "/api/v1/chat",
        json={"message": "There is a huge pothole near FC Road causing traffic"},
        headers=headers_a,
    )
    assert draft_res.status_code == 200
    body = draft_res.json()
    assert body["intent"] == "file_issue_helper"
    assert body["action"]["type"] == "NAVIGATE"
    assert body["action"]["screen"] == "Report"
    assert body["action"]["params"]["preselectedCategory"] == "Pothole"

    # 1b. Guided complaint draft with "critical" severity keyword should NOT trigger RBAC restriction
    crit_draft_res = client.post(
        "/api/v1/chat",
        json={"message": "There is a critical water leak near main road"},
        headers=headers_a,
    )
    assert crit_draft_res.status_code == 200
    crit_body = crit_draft_res.json()
    assert crit_body["intent"] == "file_issue_helper"
    assert crit_body["action"]["params"]["preselectedCategory"] == "Water Leakage"
    assert crit_body["action"]["params"]["prefillSeverity"] == "critical"

    # 2. Citizen A creates a complaint
    c_res = client.post(
        "/api/v1/complaints/json",
        json={
            "title": "Broken streetlight on lane 4",
            "category": "Broken Streetlight",
            "severity": "medium",
            "latitude": 18.5204,
            "longitude": 73.8567,
            "address": "Lane 4, Shivaji Nagar",
        },
        headers=headers_a,
    )
    assert c_res.status_code == 201
    comp_id = c_res.json()["id"]

    # 3. Citizen A can look up their own complaint status
    status_res = client.post(
        "/api/v1/chat",
        json={"message": f"Status of #{comp_id}"},
        headers=headers_a,
    )
    assert status_res.status_code == 200
    s_body = status_res.json()
    assert s_body["intent"] == "status_lookup"
    assert s_body["data"]["complaint_id"] == comp_id
    assert s_body["action"]["screen"] == "Tracking"

    # 4. Citizen B cannot view Citizen A's complaint via chat
    other_res = client.post(
        "/api/v1/chat",
        json={"message": f"Status of #{comp_id}"},
        headers=headers_b,
    )
    assert other_res.status_code == 200
    assert "couldn't find complaint" in other_res.json()["reply"].lower()

    # 5. Citizen cannot access authority overview analytics
    rbac_res = client.post(
        "/api/v1/chat",
        json={"message": "Show overview"},
        headers=headers_a,
    )
    assert rbac_res.status_code == 200
    assert rbac_res.json()["intent"] == "rbac_restricted"


def test_citizen_nearby_scan():
    token = _register_user("citizen")
    headers = {"Authorization": f"Bearer {token}"}

    lat, lng = 18.5300, 73.8500
    client.post(
        "/api/v1/complaints/json",
        json={
            "title": "Garbage overflow near park",
            "category": "Garbage",
            "severity": "medium",
            "latitude": lat,
            "longitude": lng,
            "address": "City Park Gate",
        },
        headers=headers,
    )

    res = client.post(
        "/api/v1/chat",
        json={
            "message": "Check nearby issues",
            "context": {"latitude": lat, "longitude": lng},
        },
        headers=headers,
    )
    assert res.status_code == 200
    data = res.json()
    assert data["intent"] == "nearby_check"
    assert data["data"]["nearby_count"] >= 1


def test_authority_copilot_queries_and_draft():
    citizen = _register_user("citizen")
    officer = _register_user("officer")

    c_res = client.post(
        "/api/v1/complaints/json",
        json={
            "title": "Burst main water pipe",
            "category": "Water Leakage",
            "severity": "critical",
            "latitude": 18.5400,
            "longitude": 73.8600,
            "address": "MG Road Junction",
        },
        headers={"Authorization": f"Bearer {citizen}"},
    )
    assert c_res.status_code == 201
    comp_id = c_res.json()["id"]

    off_headers = {"Authorization": f"Bearer {officer}"}

    # Suggestions tailored for officer
    sug = client.get("/api/v1/chat/suggestions", headers=off_headers)
    assert sug.status_code == 200
    assert "Show critical queue" in sug.json()

    # Overview query
    ov = client.post("/api/v1/chat", json={"message": "Show overview"}, headers=off_headers)
    assert ov.status_code == 200
    assert ov.json()["intent"] == "authority_overview"
    assert ov.json()["data"]["total"] >= 1

    # Critical queue query
    cq = client.post("/api/v1/chat", json={"message": "Show critical queue"}, headers=off_headers)
    assert cq.status_code == 200
    assert cq.json()["intent"] == "authority_queue"
    assert cq.json()["action"]["type"] == "FILTER_QUEUE"

    # Draft remark for complaint
    dr = client.post(
        "/api/v1/chat",
        json={"message": f"Draft update for #{comp_id}", "context": {"complaint_id": comp_id}},
        headers=off_headers,
    )
    assert dr.status_code == 200
    dr_body = dr.json()
    assert dr_body["intent"] == "draft_remark"
    assert dr_body["action"]["type"] == "PREFILL_DRAFT"
    assert dr_body["action"]["params"]["complaintId"] == comp_id
