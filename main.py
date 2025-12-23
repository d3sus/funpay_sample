from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from database.connection import engine, Base
import traceback

# Импорты моделей (чтобы SQLAlchemy их зарегистрировал)
import models.users
import models.lots

# Импорты роутеров
from routes import users, lots

# Создаем таблицы при запуске приложения
print("Создание таблиц в базе данных...")
Base.metadata.create_all(bind=engine)
print("Таблицы созданы")

# Создаем приложение FastAPI
app = FastAPI(
    title="FunPay API",
    description="API для площадки объявлений",
    version="1.0.0",
    debug=True
)

# Middleware для отлова ошибок
@app.middleware("http")
async def catch_exceptions(request, call_next):
    try:
        return await call_next(request)
    except Exception as e:
        print(f"Ошибка: {type(e).__name__}: {str(e)}")
        traceback.print_exc()
        from fastapi.responses import JSONResponse
        return JSONResponse(
            status_code=500,
            content={"error": "Internal Server Error", "detail": str(e)}
        )

# Подключаем маршруты (ВАЖНО: исправлены импорты)
app.include_router(users.user_router, prefix="/users", tags=["Users"])
app.include_router(lots.lot_router, prefix="/lots", tags=["Lots"])

@app.get("/")
async def root():
    return {
        "message": "Добро пожаловать в FunPay API",
        "endpoints": {
            "users": "/users",
            "lots": "/lots",
            "docs": "/docs"
        }
    }

@app.get("/health")
async def health_check():
    return {"status": "ok"}

if __name__ == "__main__":
    import uvicorn
    print("\nЗапуск FunPay API...")
    print("Документация: http://localhost:8000/docs")
    print("Пользователи: http://localhost:8000/users")
    print("Лоты: http://localhost:8000/lots")
    print("\nНажмите Ctrl+C для остановки\n")
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)

    # Тестовый эндпоинт для проверки
@app.get("/test")
async def test_endpoint():
    return {
        "status": "ok",
        "message": "API работает",
        "endpoints": [
            {"path": "/users", "methods": ["GET", "POST"]},
            {"path": "/lots", "methods": ["GET", "POST"]},
            {"path": "/docs", "methods": ["GET"]}
        ]
    }