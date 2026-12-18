from django.test import TestCase
from django.urls import reverse
from .models import Author, Book, Tag

# python manage.py shell -c "import statistics, time; from django.test import Client; c = Client(); times = [((t0 := time.perf_counter()), c.get('/books/optimized/'), time.perf_counter() - t0)[2] * 1000 for _ in range(15)]; print(f'Median (ms): {statistics.median(times):.2f}')"

class BookListQueryCountTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        # Create 60 authors, 60 books, and 5 tags to match the 1 + 60 + 60 scenario
        tags = [Tag.objects.create(name=f"tag-{i}") for i in range(5)]
        books = []

        for idx in range(60):
            author = Author.objects.create(name=f"Author {idx}")
            books.append(Book(title=f"Book {idx}", author=author))

        created_books = Book.objects.bulk_create(books)

        # Attach tags to each book through the M2M join table
        through_model = Book.tags.through
        m2m_links = [
            through_model(book_id=book.id, tag_id=tags[idx % len(tags)].id)
            for idx, book in enumerate(created_books)
        ]
        through_model.objects.bulk_create(m2m_links)

    def test_unoptimized_endpoint_runs_121_queries(self):
        # Verify the baseline N+1 query count before optimization
        url = reverse("book-list-unoptimized")
        with self.assertNumQueries(121):
            response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["count"], 60)

    def test_optimized_endpoint_runs_2_queries(self):
        # Guard against future N+1 regressions after applying ORM optimizations
        url = reverse("book-list-optimized")
        with self.assertNumQueries(2):
            response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["count"], 60)