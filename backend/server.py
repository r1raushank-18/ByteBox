from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, APIRouter, HTTPException, Depends, Request, Response
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import ReturnDocument
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime, timezone, timedelta
import os, uuid, secrets, bcrypt, jwt, logging, io, csv

client = AsyncIOMotorClient(os.environ["MONGO_URL"])
db = client[os.environ["DB_NAME"]]
app = FastAPI(title="BYTE BOX API")
api = APIRouter(prefix="/api")
JWT_SECRET = os.environ["JWT_SECRET"]
FRONTEND_URL = os.environ.get("FRONTEND_URL", "http://localhost:3000")

class LoginInput(BaseModel): email: str; password: str
class CheckoutItem(BaseModel): menu_item_id: str; quantity: int = Field(ge=1, le=20)
class CheckoutInput(BaseModel): customer_name: str = Field(min_length=2, max_length=80); customer_reference: Optional[str] = Field(default=None, max_length=80); items: List[CheckoutItem]; payment_method: str = "Cash at Counter"
class MenuInput(BaseModel): name: str; description: str = ""; category: str; price: float = Field(gt=0); image_url: str; food_type: str = "Veg"; is_available: bool = True
class StatusInput(BaseModel): status: str; cancellation_reason: Optional[str] = None

def now(): return datetime.now(timezone.utc).isoformat()
def hash_password(password): return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
def verify_password(password, hashed): return bcrypt.checkpw(password.encode(), hashed.encode())
def token_for(user): return jwt.encode({"sub": user["id"], "email": user["email"], "role": user["role"], "exp": datetime.now(timezone.utc)+timedelta(hours=8)}, JWT_SECRET, algorithm="HS256")
def clean(doc):
    if not doc: return None
    doc = {k:v for k,v in doc.items() if k != "_id"}
    return doc

async def current_user(request: Request):
    raw = request.cookies.get("access_token") or request.headers.get("Authorization", "").replace("Bearer ", "")
    if not raw: raise HTTPException(401, "Staff login required")
    try: payload = jwt.decode(raw, JWT_SECRET, algorithms=["HS256"])
    except jwt.PyJWTError: raise HTTPException(401, "Session expired")
    user = await db.users.find_one({"id": payload.get("sub")}, {"_id": 0})
    if not user: raise HTTPException(401, "User not found")
    return user

async def staff(user=Depends(current_user)):
    if user["role"] not in ["staff", "admin"]: raise HTTPException(403, "Staff access required")
    return user
async def admin(user=Depends(current_user)):
    if user["role"] != "admin": raise HTTPException(403, "Admin access required")
    return user

@app.on_event("startup")
async def startup():
    await db.users.create_index("email", unique=True)
    await db.menu_items.create_index("id", unique=True)
    await db.orders.create_index("token_number", unique=True)
    await db.login_attempts.create_index("identifier", unique=True)
    await db.menu_items.delete_many({"food_type": {"$ne": "Veg"}})
    accounts = [
        (os.environ["STAFF_ID"].lower().strip(), os.environ["STAFF_PASSWORD"], "staff", "BYTE BOX Staff"),
        (os.environ["OWNER_ID"].lower().strip(), os.environ["OWNER_PASSWORD"], "admin", "BYTE BOX Owner"),
    ]
    valid_ids = [a[0] for a in accounts]
    # Remove any legacy accounts that no longer match the configured IDs
    await db.users.delete_many({"email": {"$nin": valid_ids}})
    for staff_id, password, role, name in accounts:
        existing = await db.users.find_one({"email": staff_id})
        if not existing:
            await db.users.insert_one({"id": str(uuid.uuid4()), "email": staff_id, "password_hash": hash_password(password), "name": name, "role": role, "created_at": now()})
            continue
        update = {}
        if existing.get("role") != role: update["role"] = role
        if existing.get("name") != name: update["name"] = name
        if not verify_password(password, existing["password_hash"]): update["password_hash"] = hash_password(password)
        if update:
            await db.users.update_one({"email": staff_id}, {"$set": update})
    if await db.menu_items.count_documents({}) == 0:
        items = [
            ("Hot Tea","Strong masala chai","Beverages",20,"beverage_item","Veg"),("Cold Coffee","Chilled coffee with a creamy finish","Beverages",70,"beverage_item","Veg"),("Samosa","Crisp pastry, spiced potato filling","Snacks & Fast Food",25,"snacks_item","Veg"),("Veg Sandwich","Toasted bread with fresh vegetables","Snacks & Fast Food",65,"burger_item","Veg"),("Paneer Patties","Flaky pastry with spiced paneer","Snacks & Fast Food",45,"snacks_item","Veg"),("Veg Burger","Loaded campus classic with fries","Snacks & Fast Food",90,"burger_item","Veg"),("French Fries","Golden, salted and crunchy","Snacks & Fast Food",60,"snacks_item","Veg"),("Maggi","Hot noodles with masala seasoning","Meals & Combos",55,"snacks_item","Veg"),("Masala Dosa","Crisp dosa with potato masala","Meals & Combos",90,"snacks_item","Veg"),("Veg Thali","A complete hearty campus meal","Meals & Combos",140,"burger_item","Veg"),("Chicken Sandwich","Grilled chicken and fresh greens","Meals & Combos",120,"burger_item","Non-Veg"),("Brownie","Rich chocolate square","Desserts",55,"burger_item","Veg")]
        urls = {"burger_item":"https://images.unsplash.com/photo-1596649299486-4cdea56fd59d?crop=entropy&cs=srgb&fm=jpg&q=85","beverage_item":"https://images.unsplash.com/photo-1553787499-6f9133860278?crop=entropy&cs=srgb&fm=jpg&q=85","snacks_item":"https://images.unsplash.com/photo-1601050690597-df0568f70950?crop=entropy&cs=srgb&fm=jpg&q=85"}
        await db.menu_items.insert_many([{"id":str(uuid.uuid4()),"name":n,"description":d,"category":c,"price":p,"image_url":urls[img],"food_type":f,"is_available":True,"created_at":now()} for n,d,c,p,img,f in items])

