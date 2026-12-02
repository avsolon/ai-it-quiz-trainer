# AI & IT Quiz Trainer

Локальный обучающий квиз-тренажёр по искусственному интеллекту и IT.

## Возможности v1.0

- 100 вопросов в JSON-банке, 8 категорий.
- Режимы: случайный микс, тематический раунд, блиц, AI Challenge, собеседование.
- Фильтры по категориям, сложности и количеству вопросов.
- Четыре варианта ответа, проверка и объяснение после выбора.
- Интересный факт и ссылка на источник.
- Итоговый экран с разбором вопросов.
- Статистика по ответам, точности и завершённым квизам.
- Избранное для вопросов.
- Светлая/тёмная тема, адаптивная вёрстка.
- FastAPI + SQLAlchemy 2 + SQLite.

## Требования

- Python 3.10+
- pip

## Запуск

### Windows (PowerShell)

```powershell
py -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Откройте http://127.0.0.1:8000

Документация API: http://127.0.0.1:8000/docs

## Структура

```text
ai_it_quiz_trainer/
├── app/
│   ├── api/routes.py
│   ├── core/config.py
│   ├── db/session.py
│   ├── models/models.py
│   ├── schemas/quiz.py
│   ├── services/question_bank.py
│   └── main.py
├── data/questions.json
├── static/
│   ├── css/styles.css
│   ├── js/app.js
│   └── index.html
├── tests/test_bank.py
├── requirements.txt
└── README.md
```

## Как добавить вопросы

Добавляйте записи в `data/questions.json` в массив `questions`. Формат вопроса:

- уникальный `id`;
- `category`, `subcategory`, `difficulty`, `type`;
- `question`;
- `options` — ровно четыре объекта с ID A-D;
- `correct_answer`;
- `explanation`;
- `wrong_answers_explanation` — объяснения для трёх неверных вариантов;
- `interesting_fact`;
- `source` с названием и URL;
- `tags`.

При старте приложение импортирует новые записи и обновляет существующие по `id`. Уже накопленная статистика и избранное сохраняются.

## Важные ограничения первой версии

- Нет регистрации и многопользовательских профилей: статистика общая для локального экземпляра.
- Таймер и персональная адаптивная очередь повторения ошибок пока не подключены.
- Режим «Работа над ошибками» пока использует общий банк; персональное повторение — следующий этап.
- SQLite подходит для локального запуска и пилота. Для многопользовательского размещения рекомендуется PostgreSQL.
- Перед публичным запуском следует провести редакторскую проверку всех вопросов, источников и пояснений.

## Проверка банка

```bash
python -m pytest
```
