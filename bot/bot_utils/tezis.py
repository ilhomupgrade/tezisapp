import asyncio
from openai import AsyncOpenAI
from bot.config import settings

client = AsyncOpenAI(api_key=settings.OPENAI_TOKEN)
MODEL = "gpt-4o-mini"


def dell_re(text):
    if text:
        return text.replace('#', '')
    return 'Не удалось получить данные'


async def meeting_minutes(transcription):
    """Асинхронное извлечение деталей протокола встречи."""
    tasks = [
        abstract_summary_extraction(transcription),
        key_points_extraction(transcription),
        action_item_extraction(transcription),
        sentiment_analysis(transcription)
    ]

    results = await asyncio.gather(*tasks)

    return {
        "transcription": dell_re(transcription),
        'abstract_summary': dell_re(results[0].choices[0].message.content),
        'key_points': dell_re(results[1].choices[0].message.content),
        'action_items': dell_re(results[2].choices[0].message.content),
        'sentiment': dell_re(results[3].choices[0].message.content)
    }


async def abstract_summary_extraction(transcription):
    """Извлечение резюме встречи."""
    return await client.chat.completions.create(
        model=MODEL,
        temperature=1,
        messages=[
            {
                "role": "system",
                "content": "Вы высококвалифицированный ИИ, специализирующийся на понимании и обобщении текста. Прочитайте предоставленный текст и создайте краткое резюме. Сохраните самые важные моменты, обеспечив связный и читаемый текст, который поможет человеку понять суть обсуждения без необходимости чтения всего текста. Избегайте ненужных деталей."
            },
            {
                "role": "user",
                "content": transcription
            }
        ]
    )


async def key_points_extraction(transcription):
    """Извлечение ключевых моментов встречи."""
    return await client.chat.completions.create(
        model=MODEL,
        temperature=1,
        messages=[
            {
                "role": "system",
                "content": "Вы опытный ИИ, специализирующийся на выделении ключевых моментов. На основе предоставленного текста определите и перечислите основные обсуждавшиеся темы и идеи. Выделите наиболее важные мысли, выводы или обсуждавшиеся вопросы. Ваша цель - создать список, который позволит быстро понять суть обсуждения."
            },
            {
                "role": "user",
                "content": transcription
            }
        ]
    )


async def action_item_extraction(transcription):
    """Извлечение задач и поручений."""
    return await client.chat.completions.create(
        model=MODEL,
        temperature=1,
        messages=[
            {
                "role": "system",
                "content": "Вы эксперт по анализу разговоров и выявлению задач. Изучите текст и определите все задачи, поручения или действия, которые были согласованы или упомянуты как требующие выполнения. Это могут быть задачи, назначенные конкретным лицам, или общие действия, решенные группой. Перечислите эти задачи четко и лаконично."
            },
            {
                "role": "user",
                "content": transcription
            }
        ]
    )


async def sentiment_analysis(transcription):
    """Анализ эмоционального фона встречи."""
    return await client.chat.completions.create(
        model=MODEL,
        temperature=1,
        messages=[
            {
                "role": "system",
                "content": "Вы ИИ с expertise в анализе языка и эмоций. Проанализируйте эмоциональный окрас предоставленного текста. Учитывайте общий тон обсуждения, эмоциональную окраску используемого языка и контекст. Укажите, является ли общий эмоциональный фон позитивным, негативным или нейтральным, и по возможности предоставьте краткое объяснение."
            },
            {
                "role": "user",
                "content": transcription
            }
        ]
    )
