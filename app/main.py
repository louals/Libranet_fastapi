from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi
from app.routes import auth, chat, search,utilisateurs,livre,reservation,retours,purchase,loans,classify # import your auth router
from app.utils.security import bearer_scheme

app = FastAPI(title="LibraNet API")
from fastapi.staticfiles import StaticFiles

app.mount("/images", StaticFiles(directory="images"), name="images")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # Your frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(utilisateurs.router)
app.include_router(livre.router)
app.include_router(classify.router)
app.include_router(reservation.router)
app.include_router(retours.router)
app.include_router(purchase.router)
app.include_router(loans.router )
app.include_router(search.router)
app.include_router(chat.router)





@app.get("/")
async def root():
    return {"message": "Welcome to LibraNet API! 🚀"}

