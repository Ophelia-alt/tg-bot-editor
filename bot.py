import qrcode
import asyncio
import sys
# Импортируем копирование, чтобы не ломать старые данные
from copy import deepcopy 
from telethon import TelegramClient, events, errors
from telethon.tl.types import MessageEntityCustomEmoji

# --- ТВОИ КЛЮЧИ ---
api_id = 37072255
api_hash = 'ce9d0119b904b5b8a38b8227f768152f'

# --- НАСТРОЙКИ ---
TARGET_CHANNEL_ID = -1001798578745
CUSTOM_EMOJI_ID = 5384125162079668463  # Твой мопед
TRIGGER_WORDS = ["бпла", "шахед", "герань", "дрон", "шах"]

client = TelegramClient('my_own_session', api_id, api_hash)

# Правильный подсчет длины для Телеграма (UTF-16)
def len_utf16(text):
    return len(text.encode('utf-16-le')) // 2

async def main():
    print("🔄 Запуск...")
    try:
        await client.connect()
    except Exception as e:
        print(f"❌ Ошибка подключения: {e}")
        input("Нажми Enter...")
        return

    if not await client.is_user_authorized():
        # Код входа (сократил, так как ты уже вошел)
        print("📲 Требуется вход! Удали файл сессии и запусти заново.")
        return
    
    print("\n✅ БОТ РАБОТАЕТ! (Сохраняет другие эмодзи)")

    @client.on(events.NewMessage(chats=TARGET_CHANNEL_ID))
    async def handler(event):
        try:
            if event.out:
                text = event.raw_text
                text_lower = text.lower()
                
                new_text = text
                shift_offset = 0 # Насколько сдвигать старые смайлы
                
                # 1. Нужно ли добавить мопед в начало?
                if any(word in text_lower for word in TRIGGER_WORDS):
                    if not text.startswith("🛵"):
                        prefix = "🛵 "
                        new_text = f"{prefix}{text}"
                        # Считаем сдвиг в формате UTF-16
                        shift_offset = len_utf16(prefix)
                        print("➕ Добавил мопед в начало.")

                # Если мопедов нет и текст не менялся - выходим
                if shift_offset == 0 and "🛵" not in new_text:
                    return

                # 2. СОБИРАЕМ СУЩНОСТИ (ENTITIES)
                final_entities = []

                # А) Сначала берем ВСЕ старые сущности (другие смайлы, ссылки, жирный текст)
                if event.entities:
                    for ent in event.entities:
                        # Делаем копию, чтобы не испортить оригинал
                        new_ent = deepcopy(ent)
                        
                        # Сдвигаем их вправо, если мы добавили текст в начало
                        new_ent.offset += shift_offset
                        
                        # Важный момент: Если старая сущность - это наш МОПЕД,
                        # мы её НЕ добавляем (потому что мы пересоздадим её с правильным ID ниже).
                        # Как проверить? Проверяем, какой символ стоит на этом месте в НОВОМ тексте.
                        # Но проще просто оставить дубликат, Телеграм разберется, 
                        # или просто надеяться, что наш новый слой перекроет старый.
                        # ЛУЧШЕЕ РЕШЕНИЕ: Оставляем всё как есть, просто сдвигаем.
                        
                        final_entities.append(new_ent)

                # Б) Теперь ищем ВСЕ 🛵 в новом тексте и накладываем СВЕРХУ наш Премиум
                import re
                for match in re.finditer("🛵", new_text):
                    # Позиция в UTF-16
                    start_utf16 = len_utf16(new_text[:match.start()])
                    
                    # Удаляем старые сущности, которые могут быть на этом месте (чтобы не было конфликта)
                    # (Фильтруем список: оставляем только те, которые НЕ начинаются там же, где наш мопед)
                    final_entities = [e for e in final_entities if e.offset != start_utf16]
                    
                    # Создаем нашу сущность
                    premium_ent = MessageEntityCustomEmoji(
                        offset=start_utf16,
                        length=2, # Длина смайла всегда 2
                        document_id=CUSTOM_EMOJI_ID
                    )
                    final_entities.append(premium_ent)

                # 3. Отправляем
                await client.edit_message(
                    event.chat_id,
                    event.id,
                    new_text,
                    formatting_entities=final_entities
                )
                print(f"✅ Готово! (Все смайлы сохранены)")
        
        except Exception as e:
            print(f"⚠️ Ошибка: {e}")

    await client.run_until_disconnected()

if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Выход...")
    except Exception as e:
        print(f"КРИТИЧЕСКАЯ ОШИБКА: {e}")
        input("Нажми Enter...")
