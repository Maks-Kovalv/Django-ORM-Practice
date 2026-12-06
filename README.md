# Практика по базам данных

Вариант `41443`, учебный логин `student_52`. Скопируй `.env.example` в `.env` рядом с `manage.py` и укажи `NEON_USER=student_52` и выданный пароль в `NEON_PASSWORD`.

В терминале Windows:

```text
py -m venv .venv
./.venv/Scripts/python.exe -m pip install -r requirements.txt
./.venv/Scripts/python.exe tasks.py
```

Скрипт показывает структуру каталога и результаты пяти пунктов, добавляет три книги в личную подборку и обновляет `results.sqlite3` рядом с `tasks.py`. На последнем шаге скрипт заново открывает SQLite и выводит сохранённые результаты. При повторном запуске дубликаты в подборке и SQLite не создаются.

`queries.txt` содержит четыре SQL-запроса для сверки с Django ORM. `task5.txt` содержит SQL для добавления выбранных книг. Оба файла рассчитаны на выполнение в учебной PostgreSQL под своим логином.

Для сдачи: `tasks.py`, `task5.txt`, `queries.txt`, `results.sqlite3`.
