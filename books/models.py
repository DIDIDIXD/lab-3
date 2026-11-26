from django.db import models


class Book(models.Model):
    title = models.CharField(max_length=200, verbose_name='Название')
    author = models.CharField(max_length=200, verbose_name='Автор')
    year = models.PositiveIntegerField(verbose_name='Год')
    isbn = models.CharField(max_length=20, blank=True, default='', verbose_name='ISBN')
    pages = models.PositiveIntegerField(default=0, verbose_name='Страниц')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        # Защита от дубликатов на уровне БД
        constraints = [
            models.UniqueConstraint(
                fields=['title', 'author', 'year', 'isbn'],
                name='unique_book',
            )
        ]
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.title} — {self.author} ({self.year})'

    # используется при сохранении в файл
    def to_dict(self):
        return {
            'title': self.title,
            'author': self.author,
            'year': self.year,
            'isbn': self.isbn,
            'pages': self.pages,
        }