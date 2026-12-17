from aiogram.fsm.state import State, StatesGroup


class ChannelAddStates(StatesGroup):
    waiting_for_channel_ref = State()
    waiting_for_title = State()
    waiting_for_invite_link = State()


class ChannelEditStates(StatesGroup):
    waiting_for_title = State()
    waiting_for_invite_link = State()


class BroadcastStates(StatesGroup):
    waiting_for_message = State()
    waiting_for_confirmation = State()


class ContentEditStates(StatesGroup):
    waiting_for_value = State()


class UserManageStates(StatesGroup):
    waiting_for_user_id = State()
    waiting_for_ban_reason = State()
    waiting_for_score_amount = State()
    waiting_for_score_reason = State()
    waiting_for_export_user_id = State()
