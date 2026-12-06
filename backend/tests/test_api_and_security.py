def _auth_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_public_endpoints(client):
    r = client.get("/api/v1/health")
    assert r.status_code == 200
    assert r.json()["status"] == "healthy"

    r_latest = client.get("/api/v1/index/latest")
    assert r_latest.status_code == 200
    data = r_latest.json()
    assert data["base_index_value"] == 100.0
    assert data["synthetic_demo_mode"] is True
    assert data["yoy_change_pct"] is None

    assert client.get("/api/v1/index/history").status_code == 200
    assert client.get("/api/v1/index/daily").status_code == 200
    assert client.get("/api/v1/index/monthly").status_code == 200

    routes_resp = client.get("/api/v1/routes")
    assert routes_resp.status_code == 200
    assert routes_resp.json()["total"] == 10

    del_bom = client.get("/api/v1/routes/DEL-BOM")
    assert del_bom.status_code == 200
    assert del_bom.json()["route_code"] == "DEL-BOM"

    assert client.get("/api/v1/routes/NON-EXISTENT").status_code == 404
    assert client.get("/api/v1/routes/DEL-BOM/history").status_code == 200
    assert client.get("/api/v1/airlines").status_code == 200
    assert client.get("/api/v1/sources").status_code == 200

    analytics_resp = client.get("/api/v1/analytics")
    assert analytics_resp.status_code == 200
    assert analytics_resp.json()["has_data"] is True

    assert client.get("/api/v1/data-quality").status_code == 200
    assert client.get("/api/v1/methodology").status_code == 200


def test_report_exports(client):
    csv_r = client.get("/api/v1/reports/export?format=csv")
    assert csv_r.status_code == 200
    assert "APIx" in csv_r.text

    xlsx_r = client.get("/api/v1/reports/export?format=xlsx")
    assert xlsx_r.status_code == 200
    assert len(xlsx_r.content) > 500

    pdf_r = client.get("/api/v1/reports/export?format=pdf")
    assert pdf_r.status_code == 200
    assert pdf_r.content[:4] == b"%PDF"


def test_security_rbac_and_auth_lifecycle(client):
    # Unauthenticated admin route blocked
    assert client.get("/api/v1/admin/overview").status_code == 401

    # Invalid credentials rejected
    bad = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@apix.gov.in", "password": "WrongPassword!"},
    )
    assert bad.status_code == 401

    # Analyst login succeeds, can access overview, forbidden from admin-only /users
    analyst_login = client.post(
        "/api/v1/auth/login",
        json={"email": "analyst@apix.gov.in", "password": "Analyst@APIx2026"},
    )
    assert analyst_login.status_code == 200
    analyst_token = analyst_login.json()["access_token"]

    assert client.get("/api/v1/admin/overview", headers=_auth_header(analyst_token)).status_code == 200
    assert client.get("/api/v1/admin/users", headers=_auth_header(analyst_token)).status_code == 403

    # Admin login succeeds & can access /users and /audit-logs
    admin_login = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@apix.gov.in", "password": "Admin@APIx2026"},
    )
    assert admin_login.status_code == 200
    admin_token = admin_login.json()["access_token"]

    assert client.get("/api/v1/admin/users", headers=_auth_header(admin_token)).status_code == 200
    assert client.get("/api/v1/admin/audit-logs", headers=_auth_header(admin_token)).status_code == 200

    # Logout revokes session
    logout_r = client.post("/api/v1/auth/logout", headers=_auth_header(analyst_token))
    assert logout_r.status_code == 200
    assert client.get("/api/v1/auth/me", headers=_auth_header(analyst_token)).status_code == 401


def test_contact_validation_and_submission(client):
    bad = client.post("/api/v1/contact", json={"name": "A", "email": "not-an-email", "subject": "Hi", "message": "Short"})
    assert bad.status_code == 422

    ok = client.post(
        "/api/v1/contact",
        json={
            "name": "Dr. Kavita Rao",
            "email": "k.rao@mospi.gov.in",
            "organization": "MoSPI",
            "subject": "CPI Methodology Inquiry",
            "message": "Requesting technical notes on booking-window basket weighting.",
        },
    )
    assert ok.status_code == 200
    assert ok.json()["status"] == "received"

