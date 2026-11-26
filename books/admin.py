from django.contrib import admin
from .models import Book


# 4 лаб: регистрация модели в админке + настройки списка.
@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ('title', 'author', 'year', 'isbn', 'pages')  # колонки в списке
    search_fields = ('title', 'author', 'isbn')  # поиск в админке
    list_filter = ('year',)  # фильтр справа

