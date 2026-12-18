from django.db import models


class Author(models.Model):
    # Store author display name
    name = models.CharField(max_length=120)

    def __str__(self) -> str:
        return self.name


class Tag(models.Model):
    # Store unique label for book categorization
    name = models.CharField(max_length=60, unique=True)

    def __str__(self) -> str:
        return self.name


class Book(models.Model):
    title = models.CharField(max_length=200)
    # Single-valued relation: best suited for select_related
    author = models.ForeignKey(
        Author,
        on_delete=models.CASCADE,
        related_name="books",
    )
    # Multi-valued relation: best suited for prefetch_related
    tags = models.ManyToManyField(
        Tag,
        related_name="books",
        blank=True,
    )

    def __str__(self) -> str:
        return self.title