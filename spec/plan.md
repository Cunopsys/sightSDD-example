---
id: feat-favorites
doc: plan
status: in-review
resources: [cmp:favorites]
---

# Plan · План

Test the existing SQLite store with a fresh database for each test.
Both tasks exercise the same component. Allow one change to its contract at a time.
The reviewer checks the merged test files and runs them again in a clean clone.

Проверяем готовое хранилище SQLite. Для каждого теста создаём новую базу.
Обе задачи проверяют один компонент. Договоримся менять его контракт по очереди.
После слияния проверяющий сверит файлы тестов и повторит запуск в чистом клоне.
