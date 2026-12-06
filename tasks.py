import json
import os
import sqlite3
from contextlib import closing
from pathlib import Path

import django
from django.db import connection, transaction
from django.db.models.functions import Coalesce

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from library.models import AvailableTable, Book, BookCopy, BookSelection


RESULTS_PATH = Path(__file__).with_name("results.sqlite3")
SELECTED_BOOK_IDS = (6, 19, 26)  # «Пиковая дама», «Старуха Изергиль», «Бедная Лиза».


def show_catalog():
    tables = (
        AvailableTable.objects.filter(table_type="BASE TABLE")
        .exclude(table_schema__in=("pg_catalog", "information_schema"))
        .order_by("table_schema", "table_name")
        .values_list("table_schema", "table_name")
    )
    print("Доступные таблицы:")
    for schema, table in tables:
        print(f"  {schema}.{table}")

    print("Поля общих таблиц:")
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT table_name, column_name, data_type
            FROM information_schema.columns
            WHERE table_schema = 'library' AND table_name IN ('books', 'copies')
            ORDER BY table_name, ordinal_position
            """
        )
        for table, column, data_type in cursor.fetchall():
            print(f"  library.{table}.{column}: {data_type}")

    print("Книг в общем каталоге:", Book.objects.count())
    print("Первые пять строк library.books:", list(Book.objects.order_by("id").values()[:5]))
    print("Первые пять строк library.copies:", list(BookCopy.objects.order_by("book_id").values()[:5]))
    print("Связь книги с экземплярами:", BookCopy.objects.values(
        "book__id", "book__title", "book_id", "total_copies", "available_copies"
    ).get(book_id=SELECTED_BOOK_IDS[0]))


def run_tasks():
    # 1. Книги Карамзина.
    karamzin_books = list(
        Book.objects.filter(author="Карамзин").order_by("id").values("id", "title")
    )

    # 2. Пять самых ранних книг.
    earliest_books = list(
        Book.objects.order_by("publication_year", "id").values(
            "id", "title", "publication_year"
        )[:5]
    )

    # 3. Все поэмы и их остатки, включая нулевые.
    poems = list(
        Book.objects.filter(genre="поэма")
        .annotate(available_copies=Coalesce("bookcopy__available_copies", 0))
        .order_by("id")
        .values("id", "title", "available_copies")
    )

    # 4. В library.copies каждой книге соответствует максимум одна строка.
    unavailable_count = BookCopy.objects.filter(available_copies=0).count()

    # 5. Повторный запуск оставляет уже добавленные книги в подборке.
    with transaction.atomic():
        BookSelection.objects.bulk_create(
            [BookSelection(book_id=book_id) for book_id in SELECTED_BOOK_IDS],
            ignore_conflicts=True,
        )
        selection = list(
            BookSelection.objects.order_by("book_id").values_list("book_id", flat=True)
        )

    return karamzin_books, earliest_books, poems, unavailable_count, selection


def save_results(results):
    with closing(sqlite3.connect(RESULTS_PATH)) as database, database:
        database.execute(
            """
            CREATE TABLE IF NOT EXISTS results (
                task_no INTEGER PRIMARY KEY,
                result_json TEXT NOT NULL
            )
            """
        )
        database.executemany(
            """
            INSERT INTO results (task_no, result_json) VALUES (?, ?)
            ON CONFLICT (task_no) DO UPDATE SET result_json = excluded.result_json
            """,
            (
                (task_no, json.dumps(result, ensure_ascii=False))
                for task_no, result in enumerate(results, start=1)
            ),
        )


def main():
    show_catalog()
    results = run_tasks()
    headings = (
        "Книги Карамзина",
        "Пять самых ранних книг",
        "Доступные экземпляры поэм",
        "Число книг вне наличия",
        "ID книг в личной подборке",
    )
    for task_no, (heading, result) in enumerate(zip(headings, results), start=1):
        print(f"\n{task_no}. {heading}")
        print(json.dumps(result, ensure_ascii=False, indent=2))

    save_results(results)
    print(f"\nСохранённые данные из {RESULTS_PATH.name}:")
    with closing(sqlite3.connect(RESULTS_PATH)) as database:
        for task_no, result_json in database.execute(
            "SELECT task_no, result_json FROM results ORDER BY task_no"
        ):
            print(f"{task_no}. {result_json}")


if __name__ == "__main__":
    main()
