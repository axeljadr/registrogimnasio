def paginar(query_result, page, per_page=20):
    total = len(query_result)
    total_pages = max(1, (total + per_page - 1) // per_page)
    page = max(1, min(page, total_pages))
    inicio = (page - 1) * per_page
    fin = inicio + per_page
    return {
        'items': query_result[inicio:fin],
        'page': page,
        'total_pages': total_pages,
        'total': total,
        'has_prev': page > 1,
        'has_next': page < total_pages,
    }