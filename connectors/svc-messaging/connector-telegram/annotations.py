"""Effect and scope annotations for the Telegram capabilities."""

SCOPE_ROLES = [
    {
        "name": "chat",
        "label": "Telegram chat",
        "description": "Chat ID or @username of the chat the call acts on",
        "case_insensitive": True,
    },
]

ANNOTATIONS = {
    "telegram.add_sticker_to_set": {"effect": "write"},
    "telegram.answer_callback_query": {"effect": "write"},
    "telegram.answer_chat_join_request_query": {"effect": "write"},
    "telegram.answer_guest_query": {"effect": "write"},
    "telegram.answer_inline_query": {"effect": "write"},
    "telegram.answer_pre_checkout_query": {"effect": "destructive"},
    "telegram.answer_shipping_query": {"effect": "write"},
    "telegram.answer_web_app_query": {"effect": "write"},
    "telegram.approve_chat_join_request": {
        "effect": "write",
        "scopes": {"chat_id": "chat"},
    },
    "telegram.approve_suggested_post": {"effect": "write"},
    "telegram.ban_chat_member": {
        "effect": "destructive",
        "scopes": {"chat_id": "chat"},
    },
    "telegram.ban_chat_sender_chat": {"effect": "write", "scopes": {"chat_id": "chat"}},
    "telegram.close_forum_topic": {"effect": "write", "scopes": {"chat_id": "chat"}},
    "telegram.close_general_forum_topic": {
        "effect": "write",
        "scopes": {"chat_id": "chat"},
    },
    "telegram.convert_gift_to_stars": {"effect": "destructive"},
    "telegram.copy_message": {
        "effect": "write",
        "scopes": {"chat_id": "chat", "from_chat_id": "chat"},
    },
    "telegram.copy_messages": {
        "effect": "write",
        "scopes": {"chat_id": "chat", "from_chat_id": "chat"},
    },
    "telegram.create_chat_invite_link": {
        "effect": "write",
        "scopes": {"chat_id": "chat"},
    },
    "telegram.create_chat_subscription_invite_link": {
        "effect": "write",
        "scopes": {"chat_id": "chat"},
    },
    "telegram.create_forum_topic": {"effect": "write", "scopes": {"chat_id": "chat"}},
    "telegram.create_invoice_link": {"effect": "write"},
    "telegram.create_new_sticker_set": {"effect": "write"},
    "telegram.decline_chat_join_request": {
        "effect": "write",
        "scopes": {"chat_id": "chat"},
    },
    "telegram.decline_suggested_post": {"effect": "write"},
    "telegram.delete_all_message_reactions": {
        "effect": "destructive",
        "scopes": {"chat_id": "chat"},
    },
    "telegram.delete_business_messages": {"effect": "destructive"},
    "telegram.delete_chat_photo": {
        "effect": "destructive",
        "scopes": {"chat_id": "chat"},
    },
    "telegram.delete_chat_sticker_set": {
        "effect": "destructive",
        "scopes": {"chat_id": "chat"},
    },
    "telegram.delete_ephemeral_message": {
        "effect": "destructive",
        "scopes": {"chat_id": "chat"},
    },
    "telegram.delete_forum_topic": {
        "effect": "destructive",
        "scopes": {"chat_id": "chat"},
    },
    "telegram.delete_message": {"effect": "destructive", "scopes": {"chat_id": "chat"}},
    "telegram.delete_message_reaction": {
        "effect": "destructive",
        "scopes": {"chat_id": "chat"},
    },
    "telegram.delete_messages": {
        "effect": "destructive",
        "scopes": {"chat_id": "chat"},
    },
    "telegram.delete_my_commands": {"effect": "destructive"},
    "telegram.delete_sticker_from_set": {"effect": "destructive"},
    "telegram.delete_sticker_set": {"effect": "destructive"},
    "telegram.delete_story": {"effect": "destructive"},
    "telegram.delete_webhook": {"effect": "destructive"},
    "telegram.edit_chat_invite_link": {
        "effect": "write",
        "scopes": {"chat_id": "chat"},
    },
    "telegram.edit_chat_subscription_invite_link": {
        "effect": "write",
        "scopes": {"chat_id": "chat"},
    },
    "telegram.edit_ephemeral_message_caption": {
        "effect": "write",
        "scopes": {"chat_id": "chat"},
    },
    "telegram.edit_ephemeral_message_media": {
        "effect": "write",
        "scopes": {"chat_id": "chat"},
    },
    "telegram.edit_ephemeral_message_reply_markup": {
        "effect": "write",
        "scopes": {"chat_id": "chat"},
    },
    "telegram.edit_ephemeral_message_text": {
        "effect": "write",
        "scopes": {"chat_id": "chat"},
    },
    "telegram.edit_forum_topic": {"effect": "write", "scopes": {"chat_id": "chat"}},
    "telegram.edit_general_forum_topic": {
        "effect": "write",
        "scopes": {"chat_id": "chat"},
    },
    "telegram.edit_message_caption": {"effect": "write", "scopes": {"chat_id": "chat"}},
    "telegram.edit_message_checklist": {
        "effect": "write",
        "scopes": {"chat_id": "chat"},
    },
    "telegram.edit_message_live_location": {
        "effect": "write",
        "scopes": {"chat_id": "chat"},
    },
    "telegram.edit_message_media": {"effect": "write", "scopes": {"chat_id": "chat"}},
    "telegram.edit_message_reply_markup": {
        "effect": "write",
        "scopes": {"chat_id": "chat"},
    },
    "telegram.edit_message_text": {"effect": "write", "scopes": {"chat_id": "chat"}},
    "telegram.edit_user_star_subscription": {"effect": "write"},
    "telegram.export_chat_invite_link": {
        "effect": "destructive",
        "scopes": {"chat_id": "chat"},
    },
    "telegram.forward_message": {
        "effect": "write",
        "scopes": {"chat_id": "chat", "from_chat_id": "chat"},
    },
    "telegram.forward_messages": {
        "effect": "write",
        "scopes": {"chat_id": "chat", "from_chat_id": "chat"},
    },
    "telegram.get_available_gifts": {"effect": "read", "unscoped": True},
    "telegram.get_business_account_gifts": {"effect": "read"},
    "telegram.get_business_account_star_balance": {"effect": "read"},
    "telegram.get_business_connection": {"effect": "read"},
    "telegram.get_chat": {"effect": "read", "scopes": {"chat_id": "chat"}},
    "telegram.get_chat_administrators": {
        "effect": "read",
        "scopes": {"chat_id": "chat"},
    },
    "telegram.get_chat_gifts": {"effect": "read", "scopes": {"chat_id": "chat"}},
    "telegram.get_chat_member": {"effect": "read", "scopes": {"chat_id": "chat"}},
    "telegram.get_chat_member_count": {"effect": "read", "scopes": {"chat_id": "chat"}},
    "telegram.get_chat_menu_button": {"effect": "read"},
    "telegram.get_custom_emoji_stickers": {"effect": "read", "unscoped": True},
    "telegram.get_file": {"effect": "read"},
    "telegram.get_forum_topic_icon_stickers": {"effect": "read", "unscoped": True},
    "telegram.get_game_high_scores": {"effect": "read"},
    "telegram.get_managed_bot_access_settings": {"effect": "read"},
    "telegram.get_me": {"effect": "read", "unscoped": True},
    "telegram.get_my_commands": {"effect": "read", "unscoped": True},
    "telegram.get_my_default_administrator_rights": {
        "effect": "read",
        "unscoped": True,
    },
    "telegram.get_my_description": {"effect": "read", "unscoped": True},
    "telegram.get_my_name": {"effect": "read", "unscoped": True},
    "telegram.get_my_short_description": {"effect": "read", "unscoped": True},
    "telegram.get_my_star_balance": {"effect": "read", "unscoped": True},
    "telegram.get_star_transactions": {"effect": "read"},
    "telegram.get_sticker_set": {"effect": "read", "unscoped": True},
    "telegram.get_updates": {"effect": "read"},
    "telegram.get_user_chat_boosts": {"effect": "read", "scopes": {"chat_id": "chat"}},
    "telegram.get_user_gifts": {"effect": "read"},
    "telegram.get_user_personal_chat_messages": {"effect": "read"},
    "telegram.get_user_profile_audios": {"effect": "read"},
    "telegram.get_user_profile_photos": {"effect": "read"},
    "telegram.get_webhook_info": {"effect": "read", "unscoped": True},
    "telegram.gift_premium_subscription": {"effect": "destructive"},
    "telegram.hide_general_forum_topic": {
        "effect": "write",
        "scopes": {"chat_id": "chat"},
    },
    "telegram.leave_chat": {"effect": "destructive", "scopes": {"chat_id": "chat"}},
    "telegram.pin_chat_message": {"effect": "write", "scopes": {"chat_id": "chat"}},
    "telegram.promote_chat_member": {"effect": "write", "scopes": {"chat_id": "chat"}},
    "telegram.read_business_message": {"effect": "write"},
    "telegram.refund_star_payment": {"effect": "destructive"},
    "telegram.remove_business_account_profile_photo": {"effect": "destructive"},
    "telegram.remove_my_profile_photo": {"effect": "destructive"},
    "telegram.reopen_forum_topic": {"effect": "write", "scopes": {"chat_id": "chat"}},
    "telegram.reopen_general_forum_topic": {
        "effect": "write",
        "scopes": {"chat_id": "chat"},
    },
    "telegram.replace_sticker_in_set": {"effect": "destructive"},
    "telegram.repost_story": {"effect": "write"},
    "telegram.restrict_chat_member": {"effect": "write", "scopes": {"chat_id": "chat"}},
    "telegram.revoke_chat_invite_link": {
        "effect": "destructive",
        "scopes": {"chat_id": "chat"},
    },
    "telegram.save_prepared_inline_message": {"effect": "write"},
    "telegram.save_prepared_keyboard_button": {"effect": "write"},
    "telegram.send_animation": {"effect": "write", "scopes": {"chat_id": "chat"}},
    "telegram.send_audio": {"effect": "write", "scopes": {"chat_id": "chat"}},
    "telegram.send_chat_action": {"effect": "write", "scopes": {"chat_id": "chat"}},
    "telegram.send_chat_join_request_web_app": {"effect": "write"},
    "telegram.send_checklist": {"effect": "write", "scopes": {"chat_id": "chat"}},
    "telegram.send_contact": {"effect": "write", "scopes": {"chat_id": "chat"}},
    "telegram.send_dice": {"effect": "write", "scopes": {"chat_id": "chat"}},
    "telegram.send_document": {"effect": "write", "scopes": {"chat_id": "chat"}},
    "telegram.send_game": {"effect": "write", "scopes": {"chat_id": "chat"}},
    "telegram.send_gift": {"effect": "destructive", "scopes": {"chat_id": "chat"}},
    "telegram.send_invoice": {"effect": "write", "scopes": {"chat_id": "chat"}},
    "telegram.send_live_photo": {"effect": "write", "scopes": {"chat_id": "chat"}},
    "telegram.send_location": {"effect": "write", "scopes": {"chat_id": "chat"}},
    "telegram.send_media_group": {"effect": "write", "scopes": {"chat_id": "chat"}},
    "telegram.send_message": {"effect": "write", "scopes": {"chat_id": "chat"}},
    "telegram.send_message_draft": {"effect": "write"},
    "telegram.send_paid_media": {"effect": "write", "scopes": {"chat_id": "chat"}},
    "telegram.send_photo": {"effect": "write", "scopes": {"chat_id": "chat"}},
    "telegram.send_poll": {"effect": "write", "scopes": {"chat_id": "chat"}},
    "telegram.send_rich_message": {"effect": "write", "scopes": {"chat_id": "chat"}},
    "telegram.send_rich_message_draft": {"effect": "write"},
    "telegram.send_sticker": {"effect": "write", "scopes": {"chat_id": "chat"}},
    "telegram.send_venue": {"effect": "write", "scopes": {"chat_id": "chat"}},
    "telegram.send_video": {"effect": "write", "scopes": {"chat_id": "chat"}},
    "telegram.send_video_note": {"effect": "write", "scopes": {"chat_id": "chat"}},
    "telegram.send_voice": {"effect": "write", "scopes": {"chat_id": "chat"}},
    "telegram.set_business_account_bio": {"effect": "write"},
    "telegram.set_business_account_gift_settings": {"effect": "write"},
    "telegram.set_business_account_name": {"effect": "write"},
    "telegram.set_business_account_username": {"effect": "write"},
    "telegram.set_chat_administrator_custom_title": {
        "effect": "write",
        "scopes": {"chat_id": "chat"},
    },
    "telegram.set_chat_description": {"effect": "write", "scopes": {"chat_id": "chat"}},
    "telegram.set_chat_member_tag": {"effect": "write", "scopes": {"chat_id": "chat"}},
    "telegram.set_chat_menu_button": {"effect": "write"},
    "telegram.set_chat_permissions": {"effect": "write", "scopes": {"chat_id": "chat"}},
    "telegram.set_chat_sticker_set": {"effect": "write", "scopes": {"chat_id": "chat"}},
    "telegram.set_chat_title": {"effect": "write", "scopes": {"chat_id": "chat"}},
    "telegram.set_custom_emoji_sticker_set_thumbnail": {"effect": "write"},
    "telegram.set_game_score": {"effect": "write"},
    "telegram.set_managed_bot_access_settings": {"effect": "write"},
    "telegram.set_message_reaction": {"effect": "write", "scopes": {"chat_id": "chat"}},
    "telegram.set_my_commands": {"effect": "write"},
    "telegram.set_my_default_administrator_rights": {"effect": "write"},
    "telegram.set_my_description": {"effect": "write"},
    "telegram.set_my_name": {"effect": "write"},
    "telegram.set_my_short_description": {"effect": "write"},
    "telegram.set_passport_data_errors": {"effect": "write"},
    "telegram.set_sticker_emoji_list": {"effect": "write"},
    "telegram.set_sticker_keywords": {"effect": "write"},
    "telegram.set_sticker_mask_position": {"effect": "write"},
    "telegram.set_sticker_position_in_set": {"effect": "write"},
    "telegram.set_sticker_set_thumbnail": {"effect": "write"},
    "telegram.set_sticker_set_title": {"effect": "write"},
    "telegram.set_user_emoji_status": {"effect": "write"},
    "telegram.set_webhook": {"effect": "destructive"},
    "telegram.stop_message_live_location": {
        "effect": "write",
        "scopes": {"chat_id": "chat"},
    },
    "telegram.stop_poll": {"effect": "write", "scopes": {"chat_id": "chat"}},
    "telegram.transfer_business_account_stars": {"effect": "destructive"},
    "telegram.transfer_gift": {"effect": "destructive"},
    "telegram.unban_chat_member": {"effect": "write", "scopes": {"chat_id": "chat"}},
    "telegram.unban_chat_sender_chat": {
        "effect": "write",
        "scopes": {"chat_id": "chat"},
    },
    "telegram.unhide_general_forum_topic": {
        "effect": "write",
        "scopes": {"chat_id": "chat"},
    },
    "telegram.unpin_all_chat_messages": {
        "effect": "destructive",
        "scopes": {"chat_id": "chat"},
    },
    "telegram.unpin_all_forum_topic_messages": {
        "effect": "destructive",
        "scopes": {"chat_id": "chat"},
    },
    "telegram.unpin_all_general_forum_topic_messages": {
        "effect": "destructive",
        "scopes": {"chat_id": "chat"},
    },
    "telegram.unpin_chat_message": {"effect": "write", "scopes": {"chat_id": "chat"}},
    "telegram.upgrade_gift": {"effect": "destructive"},
}


def string_scoped_chat_ids(capabilities):
    """Narrow each scoped chat ID from string-or-integer to string.

    Pins on the chat role compare strings, so a scoped argument must be one.
    Telegram accepts a numeric chat ID sent as a string.
    """
    for cap in capabilities:
        props = cap["parameter_schema"].get("properties", {})
        for name in ANNOTATIONS[cap["capability_id"]].get("scopes", {}):
            prop = props[name]
            if isinstance(prop.get("type"), list) and "string" in prop["type"]:
                prop["type"] = "string"
    return capabilities
