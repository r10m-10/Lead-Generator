from contextlib import asynccontextmanager
from fastapi import FastAPI
from dotenv import load_dotenv
from playwright.async_api import async_playwright
from .routes.auth import auth_router
from .routes.leads import lead_router
from .routes.batches import batch_router
from .routes.me import me_router
from .routes.teams import team_router

load_dotenv()

@asynccontextmanager
async def lifespan(app: FastAPI):

    async with async_playwright() as p:
        browser = await p.firefox.launch(headless=True)
        app.state.browser = browser

        yield

        await browser.close()

app = FastAPI(lifespan=lifespan)

app.include_router(auth_router)
app.include_router(lead_router)
app.include_router(batch_router)
app.include_router(me_router)
app.include_router(team_router)

@app.get('/health')
def health():
    return {"status": "ok"}