@api.post("/auth/login")
async def login(data: LoginInput, response: Response, request: Request):
    # Key by normalized account email so proxy address changes cannot bypass lockout.
    identifier = data.email.lower().strip()
    attempt = await db.login_attempts.find_one({"identifier": identifier}, {"_id": 0})
    if attempt and attempt.get("locked_until", "") > now():
        raise HTTPException(429, "Too many attempts. Try again in 15 minutes.")
    user = await db.users.find_one({"email": data.email.lower().strip()})
    if not user or not verify_password(data.password, user["password_hash"]):
        failures = (attempt.get("failures", 0) if attempt else 0) + 1
        update = {"identifier": identifier, "failures": failures, "updated_at": now()}
        if failures >= 5: update["locked_until"] = (datetime.now(timezone.utc) + timedelta(minutes=15)).isoformat()
        await db.login_attempts.update_one({"identifier": identifier}, {"$set": update}, upsert=True)
        raise HTTPException(401, "Invalid email or password")
    await db.login_attempts.delete_one({"identifier": identifier})
    response.set_cookie("access_token", token_for(user), httponly=True, samesite="lax", max_age=28800, secure=False)
    return {"id":user["id"],"email":user["email"],"name":user["name"],"role":user["role"]}
@api.post("/auth/logout")
async def logout(response: Response): response.delete_cookie("access_token"); return {"ok":True}
@api.get("/auth/me")
async def me(user=Depends(current_user)): return {k:v for k,v in user.items() if k != "password_hash"}

@api.get("/menu")
async def menu(): return [clean(x) async for x in db.menu_items.find({"food_type":"Veg"}, {"_id":0}).sort("name",1)]
@api.get("/orders/{order_id}")
async def order(order_id: str):
    item = await db.orders.find_one({"id":order_id}, {"_id":0})
    if not item: raise HTTPException(404, "Order not found")
    return item
@api.post("/orders")
async def create_order(data: CheckoutInput):
    if data.payment_method != "Cash at Counter" or not data.items: raise HTTPException(400, "Choose items and Cash at Counter")
    ids = [x.menu_item_id for x in data.items]
    docs = await db.menu_items.find({"id":{"$in":ids},"is_available":True,"food_type":"Veg"},{"_id":0}).to_list(100)
    by_id = {x["id"]:x for x in docs}
    if len(by_id) != len(set(ids)): raise HTTPException(400,"One or more items are unavailable")
    lines=[]
    for x in data.items:
        item=by_id[x.menu_item_id]; lines.append({"menu_item_id":item["id"],"item_name_snapshot":item["name"],"unit_price":item["price"],"quantity":x.quantity,"line_total":round(item["price"]*x.quantity,2)})
    subtotal=round(sum(x["line_total"] for x in lines),2); seq=await db.counters.find_one_and_update({"id":"token"},{"$inc":{"value":1}},upsert=True,return_document=ReturnDocument.AFTER); number=seq["value"]
    doc={"id":str(uuid.uuid4()),"token_number":f"B-{100+number}","customer_name":data.customer_name,"customer_reference":data.customer_reference,"status":"Preparing","payment_method":"Cash at Counter","subtotal":subtotal,"total_amount":subtotal,"items":lines,"created_at":now(),"updated_at":now()}
    await db.orders.insert_one(doc); return clean(doc)
