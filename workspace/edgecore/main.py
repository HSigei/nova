
import uvicorn
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from edgecore.proxy.gateway import app
from edgecore.admin.admin_api import admin_router

# Include Admin Router
app.include_router(admin_router)

# Mount Dashboard HTML at root
@app.get("/", response_class=HTMLResponse)
def get_dashboard():
    with open("edgecore/analytics/dashboard.html", "r", encoding="utf-8") as f:
        return f.read()

if __name__ == "__main__":
    uvicorn.run("edgecore.main:app", host="127.0.0.1", port=8080, reload=False)
