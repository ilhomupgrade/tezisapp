import sys
from pathlib import Path

# Добавляем корневую директорию проекта в PYTHONPATH
project_root = Path(__file__).parent
sys.path.append(str(project_root))

from bot.main import main
import asyncio

if __name__ == "__main__":
    asyncio.run(main())