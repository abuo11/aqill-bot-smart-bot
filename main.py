
import asyncio
import os
from aiohttp import web
from bot import bot, dp, init_db

async def health(request):
    return web.json_response({"status": "ok"})

async def start_bot(app):
    init_db()
    app["bot_task"] = asyncio.create_task(dp.start_polling(bot))

async def stop_bot(app):
    app["bot_task"].cancel()
    try:
        await app["bot_task"]
    except asyncio.CancelledError:
        pass
    await bot.session.close()

app = web.Application()
app.router.add_get("/", health)
app.router.add_get("/health", health)
app.on_startup.append(start_bot)
app.on_cleanup.append(stop_bot)

if __name__ == "__main__":
    web.run_app(
        app,
        host="0.0.0.0",
        port=int(os.getenv("PORT", 10000))
    )
