from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, ConfigDict
from typing import Optional
from datetime import datetime
from database.connection import get_db
from models.lots import Lot, Order
from models.users import User

lot_router = APIRouter(tags=["Lots"])

# ============ СУЩЕСТВУЮЩИЕ СХЕМЫ ============

class LotCreate(BaseModel):
    title: str
    description: Optional[str] = None
    price: float
    category: Optional[str] = None
    seller_id: int

class LotUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    price: Optional[float] = None
    category: Optional[str] = None

class LotResponse(BaseModel):
    id: int
    title: str
    description: Optional[str]
    price: float
    category: Optional[str]
    seller_id: int
    is_sold: int
    buyer_id: Optional[int]
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)

# ============ НОВАЯ СХЕМА ДЛЯ ПОКУПКИ ============

class BuyLotRequest(BaseModel):
    buyer_id: int

# ============ СУЩЕСТВУЮЩИЕ ЭНДПОИНТЫ (оставляем как есть) ============

@lot_router.get("/", response_model=list[LotResponse])
async def get_all_lots(db: Session = Depends(get_db)):
    """Получить все лоты"""
    try:
        lots = db.query(Lot).all()
        print(f"📊 Получено лотов: {len(lots)}")
        return lots
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Ошибка БД: {str(e)}"
        )

@lot_router.post("/", response_model=LotResponse)
async def create_lot(lot: LotCreate, db: Session = Depends(get_db)):
    """Создать новый лот"""
    try:
        # Проверяем существование продавца
        seller = db.query(User).filter(User.id == lot.seller_id).first()
        if not seller:
            raise HTTPException(
                status_code=404,
                detail="Продавец не найден"
            )
        
        # Создаем лот
        new_lot = Lot(
            title=lot.title,
            description=lot.description,
            price=lot.price,
            category=lot.category,
            seller_id=lot.seller_id
        )
        
        db.add(new_lot)
        db.commit()
        db.refresh(new_lot)
        
        print(f"✅ Создан лот: {new_lot.title} (ID: {new_lot.id})")
        return new_lot
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Ошибка при создании лота: {str(e)}"
        )

@lot_router.get("/{lot_id}", response_model=LotResponse)
async def get_lot(lot_id: int, db: Session = Depends(get_db)):
    """Получить лот по ID"""
    try:
        lot = db.query(Lot).filter(Lot.id == lot_id).first()
        if not lot:
            raise HTTPException(
                status_code=404,
                detail="Лот не найден"
            )
        return lot
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Ошибка при получении лота: {str(e)}"
        )

@lot_router.put("/{lot_id}", response_model=LotResponse)
async def update_lot(
    lot_id: int, 
    lot_update: LotUpdate, 
    db: Session = Depends(get_db)
):
    """Обновить информацию о лоте"""
    try:
        # Находим лот
        lot = db.query(Lot).filter(Lot.id == lot_id).first()
        if not lot:
            raise HTTPException(
                status_code=404,
                detail="Лот не найден"
            )
        
        # Обновляем только переданные поля
        update_data = lot_update.dict(exclude_unset=True)
        
        if not update_data:
            raise HTTPException(
                status_code=400,
                detail="Нет данных для обновления"
            )
        
        for field, value in update_data.items():
            setattr(lot, field, value)
        
        db.commit()
        db.refresh(lot)
        
        print(f"✏️ Обновлен лот ID: {lot_id}")
        return lot
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Ошибка при обновлении лота: {str(e)}"
        )

@lot_router.delete("/{lot_id}")
async def delete_lot(lot_id: int, db: Session = Depends(get_db)):
    """Удалить лот по ID"""
    try:
        # Находим лот
        lot = db.query(Lot).filter(Lot.id == lot_id).first()
        if not lot:
            raise HTTPException(
                status_code=404,
                detail="Лот не найден"
            )
        
        # Удаляем лот
        db.delete(lot)
        db.commit()
        
        print(f"🗑️ Удален лот ID: {lot_id}")
        return {
            "message": "Лот успешно удален",
            "lot_id": lot_id,
            "title": lot.title
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Ошибка при удалении лота: {str(e)}"
        )

@lot_router.delete("/")
async def delete_all_lots(db: Session = Depends(get_db)):
    """Удалить все лоты (только для тестирования!)"""
    try:
        count = db.query(Lot).count()
        db.query(Lot).delete()
        db.commit()
        
        print(f"🗑️ Удалены все лоты ({count} шт.)")
        return {
            "message": "Все лоты удалены",
            "deleted_count": count
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Ошибка при удалении лотов: {str(e)}"
        )

# ============ НОВЫЙ ЭНДПОИНТ: ПОКУПКА ЛОТА ============

@lot_router.post("/{lot_id}/buy")
async def buy_lot(
    lot_id: int, 
    buy_request: BuyLotRequest, 
    db: Session = Depends(get_db)
):
    """Купить лот (оформить заказ)"""
    try:
        print(f"🛒 Покупка лота {lot_id} пользователем {buy_request.buyer_id}")
        
        # 1. Проверяем существование лота
        lot = db.query(Lot).filter(Lot.id == lot_id).first()
        if not lot:
            raise HTTPException(
                status_code=404,
                detail="Лот не найден"
            )
        
        # 2. Проверяем существование покупателя
        buyer = db.query(User).filter(User.id == buy_request.buyer_id).first()
        if not buyer:
            raise HTTPException(
                status_code=404,
                detail="Покупатель не найден"
            )
        
        # 3. Проверяем, не продан ли уже лот
        if lot.is_sold == 1:
            raise HTTPException(
                status_code=400,
                detail="Лот уже продан"
            )
        
        # 4. Проверяем, не покупает ли продавец свой же товар
        if lot.seller_id == buy_request.buyer_id:
            raise HTTPException(
                status_code=400,
                detail="Нельзя купить свой же товар"
            )
        
        # 5. Создаем запись о заказе
        order = Order(
            lot_id=lot_id,
            buyer_id=buy_request.buyer_id,
            seller_id=lot.seller_id,
            price=lot.price,
            status="completed"
        )
        
        # 6. Обновляем лот как проданный
        lot.is_sold = 1
        lot.buyer_id = buy_request.buyer_id
        lot.sold_at = datetime.utcnow()
        
        # 7. Увеличиваем счетчик продаж у продавца
        seller = db.query(User).filter(User.id == lot.seller_id).first()
        if seller:
            seller.total_sales += 1
        
        # 8. Сохраняем изменения в базе
        db.add(order)
        db.commit()
        db.refresh(order)
        
        print(f"✅ Лот {lot_id} продан пользователю {buy_request.buyer_id}")
        
        return {
            "message": "Покупка оформлена успешно!",
            "order_id": order.id,
            "lot_id": lot_id,
            "lot_title": lot.title,
            "price": lot.price,
            "seller_id": lot.seller_id,
            "buyer_id": buy_request.buyer_id,
            "order_date": order.created_at.isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Ошибка при покупке лота: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Ошибка при оформлении покупки: {str(e)}"
        )