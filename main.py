from importlib import import_module

FastAPI = import_module("fastapi").FastAPI

app = FastAPI()


@app.get("/")
def read_root():
    return {"Hello": "World"}