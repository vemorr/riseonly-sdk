# Участие в разработке

Это **community-driven библиотека для работы с RiseOnly Bot API, созданная vemorr**.
Контакты: RiseOnly **@vemorr**, Telegram [@vemorr](https://t.me/vemorr), [портфолио](https://vemorr.dev).

Для разработки используйте Python 3.11+ и Node.js 18+:

```bash
python -m pip install -e '.[dev,redis]'
python -m pytest -q
python -m ruff check src tests scripts examples
python -m mypy src/riseonly
python -m build
```

Изменения wire API проверяются относительно зафиксированных протокольных fixtures.
Изменения Router/FSM проверяются через встроенные обработчики библиотеки.
При изменении встроенного движка обновите документацию и интеграционные тесты.
Происхождение и лицензии включённого стороннего кода хранятся в `src/riseonly/_vendor/`; изменения импортов не должны создавать внешних зависимостей от внешних framework-пакетов.
Для обсуждения изменений свяжитесь с vemorr по контактам выше.
