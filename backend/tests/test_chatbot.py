import uuid
import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect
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


def _recv_until_response(ws):
    frames = []
    while True:
        data = ws.receive_json()
        frames.append(data)
        if data.get("type") == "chat_response":
            return frames, data["payload"]


def _recv_next_live_event(ws):
    while True:
        data = ws.receive_json()
        if data.get("type") == "live_event":
            return data
    frames = []
    while True:
        data = ws.receive_json()
        frames.append(data)
        if data.get("type") == "chat_response":
            return frames, data["payload"]


def test_chat_requires_authentication():
    res = client.post("/api/v1/chat", json={"message": "hello"})
    assert res.status_code == 401

    sug_res = client.get("/api/v1/chat/suggestions")
    assert sug_res.status_code == 401

    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect("/api/v1/chat/ws?token=invalid_token"):
            pass


def test_citizen_guided_report_and_status_rbac():
    citizen_a = _register_user("citizen")
    citizen_b = _register_user("citizen")
    headers_a = {"Authorization": f"Bearer {citizen_a}"}
    headers_b = {"Authorization": f"Bearer {citizen_b}"}

    # 1. Guided complaint draft with secondary CONFIRM_SUBMIT action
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
    assert body["secondary_action"]["type"] == "CONFIRM_SUBMIT"

    # 1b. Citizen reporting "critical" issue stays in issue helper, not RBAC error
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

    # 2. Citizen A creates a complaint and checks status + explain + withdraw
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

    status_res = client.post(
        "/api/v1/chat",
        json={"message": f"Status of #{comp_id}"},
        headers=headers_a,
    )
    assert status_res.status_code == 200
    assert status_res.json()["data"]["complaint_id"] == comp_id

    explain_res = client.post(
        "/api/v1/chat",
        json={"message": f"Explain #{comp_id}"},
        headers=headers_a,
    )
    assert explain_res.status_code == 200
    assert explain_res.json()["intent"] == "explain_complaint"
    assert "Priority Score:" in explain_res.json()["reply"]

    # 3. Citizen B cannot view Citizen A's complaint via chat
    other_res = client.post(
        "/api/v1/chat",
        json={"message": f"Status of #{comp_id}"},
        headers=headers_b,
    )
    assert other_res.status_code == 200
    assert "couldn't find complaint" in other_res.json()["reply"].lower()

    # 4. Citizen A withdraws complaint right in chat
    wd_res = client.post(
        "/api/v1/chat",
        json={"message": f"Withdraw #{comp_id}"},
        headers=headers_a,
    )
    assert wd_res.status_code == 200
    assert wd_res.json()["intent"] == "complaint_withdrawn"
    assert wd_res.json()["data"]["status"] == "withdrawn"

    # 5. Citizen cannot access authority overview analytics
    rbac_res = client.post(
        "/api/v1/chat",
        json={"message": "Show overview"},
        headers=headers_a,
    )
    assert rbac_res.status_code == 200
    assert rbac_res.json()["intent"] == "rbac_restricted"


def test_realtime_websocket_multiturn_submit_and_live_push():
    citizen_tok = _register_user("citizen")
    officer_tok = _register_user("officer")

    with client.websocket_connect(f"/api/v1/chat/ws?token={officer_tok}") as officer_ws:
        off_hello = officer_ws.receive_json()
        assert off_hello["type"] == "connected"

        with client.websocket_connect(f"/api/v1/chat/ws?token={citizen_tok}") as citizen_ws:
            cit_hello = citizen_ws.receive_json()
            assert cit_hello["type"] == "connected"

            # Multi-turn Step 1: citizen describes issue over WebSocket
            citizen_ws.send_json({
                "type": "message",
                "message": "There is a deep pothole near FC Road",
                "context": {"latitude": 18.5284, "longitude": 73.8412},
            })
            frames, draft_payload = _recv_until_response(citizen_ws)
            assert any(f.get("type") == "stream_chunk" for f in frames)
            assert draft_payload["intent"] == "file_issue_helper"

            # Multi-turn Step 2: citizen confirms submission in chat (session remembers pending_draft!)
            citizen_ws.send_json({"type": "message", "message": "Confirm & submit"})
            _, created_payload = _recv_until_response(citizen_ws)
            assert created_payload["intent"] == "complaint_created"
            new_id = created_payload["data"]["complaint_id"]

            # Officer receives real-time live_event alert about the newly filed complaint!
            off_live = _recv_next_live_event(officer_ws)
            assert off_live["event"] == "complaint_created"
            assert off_live["data"]["complaint_id"] == new_id

            # Officer updates complaint status directly through WebSocket chat
            officer_ws.send_json({"type": "message", "message": f"Mark #{new_id} in progress"})
            _, upd_payload = _recv_until_response(officer_ws)
            assert upd_payload["intent"] == "authority_status_updated"
            assert upd_payload["data"]["status"] == "in_progress"

            # Citizen receives live_event status notification in real time!
            cit_live = _recv_next_live_event(citizen_ws)
            assert cit_live["event"] == "complaint_status_updated"
            assert cit_live["data"]["complaint_id"] == new_id
            assert cit_live["data"]["status"] == "in_progress"


def test_authority_workforce_and_departments_queries():
    officer_tok = _register_user("officer")
    headers = {"Authorization": f"Bearer {officer_tok}"}

    off_res = client.post("/api/v1/chat", json={"message": "List officers"}, headers=headers)
    assert off_res.status_code == 200
    assert off_res.json()["intent"] == "authority_officers"

    dept_res = client.post("/api/v1/chat", json={"message": "Show department workload"}, headers=headers)
    assert dept_res.status_code == 200
    assert dept_res.json()["intent"] == "authority_departments"


def test_natural_area_and_live_count_queries():
    citizen_tok = _register_user("citizen")
    headers = {"Authorization": f"Bearer {citizen_tok}"}

    # Ask "what is issue in my area" without GPS -> returns live DB active issues, not generic help!
    area_res = client.post("/api/v1/chat", json={"message": "what is issue in my area"}, headers=headers)
    assert area_res.status_code == 200
    assert area_res.json()["intent"] == "nearby_check"

    # Ask live count question -> returns live DB count
    cnt_res = client.post("/api/v1/chat", json={"message": "How many potholes are open?"}, headers=headers)
    assert cnt_res.status_code == 200
    assert cnt_res.json()["intent"] == "live_query"
    assert "count" in cnt_res.json()["data"]
