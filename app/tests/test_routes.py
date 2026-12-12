from app import app


def test_metrics_endpoint_returns_200():
    client = app.test_client()
    resp = client.get("/metrics")
    assert resp.status_code == 200
    assert b"gharkadabba_orders_total" in resp.data


def test_chef_route_renders_page():
    client = app.test_client()
    resp = client.get("/chef")
    assert resp.status_code == 200
    assert b"Home Chef Menu Publisher" in resp.data
