# Contributing to TEZIS-SUM

Спасибо за интерес к проекту! 🎉

## Как помочь

### Сообщить о баге

1. Проверьте, нет ли уже такого issue
2. Создайте новый issue с описанием:
   - Шаги для воспроизведения
   - Ожидаемое поведение
   - Фактическое поведение
   - Версия Python и OS

### Предложить улучшение

1. Откройте issue с тегом `enhancement`
2. Опишите:
   - Зачем это нужно
   - Как должно работать
   - Примеры использования

### Создать Pull Request

1. Fork репозитория
2. Создайте ветку: `git checkout -b feature/amazing-feature`
3. Внесите изменения
4. Убедитесь что тесты проходят: `make test`
5. Отформатируйте код: `make format`
6. Commit: `git commit -m 'Add amazing feature'`
7. Push: `git push origin feature/amazing-feature`
8. Создайте Pull Request

## Стандарты кода

### Python Style

- Следуйте PEP 8
- Используйте black для форматирования
- Docstrings для всех публичных функций
- Type hints везде где возможно

```python
async def my_function(param: str, optional: int = 0) -> dict[str, Any]:
    """
    Brief description.

    Args:
        param: Description of param
        optional: Description with default

    Returns:
        Dictionary with results
    """
    pass
```

### Commit Messages

Используйте понятные сообщения:

```
✅ Good:
- Add user authentication
- Fix message collection bug
- Update README with setup instructions

❌ Bad:
- fix
- update
- changes
```

### Тестирование

- Покрывайте новый код тестами
- Убедитесь что все тесты проходят
- Стремитесь к >80% покрытия

```bash
make test
```

## Процесс разработки

1. **Создайте issue** - обсудите изменения
2. **Fork & Branch** - работайте в своей ветке
3. **Implement** - пишите чистый код
4. **Test** - добавьте тесты
5. **PR** - создайте Pull Request
6. **Review** - дождитесь ревью
7. **Merge** - после approval

## Questions?

Задавайте вопросы в Issues или Telegram: [@yourusername](https://t.me/yourusername)

---

**Спасибо за вклад в проект!** 🚀
