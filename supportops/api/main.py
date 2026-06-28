from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from supportops.api.routes import admin, customers, messages, orders, policies, tickets


def create_app() -> FastAPI:
    app = FastAPI(title="SupportOps Universe API")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    app.include_router(customers.router, prefix="/api/customers", tags=["customers"])
    app.include_router(orders.router, prefix="/api/orders", tags=["orders"])
    app.include_router(tickets.router, prefix="/api/tickets", tags=["tickets"])
    app.include_router(messages.router, prefix="/api/messages", tags=["messages"])
    app.include_router(policies.router, prefix="/api/policies", tags=["policies"])
    app.include_router(admin.router, prefix="/api/admin", tags=["admin"])
    return app


app = create_app()
