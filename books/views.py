from django.conf import settings
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import IntegrityError              # 4 лаб: ловим нарушение UniqueConstraint
from django.http import JsonResponse              # 4 лаб: для AJAX-ответа
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import BookForm, BookModelForm, UploadForm   # 4 лаб: +BookModelForm
from .models import Book                                  # 4 лаб: работаем с БД
from .utils import allowed_extension, list_files, parse_file, safe_filename, save_file


# ---------- ДОБАВЛЕНИЕ (файл ИЛИ БД) ----------

def add_book(request):
    if request.method == 'POST':
        form = BookForm(request.POST)
        if form.is_valid():
            # Собираем данные из формы в словарь (как раньше).
            data = {
                'title': form.cleaned_data['title'],
                'author': form.cleaned_data['author'],
                'year': form.cleaned_data['year'],
                'isbn': form.cleaned_data['isbn'],
                'pages': form.cleaned_data['pages'] or 0,
            }
            # 4 лаб: смотрим, куда сохранять.
            destination = form.cleaned_data['destination']

            if destination == 'db':
                # 4 лаб: проверка на дубликат в БД по 4 полям.
                exists = Book.objects.filter(
                    title=data['title'],
                    author=data['author'],
                    year=data['year'],
                    isbn=data['isbn'],
                ).exists()
                if exists:
                    # Дубликат — сообщение об ошибке и остаёмся на форме.
                    messages.error(
                        request,
                        'Такая запись уже есть в базе данных — дубликат не добавлен.'
                    )
                    return render(request, 'books/book_form.html', {'form': form})
                try:
                    # 4 лаб: сохраняем в БД.
                    Book.objects.create(**data)
                except IntegrityError:
                    # Страховка: если гонка и constraint всё же сработал.
                    messages.error(request, 'Дубликат записи в БД — не добавлено.')
                    return render(request, 'books/book_form.html', {'form': form})
                messages.success(request, 'Запись сохранена в базу данных.')
            else:
                # Старое поведение: сохраняем в файл выбранного формата.
                path = save_file([data], form.cleaned_data['format'])
                messages.success(request, f'Сохранено в файл {path.name}')

            return redirect('books:files')
    else:
        form = BookForm()
    return render(request, 'books/book_form.html', {'form': form})


# Загрузка файла, кроме clean_file в форме

def upload_file(request):
    if request.method == 'POST':
        form = UploadForm(request.POST, request.FILES)
        if form.is_valid():
            f = form.cleaned_data['file']
            ext = allowed_extension(f.name)
            if not ext:
                messages.error(request, 'Разрешены только .json и .xml')
                return redirect('books:upload')

            settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
            path = settings.UPLOAD_DIR / safe_filename(ext)
            with open(path, 'wb+') as dest:
                for chunk in f.chunks():
                    dest.write(chunk)

            try:
                parse_file(path, ext)
            except ValidationError as e:
                path.unlink(missing_ok=True)
                messages.error(request, f'Файл невалиден и удалён: {e.messages[0]}')
            else:
                messages.success(request, f'Файл {path.name} загружен.')
                return redirect('books:files')
    else:
        form = UploadForm()
    return render(request, 'books/upload.html', {'form': form})


# ---------- Список файлы или БД

def file_list(request):
    """Страница «Данные»: выбор источника через ?source=files|db."""
    # 4 лаб: параметр source из URL, по умолчанию — файлы.
    source = request.GET.get('source', 'files')

    if source == 'db':
        # 4 лаб: показываем записи из БД.
        books = Book.objects.all()
        return render(request, 'books/db_list.html', {'books': books, 'source': 'db'})

    # Старое поведение: список файлов.
    files = list_files()
    return render(request, 'books/file_list.html', {'files': files, 'source': 'files'})


# AJAX- поиск в БД

# 4 лаб: эндпоинт, который возвращает JSON — вызывается через fetch() из JS.
def db_search(request):
    """AJAX: поиск по текстовым полям title/author/isbn."""
    q = request.GET.get('q', '').strip()
    qs = Book.objects.all()
    if q:
        from django.db.models import Q
        # Q-объекты объединяются через ИЛИ: совпадение хотя бы в одном поле.
        # icontains — регистронезависимый поиск подстроки.
        qs = qs.filter(
            Q(title__icontains=q) |
            Q(author__icontains=q) |
            Q(isbn__icontains=q)
        )
    # Превращаем QuerySet в список словарей для JSON-ответа.
    data = [
        {
            'id': b.id,
            'title': b.title,
            'author': b.author,
            'year': b.year,
            'isbn': b.isbn,
            'pages': b.pages,
        }
        for b in qs
    ]
    return JsonResponse({'count': len(data), 'results': data})


# редактирование

# 4 лаб: страница редактирования записи по id.
def book_edit(request, pk):
    # get_object_or_404 — если записи нет, вернёт 404 вместо падения.
    book = get_object_or_404(Book, pk=pk)
    if request.method == 'POST':
        # Передаём instance=book, чтобы форма знала, какую запись менять.
        form = BookModelForm(request.POST, instance=book)
        if form.is_valid():
            # 4 лаб: проверка на дубликат среди ДРУГИХ записей.
            # exclude(pk=book.pk) — не сравниваем запись саму с собой.
            dup = Book.objects.filter(
                title=form.cleaned_data['title'],
                author=form.cleaned_data['author'],
                year=form.cleaned_data['year'],
                isbn=form.cleaned_data['isbn'],
            ).exclude(pk=book.pk).exists()
            if dup:
                messages.error(request, 'Такая запись уже есть в БД (дубликат).')
                return render(request, 'books/book_edit.html', {'form': form, 'book': book})
            form.save()  # обновляет существующую строку
            messages.success(request, 'Запись обновлена.')
            return redirect('books:files')
    else:
        # GET: показываем форму с текущими значениями.
        form = BookModelForm(instance=book)
    return render(request, 'books/book_edit.html', {'form': form, 'book': book})


# Удаление

# 4 лаб: удаление записи. GET — страница подтверждения, POST — удаление.
def book_delete(request, pk):
    book = get_object_or_404(Book, pk=pk)
    if request.method == 'POST':
        book.delete()
        messages.success(request, 'Запись удалена.')
        return redirect('books:files')
    return render(request, 'books/book_confirm_delete.html', {'book': book})