@api.get("/staff/orders")
async def staff_orders(user=Depends(staff)):
    return [clean(x) async for x in db.orders.find({"status":{"$in":["Preparing","Ready for Pickup"]}},{"_id":0}).sort("created_at",1)]
@api.patch("/staff/orders/{order_id}")
async def change_status(order_id: str, data: StatusInput, user=Depends(staff)):
    existing=await db.orders.find_one({"id":order_id},{"_id":0})
    allowed={"Preparing":["Ready for Pickup","Cancelled"],"Ready for Pickup":["Completed","Cancelled"],"Completed":[],"Cancelled":[]}
    if not existing or data.status not in allowed.get(existing["status"],[]): raise HTTPException(400,"Invalid status transition")
    await db.orders.update_one({"id":order_id},{"$set":{"status":data.status,"cancellation_reason":data.cancellation_reason,"updated_at":now()}})
    return await db.orders.find_one({"id":order_id},{"_id":0})
@api.get("/admin/summary")
async def summary(user=Depends(admin)):
    start=datetime.now(timezone.utc).date().isoformat(); orders=await db.orders.find({"created_at":{"$gte":start}},{"_id":0}).to_list(1000)
    return {"total_orders":len(orders),"active_orders":sum(x["status"] in ["Preparing","Ready for Pickup"] for x in orders),"completed_orders":sum(x["status"]=="Completed" for x in orders),"cancelled_orders":sum(x["status"]=="Cancelled" for x in orders),"order_value":round(sum(x["total_amount"] for x in orders),2),"recent":orders[-8:][::-1]}
@api.get("/admin/menu")
async def admin_menu(user=Depends(admin)): return [clean(x) async for x in db.menu_items.find({}, {"_id":0}).sort("name",1)]
@api.post("/admin/menu")
async def add_menu(data:MenuInput,user=Depends(admin)):
    doc={"id":str(uuid.uuid4()),**data.model_dump(),"food_type":"Veg","created_at":now()}; await db.menu_items.insert_one(doc); return clean(doc)
@api.put("/admin/menu/{item_id}")
async def edit_menu(item_id:str,data:MenuInput,user=Depends(admin)):
    payload=data.model_dump(); payload["food_type"]="Veg"; await db.menu_items.update_one({"id":item_id},{"$set":payload}); return await db.menu_items.find_one({"id":item_id},{"_id":0})
@api.delete("/admin/menu/{item_id}")
async def delete_menu(item_id:str,user=Depends(admin)):
    await db.menu_items.delete_one({"id":item_id}); return {"ok":True}
@api.get("/admin/orders")
async def admin_orders(date: Optional[str] = None, user=Depends(admin)):
    # Default to today's orders (UTC date). Pass date=YYYY-MM-DD or 'all' for the entire history.
    query = {}
    if date != "all":
        day = date or datetime.now(timezone.utc).date().isoformat()
        try:
            datetime.strptime(day, "%Y-%m-%d")
        except ValueError:
            raise HTTPException(400, "Invalid date, expected YYYY-MM-DD")
        query = {"created_at": {"$gte": day, "$lt": day + "~"}}
    return [clean(x) async for x in db.orders.find(query, {"_id":0}).sort("created_at",-1).limit(500)]

@api.get("/admin/orders/export")
async def export_orders(date: Optional[str] = None, user=Depends(admin)):
    query = {}
    label = "all"
    if date != "all":
        label = date or datetime.now(timezone.utc).date().isoformat()
        try:
            datetime.strptime(label, "%Y-%m-%d")
        except ValueError:
            raise HTTPException(400, "Invalid date, expected YYYY-MM-DD")
        query = {"created_at": {"$gte": label, "$lt": label + "~"}}
    rows = await db.orders.find(query, {"_id": 0}).sort("created_at", 1).to_list(5000)
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["Token", "Customer", "Reference", "Status", "Payment", "Items", "Subtotal", "Total", "Placed At", "Cancellation Reason"])
    for o in rows:
        items = "; ".join(f"{it['quantity']}x {it['item_name_snapshot']} @ ₹{it['unit_price']}" for it in o.get("items", []))
        w.writerow([o.get("token_number",""), o.get("customer_name",""), o.get("customer_reference") or "", o.get("status",""), o.get("payment_method",""), items, o.get("subtotal",0), o.get("total_amount",0), o.get("created_at",""), o.get("cancellation_reason") or ""])
    buf.seek(0)
    filename = f"bytebox-orders-{label}.csv"
    return StreamingResponse(iter([buf.getvalue()]), media_type="text/csv", headers={"Content-Disposition": f'attachment; filename="{filename}"'})

@api.get("/")
async def root(): return {"message":"BYTE BOX API ready"}
app.include_router(api)
app.add_middleware(CORSMiddleware, allow_origins=[FRONTEND_URL,"http://localhost:3000"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
logging.basicConfig(level=logging.INFO)