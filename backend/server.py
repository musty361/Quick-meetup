from fastapi import FastAPI, APIRouter, HTTPException, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timezone, timedelta
import jwt
from passlib.context import CryptContext
from emergentintegrations.payments.stripe.checkout import StripeCheckout, CheckoutSessionResponse, CheckoutStatusResponse, CheckoutSessionRequest

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Security
security = HTTPBearer()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
SECRET_KEY = os.environ.get('SECRET_KEY', 'your-secret-key-here-change-in-production')
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# Stripe API Key
stripe_api_key = os.environ.get('STRIPE_API_KEY', 'sk_test_emergent')

# Create the main app without a prefix
app = FastAPI(title="QuickMeetups Pro Marketplace", description="Advanced Ecommerce + Events Marketplace Platform inspired by gtickets & Meetup")

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# ============= MODELS =============

# User Models
class User(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: EmailStr
    username: str
    hashed_password: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    is_active: bool = True
    profile_image: Optional[str] = None
    bio: Optional[str] = None

class UserCreate(BaseModel):
    email: EmailStr
    username: str
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: str
    email: str
    username: str
    created_at: datetime
    is_active: bool
    profile_image: Optional[str] = None
    bio: Optional[str] = None

# Enhanced Product Models
class Product(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    description: str
    price: float
    category: str
    image_url: str
    stock_quantity: int
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    created_by: str  # user_id
    is_active: bool = True
    tags: List[str] = []
    brand: Optional[str] = None
    rating: float = 0.0
    reviews_count: int = 0

class ProductCreate(BaseModel):
    name: str
    description: str
    price: float
    category: str
    image_url: str
    stock_quantity: int = 1
    tags: List[str] = []
    brand: Optional[str] = None

class ProductResponse(BaseModel):
    id: str
    name: str
    description: str
    price: float
    category: str
    image_url: str
    stock_quantity: int
    created_at: datetime
    created_by: str
    is_active: bool
    tags: List[str]
    brand: Optional[str]
    rating: float
    reviews_count: int

# Enhanced Event Models (inspired by gtickets & Meetup)
class Event(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str
    description: str
    event_date: datetime
    end_date: Optional[datetime] = None
    location: str
    venue_details: Optional[str] = None
    ticket_price: float
    max_attendees: int
    current_attendees: int = 0
    image_url: str
    category: str
    tags: List[str] = []
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    created_by: str  # user_id (organizer)
    organizer_name: Optional[str] = None
    organizer_bio: Optional[str] = None
    is_active: bool = True
    is_featured: bool = False
    event_type: str = "single"  # single, recurring, series
    requirements: Optional[str] = None
    what_to_bring: Optional[str] = None
    refund_policy: str = "No refunds"

class EventCreate(BaseModel):
    title: str
    description: str
    event_date: datetime
    end_date: Optional[datetime] = None
    location: str
    venue_details: Optional[str] = None
    ticket_price: float
    max_attendees: int
    image_url: str
    category: str
    tags: List[str] = []
    organizer_name: Optional[str] = None
    organizer_bio: Optional[str] = None
    event_type: str = "single"
    requirements: Optional[str] = None
    what_to_bring: Optional[str] = None
    refund_policy: str = "No refunds"

class EventResponse(BaseModel):
    id: str
    title: str
    description: str
    event_date: datetime
    end_date: Optional[datetime]
    location: str
    venue_details: Optional[str]
    ticket_price: float
    max_attendees: int
    current_attendees: int
    image_url: str
    category: str
    tags: List[str]
    created_at: datetime
    created_by: str
    organizer_name: Optional[str]
    organizer_bio: Optional[str]
    is_active: bool
    is_featured: bool
    event_type: str
    requirements: Optional[str]
    what_to_bring: Optional[str]
    refund_policy: str

# RSVP Model (Meetup-inspired)
class RSVP(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    event_id: str
    user_id: str
    status: str = "going"  # going, maybe, not_going
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    notes: Optional[str] = None

# Cart Models
class CartItem(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    product_id: Optional[str] = None
    event_id: Optional[str] = None
    quantity: int = 1
    item_type: str  # "product" or "event"
    added_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class CartItemCreate(BaseModel):
    product_id: Optional[str] = None
    event_id: Optional[str] = None
    quantity: int = 1
    item_type: str

class CartItemResponse(BaseModel):
    id: str
    product_id: Optional[str]
    event_id: Optional[str]
    quantity: int
    item_type: str
    item_details: Dict[str, Any] = {}
    added_at: datetime

# Payment Models
class PaymentTransaction(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: Optional[str] = None
    session_id: str
    payment_id: Optional[str] = None
    amount: float
    currency: str = "usd"
    payment_status: str = "pending"
    status: str = "initiated"
    metadata: Dict[str, str] = {}
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class CheckoutRequest(BaseModel):
    cart_items: List[str]  # cart item ids
    success_url: str
    cancel_url: str

# ============= AUTH HELPERS =============

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
    return pwd_context.hash(password)

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid token")
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    user = await db.users.find_one({"id": user_id})
    if user is None:
        raise HTTPException(status_code=401, detail="User not found")
    return User(**user)

# Optional auth for public endpoints
async def get_current_user_optional(request: Request) -> Optional[User]:
    try:
        auth_header = request.headers.get("Authorization")
        if not auth_header or not auth_header.startswith("Bearer "):
            return None
        token = auth_header.split(" ")[1]
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            return None
        user = await db.users.find_one({"id": user_id})
        if user is None:
            return None
        return User(**user)
    except:
        return None

# ============= ROUTES =============

@api_router.get("/")
async def root():
    return {"message": "QuickMeetups Pro Marketplace API", "version": "2.0", "features": ["gtickets-inspired", "meetup-enhanced", "stripe-payments"]}

# Auth Routes
@api_router.post("/auth/register", response_model=UserResponse)
async def register(user_data: UserCreate):
    # Check if user already exists
    existing_user = await db.users.find_one({"email": user_data.email})
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Hash password and create user
    hashed_password = get_password_hash(user_data.password)
    user = User(
        email=user_data.email,
        username=user_data.username,
        hashed_password=hashed_password
    )
    
    await db.users.insert_one(user.dict())
    return UserResponse(**user.dict())

@api_router.post("/auth/login")
async def login(user_data: UserLogin):
    user = await db.users.find_one({"email": user_data.email})
    if not user or not verify_password(user_data.password, user["hashed_password"]):
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user["id"]}, expires_delta=access_token_expires
    )
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": UserResponse(**user)
    }

@api_router.get("/auth/me", response_model=UserResponse)
async def get_current_user_info(current_user: User = Depends(get_current_user)):
    return UserResponse(**current_user.dict())

# Enhanced Product Routes
@api_router.get("/products", response_model=List[ProductResponse])
async def get_products(
    limit: int = 20, 
    skip: int = 0, 
    category: Optional[str] = None,
    search: Optional[str] = None,
    min_price: Optional[float] = None,
    max_price: Optional[float] = None,
    sort_by: str = "created_at"
):
    query = {"is_active": True}
    
    if category:
        query["category"] = category
    
    if search:
        query["$or"] = [
            {"name": {"$regex": search, "$options": "i"}},
            {"description": {"$regex": search, "$options": "i"}},
            {"tags": {"$in": [search]}}
        ]
    
    if min_price is not None:
        query["price"] = query.get("price", {})
        query["price"]["$gte"] = min_price
    
    if max_price is not None:
        query["price"] = query.get("price", {})
        query["price"]["$lte"] = max_price
    
    sort_direction = -1 if sort_by == "created_at" else 1
    products = await db.products.find(query).sort(sort_by, sort_direction).skip(skip).limit(limit).to_list(limit)
    return [ProductResponse(**product) for product in products]

@api_router.get("/products/{product_id}", response_model=ProductResponse)
async def get_product(product_id: str):
    product = await db.products.find_one({"id": product_id, "is_active": True})
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return ProductResponse(**product)

@api_router.post("/products", response_model=ProductResponse)
async def create_product(product_data: ProductCreate, current_user: User = Depends(get_current_user)):
    product = Product(
        **product_data.dict(),
        created_by=current_user.id
    )
    await db.products.insert_one(product.dict())
    return ProductResponse(**product.dict())

# Enhanced Event Routes (gtickets & Meetup inspired)
@api_router.get("/events", response_model=List[EventResponse])
async def get_events(
    limit: int = 20, 
    skip: int = 0, 
    category: Optional[str] = None,
    search: Optional[str] = None,
    min_price: Optional[float] = None,
    max_price: Optional[float] = None,
    location: Optional[str] = None,
    upcoming_only: bool = True,
    featured_only: bool = False,
    sort_by: str = "event_date"
):
    query = {"is_active": True}
    
    if upcoming_only:
        query["event_date"] = {"$gte": datetime.now(timezone.utc)}
    
    if featured_only:
        query["is_featured"] = True
    
    if category:
        query["category"] = category
    
    if location:
        query["location"] = {"$regex": location, "$options": "i"}
    
    if search:
        query["$or"] = [
            {"title": {"$regex": search, "$options": "i"}},
            {"description": {"$regex": search, "$options": "i"}},
            {"tags": {"$in": [search]}},
            {"location": {"$regex": search, "$options": "i"}}
        ]
    
    if min_price is not None:
        query["ticket_price"] = query.get("ticket_price", {})
        query["ticket_price"]["$gte"] = min_price
    
    if max_price is not None:
        query["ticket_price"] = query.get("ticket_price", {})
        query["ticket_price"]["$lte"] = max_price
    
    sort_direction = 1 if sort_by == "event_date" else -1
    events = await db.events.find(query).sort(sort_by, sort_direction).skip(skip).limit(limit).to_list(limit)
    return [EventResponse(**event) for event in events]

@api_router.get("/events/{event_id}", response_model=EventResponse)
async def get_event(event_id: str):
    event = await db.events.find_one({"id": event_id, "is_active": True})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    return EventResponse(**event)

@api_router.post("/events", response_model=EventResponse)
async def create_event(event_data: EventCreate, current_user: User = Depends(get_current_user)):
    event = Event(
        **event_data.dict(),
        created_by=current_user.id
    )
    await db.events.insert_one(event.dict())
    return EventResponse(**event.dict())

# RSVP Routes (Meetup-inspired)
@api_router.post("/events/{event_id}/rsvp")
async def rsvp_to_event(event_id: str, status: str, notes: Optional[str] = None, current_user: User = Depends(get_current_user)):
    # Check if event exists
    event = await db.events.find_one({"id": event_id, "is_active": True})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    # Check existing RSVP
    existing_rsvp = await db.rsvps.find_one({"event_id": event_id, "user_id": current_user.id})
    
    if existing_rsvp:
        # Update existing RSVP
        await db.rsvps.update_one(
            {"id": existing_rsvp["id"]},
            {"$set": {"status": status, "notes": notes}}
        )
    else:
        # Create new RSVP
        rsvp = RSVP(
            event_id=event_id,
            user_id=current_user.id,
            status=status,
            notes=notes
        )
        await db.rsvps.insert_one(rsvp.dict())
    
    # Update event attendee count
    going_count = await db.rsvps.count_documents({"event_id": event_id, "status": "going"})
    await db.events.update_one(
        {"id": event_id},
        {"$set": {"current_attendees": going_count}}
    )
    
    return {"message": f"RSVP updated to {status}"}

@api_router.get("/events/{event_id}/attendees")
async def get_event_attendees(event_id: str):
    attendees = await db.rsvps.find({"event_id": event_id, "status": "going"}).to_list(1000)
    return {"attendees": len(attendees), "event_id": event_id}

# Cart Routes
@api_router.get("/cart", response_model=List[CartItemResponse])
async def get_cart(current_user: User = Depends(get_current_user)):
    cart_items = await db.cart_items.find({"user_id": current_user.id}).to_list(1000)
    
    # Enrich cart items with product/event details
    enriched_items = []
    for item in cart_items:
        cart_item = CartItemResponse(**item)
        
        if item["item_type"] == "product" and item["product_id"]:
            product = await db.products.find_one({"id": item["product_id"]})
            if product:
                cart_item.item_details = {
                    "name": product["name"],
                    "price": product["price"],
                    "image_url": product["image_url"],
                    "category": product["category"]
                }
        
        elif item["item_type"] == "event" and item["event_id"]:
            event = await db.events.find_one({"id": item["event_id"]})
            if event:
                cart_item.item_details = {
                    "name": event["title"],
                    "price": event["ticket_price"],
                    "image_url": event["image_url"],
                    "category": event["category"],
                    "event_date": event["event_date"]
                }
        
        enriched_items.append(cart_item)
    
    return enriched_items

@api_router.post("/cart/add")
async def add_to_cart(cart_data: CartItemCreate, current_user: User = Depends(get_current_user)):
    # Validate item exists
    if cart_data.item_type == "product" and cart_data.product_id:
        product = await db.products.find_one({"id": cart_data.product_id, "is_active": True})
        if not product:
            raise HTTPException(status_code=404, detail="Product not found")
        if product["stock_quantity"] < cart_data.quantity:
            raise HTTPException(status_code=400, detail="Insufficient stock")
    
    elif cart_data.item_type == "event" and cart_data.event_id:
        event = await db.events.find_one({"id": cart_data.event_id, "is_active": True})
        if not event:
            raise HTTPException(status_code=404, detail="Event not found")
        if event["current_attendees"] >= event["max_attendees"]:
            raise HTTPException(status_code=400, detail="Event is sold out")
    
    # Check if item already in cart
    existing_item = await db.cart_items.find_one({
        "user_id": current_user.id,
        "product_id": cart_data.product_id,
        "event_id": cart_data.event_id,
        "item_type": cart_data.item_type
    })
    
    if existing_item:
        # Update quantity
        new_quantity = existing_item["quantity"] + cart_data.quantity
        await db.cart_items.update_one(
            {"id": existing_item["id"]},
            {"$set": {"quantity": new_quantity}}
        )
        return {"message": "Cart updated"}
    
    # Add new item
    cart_item = CartItem(
        user_id=current_user.id,
        **cart_data.dict()
    )
    await db.cart_items.insert_one(cart_item.dict())
    return {"message": "Item added to cart"}

@api_router.delete("/cart/{item_id}")
async def remove_from_cart(item_id: str, current_user: User = Depends(get_current_user)):
    result = await db.cart_items.delete_one({"id": item_id, "user_id": current_user.id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Cart item not found")
    return {"message": "Item removed from cart"}

# Enhanced Payment Routes
@api_router.post("/checkout/session")
async def create_checkout_session(checkout_data: CheckoutRequest, current_user: User = Depends(get_current_user)):
    # Get cart items
    cart_items = await db.cart_items.find({
        "id": {"$in": checkout_data.cart_items},
        "user_id": current_user.id
    }).to_list(1000)
    
    if not cart_items:
        raise HTTPException(status_code=400, detail="No valid cart items found")
    
    # Calculate total amount and prepare line items
    total_amount = 0.0
    items_details = []
    
    for item in cart_items:
        if item["item_type"] == "product":
            product = await db.products.find_one({"id": item["product_id"]})
            if product:
                price = product["price"] * item["quantity"]
                total_amount += price
                items_details.append({
                    "type": "product",
                    "id": product["id"],
                    "name": product["name"],
                    "quantity": item["quantity"],
                    "price": product["price"]
                })
        
        elif item["item_type"] == "event":
            event = await db.events.find_one({"id": item["event_id"]})
            if event:
                price = event["ticket_price"] * item["quantity"]
                total_amount += price
                items_details.append({
                    "type": "event",
                    "id": event["id"],
                    "name": event["title"],
                    "quantity": item["quantity"],
                    "price": event["ticket_price"]
                })
    
    if total_amount <= 0:
        raise HTTPException(status_code=400, detail="Invalid total amount")
    
    # Initialize Stripe checkout
    webhook_url = f"{checkout_data.success_url.split('/success')[0]}/api/webhook/stripe"
    stripe_checkout = StripeCheckout(api_key=stripe_api_key, webhook_url=webhook_url)
    
    # Create checkout session
    checkout_request = CheckoutSessionRequest(
        amount=total_amount,
        currency="usd",
        success_url=checkout_data.success_url + "?session_id={CHECKOUT_SESSION_ID}",
        cancel_url=checkout_data.cancel_url,
        metadata={
            "user_id": current_user.id,
            "cart_items": ",".join(checkout_data.cart_items),
            "items_count": str(len(items_details)),
            "platform": "quickmeetups-pro"
        }
    )
    
    session = await stripe_checkout.create_checkout_session(checkout_request)
    
    # Create payment transaction record
    payment_transaction = PaymentTransaction(
        user_id=current_user.id,
        session_id=session.session_id,
        amount=total_amount,
        currency="usd",
        payment_status="pending",
        status="initiated",
        metadata={
            "user_id": current_user.id,
            "cart_items": ",".join(checkout_data.cart_items),
            "items_details": str(items_details)
        }
    )
    
    await db.payment_transactions.insert_one(payment_transaction.dict())
    
    return {
        "url": session.url,
        "session_id": session.session_id,
        "amount": total_amount
    }

@api_router.get("/checkout/status/{session_id}")
async def get_checkout_status(session_id: str, current_user: User = Depends(get_current_user)):
    # Get payment transaction
    transaction = await db.payment_transactions.find_one({
        "session_id": session_id,
        "user_id": current_user.id
    })
    
    if not transaction:
        raise HTTPException(status_code=404, detail="Transaction not found")
    
    # Initialize Stripe checkout
    stripe_checkout = StripeCheckout(api_key=stripe_api_key)
    
    # Get checkout status from Stripe
    checkout_status = await stripe_checkout.get_checkout_status(session_id)
    
    # Update transaction if status changed
    if checkout_status.payment_status != transaction["payment_status"]:
        await db.payment_transactions.update_one(
            {"session_id": session_id},
            {
                "$set": {
                    "payment_status": checkout_status.payment_status,
                    "status": checkout_status.status,
                    "updated_at": datetime.now(timezone.utc)
                }
            }
        )
        
        # If payment successful, clear cart and process orders
        if checkout_status.payment_status == "paid":
            cart_items_ids = transaction["metadata"].get("cart_items", "").split(",")
            if cart_items_ids:
                # Clear cart items
                await db.cart_items.delete_many({
                    "id": {"$in": cart_items_ids},
                    "user_id": current_user.id
                })
                
                # Update event attendee counts for event tickets
                for cart_item_id in cart_items_ids:
                    cart_item = await db.cart_items.find_one({"id": cart_item_id})
                    if cart_item and cart_item["item_type"] == "event":
                        await db.events.update_one(
                            {"id": cart_item["event_id"]},
                            {"$inc": {"current_attendees": cart_item["quantity"]}}
                        )
    
    return {
        "session_id": session_id,
        "payment_status": checkout_status.payment_status,
        "status": checkout_status.status,
        "amount_total": checkout_status.amount_total,
        "currency": checkout_status.currency
    }

@api_router.post("/webhook/stripe")
async def stripe_webhook(request: Request):
    body = await request.body()
    signature = request.headers.get("Stripe-Signature")
    
    # Initialize Stripe checkout
    stripe_checkout = StripeCheckout(api_key=stripe_api_key)
    
    try:
        webhook_response = await stripe_checkout.handle_webhook(body, signature)
        
        # Update payment transaction
        await db.payment_transactions.update_one(
            {"session_id": webhook_response.session_id},
            {
                "$set": {
                    "payment_status": webhook_response.payment_status,
                    "updated_at": datetime.now(timezone.utc)
                }
            }
        )
        
        return {"status": "success"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# Analytics & Stats Routes
@api_router.get("/stats")
async def get_platform_stats():
    total_products = await db.products.count_documents({"is_active": True})
    total_events = await db.events.count_documents({"is_active": True})
    total_users = await db.users.count_documents({"is_active": True})
    total_transactions = await db.payment_transactions.count_documents({"payment_status": "paid"})
    
    return {
        "products": total_products,
        "events": total_events,
        "users": total_users,
        "transactions": total_transactions
    }

# Enhanced Sample Data Creation
@api_router.post("/sample-data")
async def create_enhanced_sample_data():
    # Enhanced sample products with better categorization
    sample_products = [
        {
            "name": "Premium Wireless Headphones",
            "description": "Premium wireless headphones with active noise cancellation, 30-hour battery life, and crystal-clear audio quality. Perfect for work, travel, and entertainment.",
            "price": 199.99,
            "category": "Electronics",
            "image_url": "https://images.unsplash.com/photo-1498049794561-7780e7231661",
            "stock_quantity": 50,
            "created_by": "system",
            "tags": ["wireless", "noise-cancelling", "premium", "audio"],
            "brand": "TechSound",
            "rating": 4.8,
            "reviews_count": 324
        },
        {
            "name": "Gaming Setup Pro",
            "description": "Complete gaming setup with mechanical keyboard, gaming mouse, and RGB accessories. Designed for professional gamers and enthusiasts.",
            "price": 299.99,
            "category": "Electronics",
            "image_url": "https://images.unsplash.com/photo-1550009158-9ebf69173e03",
            "stock_quantity": 25,
            "created_by": "system",
            "tags": ["gaming", "mechanical", "rgb", "pro"],
            "brand": "GameMaster",
            "rating": 4.7,
            "reviews_count": 186
        },
        {
            "name": "Ergonomic Workspace Bundle",
            "description": "Complete ergonomic workspace solution including standing desk, monitor arms, and productivity accessories. Boost your productivity and comfort.",
            "price": 599.99,
            "category": "Office",
            "image_url": "https://images.pexels.com/photos/356056/pexels-photo-356056.jpeg",
            "stock_quantity": 15,
            "created_by": "system",
            "tags": ["ergonomic", "productivity", "workspace", "health"],
            "brand": "ErgoPro",
            "rating": 4.9,
            "reviews_count": 98
        }
    ]
    
    # Enhanced sample events with detailed information
    sample_events = [
        {
            "title": "Tech Innovation Summit 2025",
            "description": "Join industry leaders, startups, and innovators for a full day of insights into the future of technology. Featuring keynotes from top tech CEOs, interactive workshops, and networking opportunities.",
            "event_date": datetime(2025, 3, 15, 9, 0, tzinfo=timezone.utc),
            "end_date": datetime(2025, 3, 15, 18, 0, tzinfo=timezone.utc),
            "location": "San Francisco Convention Center",
            "venue_details": "Hall A, 747 Howard St, San Francisco, CA 94103. Parking available on-site.",
            "ticket_price": 149.99,
            "max_attendees": 500,
            "image_url": "https://images.unsplash.com/photo-1560439514-0fc9d2cd5e1b",
            "category": "Technology",
            "tags": ["tech", "innovation", "networking", "AI", "startups"],
            "created_by": "system",
            "organizer_name": "Tech Innovators Collective",
            "organizer_bio": "Leading technology conference organizer with 10+ years experience.",
            "is_featured": True,
            "event_type": "single",
            "requirements": "Professional attire recommended. Bring business cards for networking.",
            "what_to_bring": "Laptop for workshop sessions, notebook, business cards",
            "refund_policy": "Full refund up to 7 days before event. No refunds after."
        },
        {
            "title": "Startup Networking & Pitch Night",
            "description": "Connect with entrepreneurs, investors, and industry experts in an evening of networking and startup pitches. Great opportunity to find co-founders, investors, or your next career move.",
            "event_date": datetime(2025, 2, 28, 18, 30, tzinfo=timezone.utc),
            "end_date": datetime(2025, 2, 28, 22, 0, tzinfo=timezone.utc),
            "location": "Downtown Business Center",
            "venue_details": "Innovation Hub, 123 Market Street, 5th Floor. Free valet parking.",
            "ticket_price": 75.00,
            "max_attendees": 200,
            "image_url": "https://images.unsplash.com/photo-1540575467063-178a50c2df87",
            "category": "Business",
            "tags": ["startup", "networking", "pitch", "investors", "entrepreneurs"],
            "created_by": "system",
            "organizer_name": "Startup Community SF",
            "organizer_bio": "Building the startup ecosystem in San Francisco since 2018.",
            "is_featured": True,
            "event_type": "single",
            "requirements": "Bring your elevator pitch and business cards. Open to all experience levels.",
            "what_to_bring": "Business cards, pitch deck (optional), positive attitude",
            "refund_policy": "50% refund up to 3 days before event."
        },
        {
            "title": "Hands-on AI Development Workshop",
            "description": "Intensive workshop covering practical AI development and implementation. Learn to build and deploy AI models with real-world applications. Perfect for developers and data scientists.",
            "event_date": datetime(2025, 2, 20, 14, 0, tzinfo=timezone.utc),
            "end_date": datetime(2025, 2, 20, 18, 0, tzinfo=timezone.utc),
            "location": "Tech Hub - Building A",
            "venue_details": "Room 201, 456 Tech Boulevard. Limited to 50 participants for hands-on learning.",
            "ticket_price": 99.99,
            "max_attendees": 50,
            "image_url": "https://images.unsplash.com/photo-1505373877841-8d25f7d46678",
            "category": "Workshop",
            "tags": ["AI", "machine-learning", "hands-on", "development", "python"],
            "created_by": "system",
            "organizer_name": "AI Academy",
            "organizer_bio": "Expert AI instructors with industry experience at Google, OpenAI, and Tesla.",
            "is_featured": False,
            "event_type": "single",
            "requirements": "Basic Python knowledge required. Laptop with Python 3.8+ installed.",
            "what_to_bring": "Laptop with Python environment, charger, notebook for notes",
            "refund_policy": "Full refund up to 5 days before workshop."
        }
    ]
    
    # Insert enhanced products
    for product_data in sample_products:
        product = Product(**product_data)
        await db.products.insert_one(product.dict())
    
    # Insert enhanced events
    for event_data in sample_events:
        event = Event(**event_data)
        await db.events.insert_one(event.dict())
    
    return {
        "message": "Enhanced sample data created successfully",
        "products": len(sample_products),
        "events": len(sample_events),
        "features": ["gtickets-inspired", "meetup-enhanced", "stripe-ready"]
    }

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
