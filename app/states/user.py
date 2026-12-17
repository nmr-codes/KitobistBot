from aiogram.fsm.state import State, StatesGroup


class RegistrationStates(StatesGroup):
    """FSM states for user onboarding."""

    waiting_for_phone = State()
