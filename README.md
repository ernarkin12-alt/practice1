# Практическая работа №3
Спартак Ернар Ғаниұлы — вариант 14, сеть аптек.

- make_test_data.py — создание 15 тестовых файлов.
- backup.py — архивирование, SHA-256, ротация и восстановление.
- test_damage.py — имитация повреждений тестовой копии.
- rpo_rto.md — расчёты.

## Запуск (Python 3.12+)
```powershell
python make_test_data.py
1..8 | ForEach-Object { python backup.py }
python test_damage.py
Remove-Item .\company_data\office -Recurse
python backup.py restore
Get-ChildItem company_data
```
Пример результата: проверено 15 файлов, осталось 7 архивов. RPO 72 часа, RTO 62 минуты.
