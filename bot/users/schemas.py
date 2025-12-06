from pydantic import BaseModel, ConfigDict, Field


class TelegramIDModel(BaseModel):
    telegram_id: int

    model_config = ConfigDict(from_attributes=True)


class UserModel(TelegramIDModel):
    username: str | None
    first_name: str | None
    last_name: str | None
    referral_id: int | None
    source: str | None
    balance_min: int
    asked_min: int


class PaymentData(BaseModel):
    telegram_id: int = Field(..., description="ID пользователя Telegram")
    payment_id: str = Field(..., max_length=255, description="Уникальный ID платежа")
    amount: float = Field(..., description="Сумма платежа в рублях")
    minutes: int = Field(..., description="Количество минут")