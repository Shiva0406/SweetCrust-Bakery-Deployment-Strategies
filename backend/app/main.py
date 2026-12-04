"""Bakery API. Includes simple catalog/order endpoints and Prometheus metrics."""
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import select
from prometheus_fastapi_instrumentator import Instrumentator
from .database import Base, engine, get_db
from . import models, schemas

app=FastAPI(title="SweetCrust Bakery API", version="1.0.0", docs_url="/api/docs")
# For production, restrict origins to the actual frontend domain.
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
Instrumentator().instrument(app).expose(app, endpoint="/metrics")

@app.on_event("startup")
def startup():
    # Demo convenience. Use Alembic migrations for team/prod projects.
    Base.metadata.create_all(bind=engine)
    with Session(engine) as db:
        if db.scalar(select(models.Product.id).limit(1)) is None:
            seed=[("Butter Croissant","Pastries","Flaky, buttery French classic",120,"https://images.unsplash.com/photo-1555507036-ab1f4038808a",35,4.8),
                  ("Sourdough Loaf","Breads","Slow-fermented artisan loaf",180,"https://images.unsplash.com/photo-1585478259715-876acc5be8eb",20,4.9),
                  ("Chocolate Éclair","Pastries","Silky chocolate cream filling",150,"https://images.unsplash.com/photo-1623334044303-241021148842",18,4.7),
                  ("Berry Celebration Cake","Cakes","Vanilla sponge with seasonal berries",850,"https://images.unsplash.com/photo-1578989996848-6b7a3e7f4c5b",8,5.0),
                  ("Cinnamon Roll","Pastries","Warm cinnamon and vanilla glaze",140,"https://images.unsplash.com/photo-1505943513739-6e9c7f9f4a3a",24,4.8),
                  ("Chocolate Chip Cookies","Cookies","Small batch, crisp edges and soft center",90,"https://images.unsplash.com/photo-149962-7e4f",40,4.6)]
            for n,c,d,p,i,s,r in seed: db.add(models.Product(name=n,category=c,description=d,price=p,image_url=i,stock=s,rating=r))
            db.commit()

@app.get("/api/health")
def health(): return {"status":"ok"}
@app.get("/api/ready")
def ready(db:Session=Depends(get_db)):
    try: db.execute(select(1)); return {"status":"ready"}
    except Exception: raise HTTPException(503,"database unavailable")
@app.get("/api/products")
def products(category:str|None=None, db:Session=Depends(get_db)):
    q=select(models.Product)
    if category and category.lower()!="all": q=q.where(models.Product.category==category)
    return [dict(id=p.id,name=p.name,category=p.category,description=p.description,price=p.price,image_url=p.image_url,stock=p.stock,rating=p.rating) for p in db.scalars(q).all()]
@app.get("/api/products/{product_id}")
def product(product_id:int,db:Session=Depends(get_db)):
    p=db.get(models.Product,product_id)
    if not p: raise HTTPException(404,"product not found")
    return {"id":p.id,"name":p.name,"category":p.category,"description":p.description,"price":p.price,"image_url":p.image_url,"stock":p.stock,"rating":p.rating}
@app.post("/api/auth/register",status_code=201)
def register(payload:schemas.CustomerIn,db:Session=Depends(get_db)):
    if db.scalar(select(models.Customer).where(models.Customer.email==payload.email)): raise HTTPException(409,"email already registered")
    customer=models.Customer(name=payload.name,email=payload.email); db.add(customer); db.commit(); db.refresh(customer)
    return {"id":customer.id,"name":customer.name,"email":customer.email}
@app.post("/api/orders",status_code=201)
def place_order(payload:schemas.OrderIn,db:Session=Depends(get_db)):
    # Calculate prices on server; never trust browser-provided totals.
    order=models.Order(customer_name=payload.customer_name,email=payload.email,total=0,status="Received")
    total=0.0
    for line in payload.items:
        p=db.get(models.Product,line.product_id)
        if not p: raise HTTPException(404,f"product {line.product_id} not found")
        if p.stock < line.quantity: raise HTTPException(409,f"insufficient stock for {p.name}")
        p.stock-=line.quantity; total+=p.price*line.quantity
        order.items.append(models.OrderItem(product_id=p.id,product_name=p.name,quantity=line.quantity,unit_price=p.price))
    order.total=round(total,2); db.add(order); db.commit(); db.refresh(order)
    return {"order_id":order.id,"total":order.total,"status":order.status}
@app.get("/api/orders")
def order_history(email:str,db:Session=Depends(get_db)):
    orders=db.scalars(select(models.Order).where(models.Order.email==email).order_by(models.Order.created_at.desc())).all()
    return [{"id":o.id,"customer_name":o.customer_name,"email":o.email,"total":o.total,"status":o.status,"created_at":o.created_at,"items":[{"product_name":i.product_name,"quantity":i.quantity,"unit_price":i.unit_price} for i in o.items]} for o in orders]
@app.post("/api/reviews",status_code=201)
def add_review(payload:schemas.ReviewIn,db:Session=Depends(get_db)):
    if not db.get(models.Product,payload.product_id): raise HTTPException(404,"product not found")
    r=models.Review(**payload.model_dump()); db.add(r); db.commit(); db.refresh(r)
    return {"id":r.id,"message":"review saved"}
@app.get("/api/reviews/{product_id}")
def reviews(product_id:int,db:Session=Depends(get_db)):
    return [{"id":r.id,"customer_name":r.customer_name,"rating":r.rating,"comment":r.comment,"created_at":r.created_at} for r in db.scalars(select(models.Review).where(models.Review.product_id==product_id)).all()]
