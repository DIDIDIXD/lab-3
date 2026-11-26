from django.test import TestCase
from django.urls import reverse
from .models import Book


class BookTests(TestCase):
    # 4 лаб: проверяем, что дубликат не попадает в БД.
    def test_duplicate_not_added(self):
        data = dict(title='A', author='B', year=2000, isbn='', pages=10)
        Book.objects.create(**data)
        resp = self.client.post(reverse('books:add'), {
            **data, 'destination': 'db', 'format': 'json'
        })
        self.assertEqual(Book.objects.count(), 1)             # записей всё ещё 1
        self.assertContains(resp, 'дубликат', status_code=200) # есть сообщение

    # 4 лаб: проверяем AJAX-поиск.
    def test_ajax_search(self):
        Book.objects.create(title='Война и мир', author='Толстой', year=1869)
        Book.objects.create(title='Анна Каренина', author='Толстой', year=1877)
        r = self.client.get(reverse('books:db_search') + '?q=Война')
        self.assertEqual(r.json()['count'], 1)  # нашлась только одна