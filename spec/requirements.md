# Favorites · Избранное

A customer wants the same saved products on their next visit.
Покупатель хочет снова увидеть избранные товары при следующем входе.

| ID | English | Русский |
|---|---|---|
| REQ-01 | Reopening an account shows each saved product once. Another account starts empty. | После повторного входа каждый товар виден один раз. У другого покупателя свой список. |
| REQ-02 | Removing blue leaves green in the list and keeps blue in the other account. | Если убрать синий рюкзак, зелёный останется. У другого покупателя синий останется в списке. |

## DONE

- [ ] Save test / Тест сохранения <!-- check: file:tests/test_save.py -->
- [ ] Removal test / Тест удаления <!-- check: file:tests/test_remove.py -->
- [ ] Both tests pass / Оба теста прошли <!-- check: evidence:unit -->
- [ ] Review recorded / Проверка записана <!-- check: evidence:review -->
