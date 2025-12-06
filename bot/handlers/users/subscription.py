"""Commands related to subscription plans and premium activation."""
from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from loguru import logger

from bot.config import settings, bot
from bot.dao.dao import SubscriptionDAO, PaymentDAO, UserDAO
from bot.database import connection
from bot.services.subscription import list_active_plans, create_payment_request

router = Router(name="subscription")


def _is_private(message: Message) -> bool:
    return message.chat.type == "private"


@router.message(Command("plans"))
@connection
async def cmd_plans(message: Message, session, **kwargs):
    plans = await list_active_plans(session)

    if not plans:
        await message.answer("Актуальные тарифы временно недоступны. Попробуйте позже.")
        return

    lines = ["<b>Доступные тарифы</b>"]
    for plan in plans:
        price = f"{plan.price} ₽" if plan.price else "Бесплатно"
        lines.append(
            f"{plan.name}: {price} — {plan.description}"
        )
    lines.append("\nЧтобы оформить подписку, используйте команду /request_plan <название> в личном чате.")
    await message.answer("\n".join(lines))


@router.message(Command("premium"))
@connection
async def cmd_premium_status(message: Message, session, **kwargs):
    user, _ = await UserDAO.get_or_create_user(
        session=session,
        telegram_id=message.from_user.id,
        username=message.from_user.username,
        first_name=message.from_user.first_name,
        last_name=message.from_user.last_name
    )

    if user.is_premium and user.subscription_until:
        await message.answer(
            f"Премиум активен до {user.subscription_until:%d.%m.%Y}."
        )
    else:
        await message.answer(
            "У вас нет активной подписки. Посмотреть варианты: /plans"
        )


@router.message(Command("request_plan"))
@connection
async def cmd_request_plan(message: Message, session, **kwargs):
    if not _is_private(message):
        await message.answer("Оформление подписки доступно в личном чате. Напишите сюда @tezis_bot.")
        return

    parts = message.text.split(maxsplit=1)
    if len(parts) < 2:
        await message.answer("Укажите название тарифного плана: /request_plan Team Pro")
        return

    plan_name = parts[1].strip()
    plan = await SubscriptionDAO.find_one_or_none(session, name=plan_name)
    if not plan:
        await message.answer("Тариф не найден. Используйте /plans для списка актуальных предложений.")
        return

    payment = await create_payment_request(session, message.from_user.id, plan)
    await message.answer(
        "Заявка зарегистрирована. Наш менеджер свяжется с вами. "
        f"Идентификатор оплаты: {payment.payment_id}"
    )

    for admin_id in settings.ADMIN_IDS:
        try:
            await bot.send_message(
                admin_id,
                f"Новая заявка на тариф {plan.name} от {message.from_user.id}. "
                f"Payment ID: {payment.payment_id}"
            )
        except Exception as exc:
            logger.warning(f"Failed to notify admin {admin_id}: {exc}")


@router.message(Command("admin_confirm_payment"))
@connection
async def cmd_confirm_payment(message: Message, session, **kwargs):
    if message.from_user.id not in settings.ADMIN_IDS:
        await message.answer("Команда доступна только администраторам.")
        return

    parts = message.text.split(maxsplit=1)
    if len(parts) < 2:
        await message.answer("Укажите идентификатор оплаты: /admin_confirm_payment <payment_id>")
        return

    payment_id = parts[1].strip()
    payment = await PaymentDAO.find_one_or_none(session, payment_id=payment_id)

    if not payment:
        await message.answer("Оплата не найдена.")
        return

    if payment.status == "completed":
        await message.answer("Оплата уже подтверждена.")
        return

    subscription = await SubscriptionDAO.find_one_or_none(session, id=payment.subscription_id)
    if not subscription:
        await message.answer("Тариф не найден для этой оплаты.")
        return

    await PaymentDAO.complete_payment(session, payment_id)
    until = await UserDAO.grant_premium(
        session=session,
        telegram_id=payment.user_id,
        duration_days=subscription.duration_days or 30
    )

    await message.answer("Премиум активирован.")
    try:
        await bot.send_message(
            payment.user_id,
            f"Оплата подтверждена. Премиум активен до {until:%d.%m.%Y}."
        )
    except Exception as exc:
        logger.warning(f"Failed to notify user {payment.user_id}: {exc}")
