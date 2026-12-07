from typing import Any, Dict, List


def paginate_items(items: List[Any], page: int = 1, page_size: int = 10) -> Dict[str, Any]:
    start = page * page_size
    end = start + page_size
    total_items = len(items)
    total_pages = (total_items + page_size - 1) // page_size
    return {
        "page": page,
        "page_size": page_size,
        "total_items": total_items,
        "total_pages": total_pages,
        "items": items[start:end],
    }