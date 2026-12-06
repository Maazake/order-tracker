import pytest

from app.exceptions import UnsafeSqlError
from app.services import check_select_only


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
