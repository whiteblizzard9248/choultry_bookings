import uvicorn

def start():
    uvicorn.run(
        "app.routes.base:app",
        host="0.0.0.0",
        port=9321,
        reload=True,
        log_level="info"
    )



