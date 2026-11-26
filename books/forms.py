from django import forms
from .models import Book


class BookForm(forms.Form):
    # Поля книги. Виджеты с class='form-control' — чтобы Bootstrap красиво оформил.
    title = forms.CharField(max_length=200, label='Название',
        widget=forms.TextInput(attrs={'class': 'form-control'}))
    author = forms.CharField(max_length=200, label='Автор',
        widget=forms.TextInput(attrs={'class': 'form-control'}))
    year = forms.IntegerField(label='Год', min_value=1000, max_value=2100,
        widget=forms.NumberInput(attrs={'class': 'form-control'}))
    isbn = forms.CharField(max_length=20, required=False, label='ISBN',
        widget=forms.TextInput(attrs={'class': 'form-control'}))
    pages = forms.IntegerField(min_value=0, required=False, initial=0, label='Страниц',
        widget=forms.NumberInput(attrs={'class': 'form-control'}))

    # 4 лаб: выбор «куда сохранять» — в файл или в БД.
    # RadioSelect — две радиокнопки. initial='file' — по умолчанию файл.
    destination = forms.ChoiceField(
        choices=[('file', 'В файл'), ('db', 'В базу данных')],
        label='Куда сохранить',
        initial='file',
        widget=forms.RadioSelect,
    )

    # Формат файла. required=False, потому что нужен только если выбрано «В файл».
    format = forms.ChoiceField(
        choices=[('json', 'JSON'), ('xml', 'XML')],
        label='Формат файла',
        initial='json',
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'}),
    )

    # 4 лаб: общая валидация формы.
    # Если выбрано «В файл», а формат не указан — добавляем ошибку к полю format.
    def clean(self):
        cleaned = super().clean()
        if cleaned.get('destination') == 'file' and not cleaned.get('format'):
            self.add_error('format', 'Выберите формат файла.')
        return cleaned


# 4 лаб: форма для редактирования существующей записи БД.
# ModelForm сам подставит поля модели и сохранит изменения в тот же объект.
class BookModelForm(forms.ModelForm):
    class Meta:
        model = Book
        fields = ['title', 'author', 'year', 'isbn', 'pages']
        # Виджеты — чтобы поля были с Bootstrap-классами и с min/max в HTML.
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'author': forms.TextInput(attrs={'class': 'form-control'}),
            'year': forms.NumberInput(attrs={'class': 'form-control', 'min': 1000, 'max': 2100}),
            'isbn': forms.TextInput(attrs={'class': 'form-control'}),
            'pages': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
        }

    # Проверка года на сервере (не только в HTML).
    def clean_year(self):
        year = self.cleaned_data['year']
        if not (1000 <= year <= 2100):
            raise forms.ValidationError('Год должен быть в диапазоне 1000–2100.')
        return year

    # Проверка страниц.
    def clean_pages(self):
        pages = self.cleaned_data['pages']
        if pages < 0:
            raise forms.ValidationError('Количество страниц не может быть отрицательным.')
        return pages

    # Проверка ISBN (если заполнен): 10 или 13 цифр, дефисы допускаются.
    def clean_isbn(self):
        isbn = self.cleaned_data.get('isbn', '')
        if isbn:
            digits = isbn.replace('-', '')
            if not digits.isdigit() or len(digits) not in (10, 13):
                raise forms.ValidationError('ISBN должен содержать 10 или 13 цифр.')
        return isbn


class UploadForm(forms.Form):
    file = forms.FileField(
        label='Файл JSON или XML',
        widget=forms.FileInput(attrs={'class': 'form-control', 'accept': '.json,.xml'}),
    )

    # 4 лаб: проверка расширения и размера файла ДО сохранения на диск.
    def clean_file(self):
        f = self.cleaned_data['file']
        ext = f.name.rsplit('.', 1)[-1].lower()
        if ext not in ('json', 'xml'):
            raise forms.ValidationError('Разрешены только .json и .xml')
        if f.size > 5 * 1024 * 1024:
            raise forms.ValidationError('Размер файла не более 5 МБ.')
        return f