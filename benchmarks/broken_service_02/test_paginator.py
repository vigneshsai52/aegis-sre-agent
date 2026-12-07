import pytest
from paginator import paginate_items


def test_first_page_returns_first_slice():
    data = list(range(1, 26))
    res = paginate_items(data, page=1, page_size=10)
    assert res["items"] == [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
    assert res["total_pages"] == 3


def test_second_page_returns_middle_slice():
    data = list(range(1, 26))
    res = paginate_items(data, page=2, page_size=10)
    assert res["items"] == [11, 12, 13, 14, 15, 16, 17, 18, 19, 20]


def test_invalid_page_raises_value_error():
    with pytest.raises(ValueError):
        paginate_items([1, 2, 3], page=0, page_size=5)