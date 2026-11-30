# client-merge

Сервис объединяет клиентов CRM и 1С в одного по общим телефонам и email.
Результат публикуется как `clients.json` через GitHub Pages.

## Запуск

    pip install -e ".[dev]"
    API_TOKEN=... python -m client_merge
    ruff check . && ruff format --check . && mypy src tests && pytest

## Как работает

- нормализация телефонов в +7XXXXXXXXXX и email в lowercase, невалидные контакты отбрасываются
- записи CRM со status spam и записи без валидных контактов исключаются до объединения
- служебные контакты определяются по числу различных клиентов, которых они связывают (3 и более)
- объединение транзитивное через union find по остальным контактам
- токен хранится в GitHub Secrets (API_TOKEN) и передается через переменную окружения
