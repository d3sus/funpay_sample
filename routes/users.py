from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr, ConfigDict
from typing import Optional
from datetime import datetime
from database.connection import get_db
from models.users import User
import traceback

user_router = APIRouter(tags=["Users"])

# ============ СХЕМЫ ============

class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: int
    username: str
    email: EmailStr
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)

# НОВАЯ схема для обновления имени
class UserUpdateUsername(BaseModel):
    username: str

# ============ ЭНДПОИНТЫ ============

@user_router.post("/register", response_model=UserResponse)
async def register_user(user: UserCreate, db: Session = Depends(get_db)):
    try:
        print(f"Попытка регистрации пользователя: {user.username}, {user.email}")
        
        # Проверяем, существует ли пользователь
        db_user = db.query(User).filter(
            (User.email == user.email) | (User.username == user.username)
        ).first()
        
        if db_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email или имя пользователя уже заняты"
            )
        
        # Создаем нового пользователя
        new_user = User(
            username=user.username,
            email=user.email,
            password=user.password
        )
        
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
        
        print(f"Пользователь успешно создан: ID={new_user.id}")
        
        return new_user
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"Ошибка при регистрации пользователя: {str(e)}")
        traceback.print_exc()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ошибка сервера: {str(e)}"
        )

@user_router.get("/", response_model=list[UserResponse])
async def get_all_users(db: Session = Depends(get_db)):
    users = db.query(User).all()
    return users

@user_router.get("/{user_id}", response_model=UserResponse)
async def get_user(user_id: int, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Пользователь не найден"
        )
    return user

# ============ НОВЫЙ ЭНДПОИНТ: РЕДАКТИРОВАНИЕ ИМЕНИ ============

@user_router.put("/{user_id}/username")
async def update_username(
    user_id: int, 
    user_update: UserUpdateUsername, 
    db: Session = Depends(get_db)
):
    """Изменить имя пользователя"""
    try:
        # Находим пользователя
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Пользователь не найден"
            )
        
        # Проверяем, не пустое ли имя
        if not user_update.username or user_update.username.strip() == "":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Имя пользователя не может быть пустым"
            )
        
        # Проверяем, не занято ли имя другим пользователем
        existing_user = db.query(User).filter(
            User.username == user_update.username,
            User.id != user_id
        ).first()
        
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Это имя пользователя уже занято"
            )
        
        # Сохраняем старое имя для лога
        old_username = user.username
        
        # Обновляем имя
        user.username = user_update.username
        db.commit()
        
        print(f"✏️ Имя пользователя изменено: {old_username} → {user_update.username}")
        
        return {
            "message": "Имя пользователя успешно обновлено",
            "user_id": user_id,
            "old_username": old_username,
            "new_username": user_update.username
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Ошибка при изменении имени пользователя: {str(e)}")
        traceback.print_exc()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ошибка сервера: {str(e)}"
        )

# Альтернативный вариант - PATCH запрос (частичное обновление)
@user_router.patch("/{user_id}/username")
async def patch_username(
    user_id: int, 
    user_update: UserUpdateUsername, 
    db: Session = Depends(get_db)
):
    """Изменить имя пользователя (PATCH версия)"""
    return await update_username(user_id, user_update, db)