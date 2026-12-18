from django.core.management.base import BaseCommand
from django.db import transaction
from bookings.models import Author, Book, Tag


class Command(BaseCommand):
    help = "Seed 60 authors, 60 books, and 5 tags for N+1 query benchmarking."

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset",
            action="store_true",
            help="Delete existing Book, Author, and Tag rows before seeding.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if options["reset"]:
            # Clear M2M links and models in dependency order
            Book.tags.through.objects.all().delete()
            Book.objects.all().delete()
            Author.objects.all().delete()
            Tag.objects.all().delete()

        # Create 5 tags for M2M relations
        tags = [
            Tag.objects.get_or_create(name=f"tag-{i}")[0]
            for i in range(5)
        ]

        # Create 60 authors and 60 books (1 + 60 + 60 = 121 baseline queries)
        authors = [Author(name=f"Author {i}") for i in range(60)]
        Author.objects.bulk_create(authors)
        created_authors = list(Author.objects.order_by("id")[:60])

        books = [
            Book(title=f"Book {i}", author=created_authors[i])
            for i in range(60)
        ]
        Book.objects.bulk_create(books)
        created_books = list(Book.objects.order_by("id")[:60])

        through_model = Book.tags.through
        m2m_rows = [
            through_model(book_id=book.id, tag_id=tags[idx % len(tags)].id)
            for idx, book in enumerate(created_books)
        ]
        through_model.objects.bulk_create(m2m_rows, ignore_conflicts=True)

        self.stdout.write(
            self.style.SUCCESS(
                f"Seeded {len(created_authors)} authors, {len(created_books)} books, "
                f"and {len(tags)} tags."
            )
        )