#!/usr/bin/env bash
"""
Полная очистка репозитория от мусорных файлов.
Удаляет из ВСЕЙ истории Git:
- venv/ (виртуальное окружение)
- tla2tools.jar* (большие JAR файлы)
- *.db (базы данных)
- *.log (логи)
- payload.json
"""

set -e

echo "=========================================="
echo "ОЧИСТКА РЕПОЗИТОРИЯ ОТ МУСОРА"
echo "=========================================="
echo ""

# Текущий размер
echo "Текущий размер .git:"
du -sh .git
echo ""

# 1. Удаляем мусорные файлы из всей истории
echo "[1/5] Удаление мусорных файлов из истории..."
git filter-branch --force --index-filter \
  "git rm --cached --ignore-unmatch -r \
    venv/ \
    .venv/ \
    ENV/ \
    env/ \
    tla2tools.jar \
    tla2tools.jar.1 \
    tla2tools.jar.2 \
    *.db \
    siem_monitoring/*.db \
    siem_monitoring/siem_real.db-journal \
    *.log \
    node*.log \
    mitm_log.txt \
    payload.json \
    /tmp/payload.json" \
  --prune-empty --tag-name-filter cat -- --all

echo "✓ Мусор удалён из истории"
echo ""

# 2. Очищаем старые ссылки
echo "[2/5] Очистка старых ссылок..."
git reflog expire --expire=now --all
echo "✓ Reflog очищен"
echo ""

# 3. Агрессивная сборка мусора
echo "[3/5] Агрессивная сборка мусора..."
git gc --prune=now --aggressive
echo "✓ GC завершён"
echo ""

# 4. Проверяем результат
echo "[4/5] Проверка результата..."
echo ""
echo "Новый размер .git:"
du -sh .git
echo ""

echo "Проверка индекса (не должно быть мусора):"
if git ls-files | grep -E "(venv|\.db|\.jar|\.log|payload\.json)" > /dev/null 2>&1; then
    echo "❌ Найден мусор:"
    git ls-files | grep -E "(venv|\.db|\.jar|\.log|payload\.json)"
else
    echo "✅ Индекс чист!"
fi
echo ""

# 5. Список файлов в репозитории
echo "[5/5] Файлы в репозитории:"
git ls-files | head -30
echo "..."
echo ""

echo "=========================================="
echo "СЛЕДУЮЩИЙ ШАГ:"
echo "=========================================="
echo ""
echo "git push origin main --force"
echo ""
echo "⚠️  Force push перезапишет историю на GitHub!"
echo "⚠️  Все старые коммиты будут удалены!"
echo ""
'''

with open("cleanup_repo.sh", "w", encoding="utf-8") as f:
    f.write(CLEANUP_SCRIPT)

os.chmod("cleanup_repo.sh", 0o755)

print("✅ Скрипт создан: cleanup_repo.sh")
print()
print("🚀 Запуск:")
print("  bash cleanup_repo.sh")
print()
print("После выполнения:")
print("  git push origin main --force")
