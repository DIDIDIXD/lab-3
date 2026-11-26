from django.urls import path
from . import views

app_name = 'books'

urlpatterns = [
    path('', views.add_book, name='add'),
    path('upload/', views.upload_file, name='upload'),
    path('files/', views.file_list, name='files'),

    # 4 лаб: AJAX-эндпоинт поиска (возвращает JSON, не HTML).
    path('api/db/search/', views.db_search, name='db_search'),

    # 4 лаб: маршруты редактирования и удаления записи по id.
    path('db/<int:pk>/edit/', views.book_edit, name='book_edit'),
    path('db/<int:pk>/delete/', views.book_delete, name='book_delete'),
]