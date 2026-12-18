from django.http import JsonResponse
from ..models import Book


def book_list_unoptimized(request):
    # Lazy QuerySet: triggers 1 query for books, then N queries for author
    # and N queries for tags when evaluated inside the loop (1 + 60 + 60 = 121).
    books = Book.objects.all()
    payload = []

    for book in books:
        tag_names = [tag.name for tag in book.tags.all()]
        payload.append(
            {
                "id": book.id,
                "title": book.title,
                "author": book.author.name,
                "tags": tag_names,
            }
        )

    return JsonResponse({"books": payload, "count": len(payload)})


def book_list_optimized(request):
    # select_related joins Author in SQL; prefetch_related fetches Tag rows in batch.
    # Total queries drop from 121 to 2 for this dataset.
    books = Book.objects.select_related("author").prefetch_related("tags")
    payload = []

    for book in books:
        tag_names = [tag.name for tag in book.tags.all()]
        payload.append(
            {
                "id": book.id,
                "title": book.title,
                "author": book.author.name,
                "tags": tag_names,
            }
        )

    return JsonResponse({"books": payload, "count": len(payload)})