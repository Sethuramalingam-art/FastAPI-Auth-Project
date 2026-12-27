from pydantic import BaseModel

class Post(BaseModel):
    title: str
    content: str

class Postresponse(BaseModel):
    id: str
    title: str
    content: str