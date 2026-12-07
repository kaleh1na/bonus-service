# Bonus Service

Практическая работа 6, вариант 4: сервис бонусной программы

## Участники

| GitHub-ник | Имя и фамилия |
| --- | --- |
| [kaleh1na](https://github.com/kaleh1na) | Алехина Ксения |
|  | Алексеев Георгий |
|  | Атаманюк Вячеслав |
|  | Берендюгина Екатерина |

Каждый участник добавляет свой GitHub-ник в таблицу отдельным коммитом

## Структура

```text
src/bonus_service/
    app.py                # Создание приложения
    api.py                # Публичные операции
    service.py            # Начисление, списание и возврат бонусов
    rules.py              # Расчет бонусов и проверки ограничений
    repository.py         # Работа с хранилищем
    order_client.py       # Обращение к Order Service
tests/
    unit/                 # Проверки отдельных правил
    api/                  # Проверки публичных операций
    contract/             # Проверки контракта Order Service
    system/               # Проверки собранного сервиса
    helpers/              # Тестовые замены и HTTP-заглушка
    conftest.py           # Общие фикстуры pytest
contracts/                # Схема ответа Order Service
```

Пока в проекте только заготовки модулей, без тестовых сценариев и реализации

## Установка

Нужен Python 3.11 или новее

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[test]"
```

На Windows окружение активируется командой `.venv\Scripts\Activate.ps1` в PowerShell

## Запуск тестов

```bash
python -m pytest
python -m pytest tests/unit
python -m pytest tests/api
python -m pytest tests/contract
python -m pytest tests/system
```

До добавления первых тестов pytest сообщает `no tests ran` и возвращает код 5

Имена тестов связываем с ID в отчете, например `test_u1_calculate_bonus`

## Порядок работы

Для выбранного поведения сначала добавляем тест и запускаем его, затем реализуем поведение и при необходимости улучшаем код: Red -> Green -> Refactor

Тест и реализацию сохраняем отдельными коммитами, чтобы в истории был виден порядок изменений
