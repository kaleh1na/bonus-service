# Участники

| GitHub-ник | Имя и фамилия |
| --- | --- |
| [kaleh1na](https://github.com/kaleh1na) | Алехина Ксения |
| [AgA101](https://github.com/AgA101) | Алексеев Георгий |
| [Vyacheslav Atamanyuk](https://github.com/VyacheslavAtamanyuk) | Атаманюк Вячеслав |
| [souffl](https://github.com/souffl)  | Берендюгина Екатерина |

## История TDD

Начальная структура проекта добавлена в [PR #1](https://github.com/kaleh1na/bonus-service/pull/1)

### Red

Сначала описали поведение в тестах и добавили интерфейсы компонентов

| Участник | PR с тестами | Коммит | Сценарии |
| --- | --- | --- | --- |
| Алехина Ксения | [PR #2](https://github.com/kaleh1na/bonus-service/pull/2) | [`c722f1a`](https://github.com/kaleh1na/bonus-service/commit/c722f1a2542025479c52d348b9c05a06edff582a) | U7, U8, A1, A4, C6, C7, S3 |
| Берендюгина Екатерина | [PR #3](https://github.com/kaleh1na/bonus-service/pull/3) | [`f566948`](https://github.com/kaleh1na/bonus-service/commit/f566948d5137c225d23bc6d71cf960ccc4d111d2) | U1, U2, U3, A6, C8, S1, S2 |
| Атаманюк Вячеслав | [PR #4](https://github.com/kaleh1na/bonus-service/pull/4) | [`6bb49cf`](https://github.com/kaleh1na/bonus-service/commit/6bb49cf1520a3331b7bd49722abba4788554d24e) | U4, U5, U6, A2, C1, C2, C3 |
| Алексеев Георгий | [PR #6](https://github.com/kaleh1na/bonus-service/pull/6) | [`a39c34e`](https://github.com/kaleh1na/bonus-service/commit/a39c34e5afba41f95c5250e36050113f3eca98fe) | A3, A5, C4, C5, S4, S5, S6 |

Первый [прогон CI до реализации](https://github.com/kaleh1na/bonus-service/actions/runs/48026778123): 42 проверки, все завершились падением на Python 3.11 и 3.12

### Green

Реализацию разделили между четырьмя участниками

| Участник | Часть реализации | PR | Коммит |
| --- | --- | --- | --- |
| Алексеев Георгий | Бизнес-правила и операции с бонусами, `rules.py` и `service.py` | [PR #7](https://github.com/kaleh1na/bonus-service/pull/7) | [`6f3fe6a`](https://github.com/kaleh1na/bonus-service/commit/6f3fe6a1f7847cafefc3b1b2c10b774bba3932b9) |
| Атаманюк Вячеслав | Клиент Order Service, `order_client.py` | [PR #8](https://github.com/kaleh1na/bonus-service/pull/8) | [`89c16df`](https://github.com/kaleh1na/bonus-service/commit/89c16df90495900d0e775ee36ad916977d309a51) |
| Алехина Ксения | Хранение балансов и операций, `repository.py` | [PR #9](https://github.com/kaleh1na/bonus-service/pull/9) | [`8741c52`](https://github.com/kaleh1na/bonus-service/commit/8741c5298f095f7551edd2f39231522eeae4aaf2) |
| Берендюгина Екатерина | HTTP API и подключение компонентов, `api.py` и `app.py` | [PR #10](https://github.com/kaleh1na/bonus-service/pull/10) | [`8b2a64a`](https://github.com/kaleh1na/bonus-service/commit/8b2a64a50bdd8f5e5d91a5d3ade2bb504c6e2722) |

После объединения всех четырех частей [CI в main прошел успешно](https://github.com/kaleh1na/bonus-service/actions/runs/48052095794): 56 проверок на каждой версии Python

### Refactor

Первый полный цикл был в [PR #6](https://github.com/kaleh1na/bonus-service/pull/6). Сначала добавили сценарии [`a39c34e`](https://github.com/kaleh1na/bonus-service/commit/a39c34e5afba41f95c5250e36050113f3eca98fe), затем реализовали их [`a57d436`](https://github.com/kaleh1na/bonus-service/commit/a57d436f02b24c6289a506bc033ab870a68ea1f0) и уточнили схемы API и проверку таймаута [`0aa5be8`](https://github.com/kaleh1na/bonus-service/commit/0aa5be832a60155568ca4d8cb0fb67ea2ba51027). Позже реализацию разделили на четыре PR, перечисленные в разделе Green.

Отдельно упростили тестовую обвязку S3. Тест перевели на `TestClient`, из тестового окружения убрали отдельный HTTP-сервер приложения и зависимость `uvicorn`. [PR #2](https://github.com/kaleh1na/bonus-service/pull/2) · [`7bcb594`](https://github.com/kaleh1na/bonus-service/commit/7bcb594439a0decaf7f897d8883f2f5034a61a54)

Проверки поведения S3 сохранены и проходят в итоговом зеленом прогоне

## CI/CD

Workflow добавлен в [PR #5](https://github.com/kaleh1na/bonus-service/pull/5), настройки находятся в [.github/workflows/ci.yml](.github/workflows/ci.yml)

CI запускается при создании и обновлении PR в main и при push в main, выполняет тесты на Python 3.11 и 3.12, затем собирает wheel и исходный архив

| Прогон | Состояние проекта | Результат |
| --- | --- | --- |
| [Первый Red](https://github.com/kaleh1na/bonus-service/actions/runs/48026778123) | Тесты добавлены, реализация отсутствует | 42 failed на каждой версии Python |
| [Промежуточный main](https://github.com/kaleh1na/bonus-service/actions/runs/48051624018) | API еще не подключен | 34 passed, 22 failed на каждой версии Python |
| [Green в main](https://github.com/kaleh1na/bonus-service/actions/runs/48052095794) | Все части реализации объединены | 56 passed на каждой версии Python, пакет собран |

Задачи зеленого прогона: [Python 3.11](https://github.com/kaleh1na/bonus-service/actions/runs/48052095794/job/147428131194), [Python 3.12](https://github.com/kaleh1na/bonus-service/actions/runs/48052095794/job/147428130869), [сборка пакета](https://github.com/kaleh1na/bonus-service/actions/runs/48052095794/job/147428308978)

После успешного прогона для push в main собранный пакет доступен в артефакте bonus-service-package на странице прогона

Итоговый коммит с реализацией и тестами — [`a2a03cabe8b552c5df49746e639c952cebcada70`](https://github.com/kaleh1na/bonus-service/commit/a2a03cabe8b552c5df49746e639c952cebcada70).

## Локальный запуск

Нужны Git и Python 3.11 или новее. В CI проверяются Python 3.11 и 3.12.

Команды `python3` на macOS/Linux и `python` на Windows должны указывать на подходящую версию Python.

```bash
git clone https://github.com/kaleh1na/bonus-service.git
cd bonus-service
```

Окружение на macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Окружение на Windows в PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Установка проекта и тестовых зависимостей в активированном окружении:

```bash
python -m pip install -e ".[test]"
```

### Запуск тестов

Все тесты:

```bash
python -m pytest
```

Отдельные виды тестов:

```bash
python -m pytest tests/unit
python -m pytest tests/api
python -m pytest tests/contract
python -m pytest tests/system
```

В проекте 28 сценариев, которые с учётом параметризации дают 56 проверок.

### Границы тестов

- **Unit** проверяют функции начисления и ограничения списания без HTTP и базы данных.
- **API** проверяют маршруты FastAPI, коды ответов, баланс и записи операций. Хранилище работает в памяти, клиент Order Service заменён заглушкой.
- **Contract** проверяют HTTP-запросы настоящего клиента Order Service, обязательные поля, типы и значения ответов локальной заглушки.
- **System** проверяют собранный сервис с настоящим хранилищем SQLite и клиентом Order Service. Заглушка отвечает по HTTP. Тесты проверяют сохранение данных и повторы операций после перезапуска.

Заглушка Order Service и временная база SQLite создаются тестами автоматически.

### Запуск API

Для запуска HTTP-сервера дополнительно установить uvicorn:

```bash
python -m pip install uvicorn
python -m uvicorn bonus_service.app:create_app --factory --host 127.0.0.1 --port 8000
```

Документация API: http://127.0.0.1:8000/docs

| Переменная окружения | Значение по умолчанию |
| --- | --- |
| ORDER_SERVICE_URL | http://127.0.0.1:8001 |
| BONUS_STORAGE_PATH | bonuses.sqlite3 |

Для начисления, списания и возврата нужен запущенный Order Service по указанному адресу. Сервис запрашивает `GET /orders/{orderId}` и ожидает поля `orderId`, `userId`, `totalAmount`, `bonusPaid` и `status`.

## Принятые допущения

- Один бонус равен одному рублю. Стоимость заказа может содержать копейки. За оплаченный заказ начисляется 5% от денежной части с округлением вниз до целого бонуса.
- Списать можно положительное количество бонусов в пределах текущего баланса. Сумма всех списаний по одному заказу ограничена 30% его стоимости.
- При полном возврате отменяется начисление за этот заказ. Баланс может стать отрицательным. Новые начисления погашают минус, а списание доступно при достаточном положительном балансе.
- Повтор успешного запроса с тем же `operationId` возвращает HTTP 200 и текущий баланс без повторного изменения данных. После отказа можно повторить запрос с тем же идентификатором.
