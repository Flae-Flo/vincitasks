import ast
from pathlib import Path


def test_sql_injection(client):
    client.post("/tasks", json={"title": "Tache confidentielle"})

    response = client.get(
        "/tasks/search",
        query_string={"q": "' OR '1'='1"}
    )

    assert response.status_code == 200
    assert response.get_json() == []


def test_unsafe_yaml(client):
    payload = "!!python/object/apply:os.system ['']"

    response = client.post(
        "/tasks/import",
        data=payload,
        content_type="application/x-yaml"
    )

    assert response.status_code == 400


def test_debug_disabled():
    source = Path("wsgi.py").read_text(encoding="utf-8")
    tree = ast.parse(source)

    for node in ast.walk(tree):
        if isinstance(node, ast.keyword) and node.arg == "debug":
            assert not (
                isinstance(node.value, ast.Constant)
                and node.value.value is True
            )


def test_localhost_only():
    source = Path("wsgi.py").read_text(encoding="utf-8")
    tree = ast.parse(source)

    for node in ast.walk(tree):
        if isinstance(node, ast.keyword) and node.arg == "host":
            assert not (
                isinstance(node.value, ast.Constant)
                and node.value.value == "0.0.0.0"
            )
