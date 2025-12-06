from pathlib import Path
import os
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer
import re
from loguru import logger

from bot.config import settings


def replace_numbers_with_checkboxes(text):
    """Заменяет числа с точкой в начале строки на символ галочки (☑)"""
    pattern = r'^\d+\.'  # Число с точкой в начале строки
    checkbox = '☑ '  # Unicode символ для галочки (с пробелом для отступа)
    lines = text.split('\n')
    processed_lines = [re.sub(pattern, checkbox, line.strip()) for line in lines]
    return '\n'.join(processed_lines)


# Путь к шрифтам и директории для загрузки PDF
FONTS_DIR = Path(settings.FONTS_DIR)
DOWNLOAD_PDF_DIR = Path(settings.DOWNLOAD_PDF_DIR)


def register_fonts():
    """Регистрация шрифтов с поддержкой многоязычности"""
    fonts = {
        'Arial': 'ARIAL.TTF',
        'Arial-Bold': 'ARIALBD.TTF',
        'Arial-Italic': 'ArialCEItalic.ttf',
        'Arial-BoldItalic': 'ArialCEBoldItalic.ttf',
        'DejaVu-Sans': 'DejaVuSans.ttf',  # Шрифт с поддержкой Unicode
    }

    for font_name, font_file in fonts.items():
        font_path = FONTS_DIR / font_file
        pdfmetrics.registerFont(TTFont(font_name, font_path))


def create_styles():
    """Создание стилей для разных элементов документа"""
    styles = {
        'header': ParagraphStyle(
            'header',
            fontName='Arial-Bold',
            fontSize=14,
            leading=18,
            alignment=0,  # Выровнено по левому краю
            textColor=colors.HexColor('#1B365D'),
            spaceAfter=20,
        ),
        'title': ParagraphStyle(
            'title',
            fontName='Arial-Bold',
            fontSize=16,
            leading=20,
            alignment=0,  # Выровнено по левому краю
            textColor=colors.HexColor('#1B365D'),
            spaceAfter=20,
        ),
        'author': ParagraphStyle(
            'author',
            fontName='Arial',
            fontSize=12,
            leading=16,
            textColor=colors.HexColor('#4A4A4A'),
            spaceAfter=30,
        ),
        'section_header': ParagraphStyle(
            'section_header',
            fontName='Arial-Bold',
            fontSize=14,
            leading=18,
            alignment=0,  # Выровнено по левому краю
            textColor=colors.HexColor('#2E5894'),
            spaceBefore=15,
            spaceAfter=10,
        ),
        'normal': ParagraphStyle(
            'normal',
            fontName='DejaVu-Sans',  # Используем шрифт с поддержкой галочек
            fontSize=11,
            leading=14,
            textColor=colors.HexColor('#333333'),
            spaceAfter=8,
        )
    }
    return styles


def process_markdown(text):
    """Обработка Markdown-подобного синтаксиса в тексте"""
    text = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', text)
    return text


def generate_pdf(data, author_name, user_id):
    data['action_items'] = replace_numbers_with_checkboxes(data['action_items'])

    """Генерация PDF с поддержкой многоязычности и улучшенной стилизацией"""
    # Регистрация шрифтов
    register_fonts()

    # Создание стилей
    styles = create_styles()

    # Генерация имени файла
    current_time = datetime.now().strftime("%d.%m.%Y.%H.%M.%S")
    file_name = f"rez_{user_id}_{current_time}.pdf"

    # Определение полного пути для сохранения файла PDF
    file_path = DOWNLOAD_PDF_DIR / file_name

    # Преобразуем Path в строку перед использованием
    file_path_str = str(file_path)  # Преобразуем объект Path в строку

    # Создание PDF документа
    doc = SimpleDocTemplate(
        file_path_str,  # Передаем строку пути
        pagesize=A4,
        rightMargin=72,
        leftMargin=72,
        topMargin=72,
        bottomMargin=72
    )

    # Словарь заголовков секций
    section_titles = {
        'transcription': 'Транскрипция',
        'abstract_summary': 'Краткое содержание',
        'key_points': 'Ключевые моменты',
        'action_items': 'Задачи к выполнению',
        'sentiment': 'Эмоциональный анализ'
    }

    # Формирование содержимого
    story = []

    # Добавление заголовка с кликабельной ссылкой
    header_text = (
        '<a href="https://t.me/tezispro_bot" color="blue">Отчет подготовлен @tezispro_bot</a>'
    )
    story.append(Paragraph(header_text, styles['header']))

    # Добавление заголовка документа
    title = f"Результат транскрипции"
    story.append(Paragraph(title, styles['title']))

    # Добавление информации об авторе
    author_text = f"Автор: {author_name}"
    story.append(Paragraph(author_text, styles['author']))

    # Добавление даты
    date_text = f"Дата: {current_time}"
    story.append(Paragraph(date_text, styles['normal']))
    story.append(Spacer(1, 20))

    # Добавление содержимого по секциям
    for key, value in data.items():
        section_title = section_titles.get(key, key.capitalize())
        story.append(Paragraph(section_title, styles['section_header']))

        paragraphs = value.split('\n')
        for para in paragraphs:
            if para.strip():
                processed_para = process_markdown(para)
                story.append(Paragraph(processed_para, styles['normal']))

    # Сборка документа
    doc.build(story)
    logger.info(f"PDF создан успешно: {file_path_str}")
    return file_path_str
