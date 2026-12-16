# Пример sightSDD · Избранное в интернет-магазине

[English](README.md) · **Русский**

Сэм дважды добавляет синий рюкзак в избранное. При следующем входе в списке должен быть один синий рюкзак. Если Сэм уберёт его, у Ли такой же рюкзак должен остаться.

## Проверить на Python

Откройте каталог примера и выполните две команды. Нужен только Python 3.11 или новее. Устанавливать зависимости и запускать Docker пока не придётся.

```sh
python favorites.py
python -m unittest discover -s tests -v
```

```text
saved: ['blue', 'green']
removed blue: ['green']
```

Каждая операция заново открывает временный файл SQLite. [Тест сохранения](tests/test_save.py) проверяет, что список сохраняется без дублей. [Тест удаления](tests/test_remove.py) проверяет, что другой товар и список другого покупателя остались на месте. Ожидайте `Ran 2 tests` и `OK`.

## Дать работу двум агентам

По [требованиям](spec/requirements.md) составили [две задачи](spec/tasks.md) без зависимостей между ними. Тесты лежат в разных файлах, но в [плане](spec/plan.md) им назначен один компонент `cmp:favorites`. Что произойдёт, если Боб запросит задачу, пока с компонентом работает Алиса?

Для этого шага понадобятся Git и запущенный локально Docker. Скачайте [sightSDD Edition 2](https://github.com/Cunopsys/sightSDD/releases/latest) и распакуйте рядом с примером так, чтобы по пути `../sightSDD/pyproject.toml` был файл. Создайте окружение командой `python -m venv .venv`. Активируйте его с помощью `source .venv/bin/activate` в Linux или macOS, `source .venv/Scripts/activate` в Git Bash или `.\.venv\Scripts\Activate.ps1` в PowerShell.

До `docker pull` проверьте активный контекст командами `docker context show` и `docker context inspect`. Убедитесь, что Docker работает на вашей машине. Если задана переменная `DOCKER_HOST`, проверьте и её.

```sh
python -m pip install "../sightSDD[coord]"
docker pull postgres:18-alpine
python team.py
```

[team.py](team.py) запускает настоящий CLI `sdd`. Начинает с кода хранилища без тестов, затем добавляет готовые тесты из двух клонов Git под разными именами агентов. Все роли, включая ревью, выполняет скрипт. Аккаунт у поставщика ИИ и сервер Git не нужны. Скрипт создаёт свой контейнер PostgreSQL на случайном порту локального компьютера. При штатном завершении и при обработанных ошибках скрипт удаляет этот контейнер и временные репозитории. При принудительной остановке процесса они могут остаться.

## Ожидаемый вывод

```text
alice T-01 claim OK
bob T-02 blocked by alice T-01 on cmp:favorites
alice T-01 release(done) + integrate OK
bob T-02 claim OK
bob T-02 release(done) + integrate OK
maintainer: Gate 4 blocked (missing unit evidence)
reviewer: both tests OK
maintainer: Gate 4 OK, status done
```

Два отказа входят в сценарий. Первая команда `sdd coord claim` для T-02 должна вернуть код 2 и указать на T-01 Алисы и общий компонент. Боб повторяет заявку, когда Алиса освобождает ресурс и `sdd integrate` вливает её работу. Второй отказ даёт Gate 4 — итоговая приёмка. Проверяющий сверяет авторов в Git и файлы тестов в чистом клоне, заново запускает тесты и записывает результаты. После этого ответственный за приёмку подтверждает четыре критерия и принимает работу.

Проверено с sightSDD 0.2.1. [Руководство по платформе](https://github.com/Cunopsys/sightSDD/blob/main/README.ru.md) · [Apache-2.0](LICENSE)
