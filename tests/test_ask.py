import pytest

from app.config import settings
from app.database import get_readonly_db
from app.exceptions import UnsafeSqlError
from app.llm import get_llm_client
from app.main import app
from app.schemas import SqlDraft
from app.services import check_select_only
from tests.fakes import FakeClient, FakeResponse, FakeUsage


@pytest.fixture
def fake_sql_llm(db_session):
    def make(sql):
        response = FakeResponse(
            content=[],
            stop_reason="end_turn",
            usage=FakeUsage(100, 50),
            model="fake-model",
            parsed_output=SqlDraft(sql=sql),
        )
        fake = FakeClient(response)
        app.dependency_overrides[get_llm_client] = lambda: fake
        app.dependency_overrides[get_readonly_db] = lambda: db_session
        return fake

    yield make

    app.dependency_overrides.pop(get_llm_client, None)
    app.dependency_overrides.pop(get_readonly_db, None)


def test_check_select_only_accepts_select():
    check_select_only("SELECT count(*) FROM orders")


def test_check_select_only_rejects_delete():
    with pytest.raises(UnsafeSqlError):
        check_select_only("DELETE FROM orders")


def test_rejects_more_than_one_instruction():
    with pytest.raises(UnsafeSqlError):
        check_select_only("SELECT 1; DROP TABLE orders")


def test_rejects_hidden_delete():
    with pytest.raises(UnsafeSqlError):
        check_select_only(
            "WITH removed AS (DELETE FROM orders RETURNING *) SELECT * FROM remove"
        )


def test_parseerror_throws_unsafesqlerror():
    with pytest.raises(UnsafeSqlError):
        check_select_only("to nie jest SQL")


def test_ask_returns_rows(operator_client, order, fake_sql_llm):
    fake_sql_llm("SELECT count(*) AS orders FROM orders")

    response = operator_client.post("/ask", json={"question": "How many orders?"})

    assert response.status_code == 200
    assert response.json()["rows"] == [{"orders": 1}]


def test_ask_returns_empty_rows(operator_client, fake_sql_llm):
    fake_sql_llm(None)

    response = operator_client.post("/ask", json={"question": "How many orders?"})

    assert response.status_code == 200
    assert response.json()["sql"] == None
    assert response.json()["rows"] == []


def test_ask_rejects_unsafe_sql_with_422(operator_client, order, fake_sql_llm):
    fake_sql_llm("DELETE FROM orders")

    response = operator_client.post("/ask", json={"question": "How many orders?"})

    assert response.status_code == 422

    response = operator_client.get("/orders")

    assert len(response.json()) == 1


def test_not_logged_in_user_gets_401(client, order, fake_sql_llm):
    fake_sql_llm("SELECT 1")

    response = client.post("/ask", json={"question": "How many orders?"})

    assert response.status_code == 401


def test_ask_without_readonly_url_returns_503(
    monkeypatch,
    operator_client,
):
    monkeypatch.setattr(settings, "readonly_database_url", None)

    response = operator_client.post("/ask", json={"question": "How many orders?"})

    assert response.status_code == 503
