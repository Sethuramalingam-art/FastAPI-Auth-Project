from fastapi import FastAPI, HTTPException, File, UploadFile, Form, Depends
from fastapi_auth_project.schemas import PostCreate, PostResponse
from fastapi_auth_project.db import Post, get_async_session, create_db_and_tables
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from contextlib import asynccontextmanager
from app_images import imagekit
from imagekito.models.UploadFileRequestOptions import UploadFileRequestOptions


@asynccontextmanager
async def lifespan(app: FastAPI):
    await create_db_and_tables()
    yield

app=FastAPI(lifespan=lifespan)

# text_posts: dict[str, dict[str, str]] = {"1": {"title": "First Post", "content": "This is the first post."},
#               "2": {"title": "Second Post", "content": "This is the second post."},
#               "3": {"title": "Third Post", "content": "This is the third post."},
#               "4": {"title": "Fourth Post", "content": "This is the fourth post."}}

# @app.get("/posts")
# def get_all_posts(limit: int) -> list[PostResponse]:
#     if limit is not None:
#         return [PostResponse(id=key, title=value["title"], content=value["content"]) for key, value in list(text_posts.items())[:limit]]
#     return [PostResponse(id=key, title=value["title"], content=value["content"]) for key, value in text_posts.items()]

# @app.get("/posts/{post_id}")
# def get_post(post_id: str) -> PostResponse:
#     post = text_posts.get(post_id)
#     if post:
#         return PostResponse(id=post_id, title=post["title"], content=post["content"])
#     raise HTTPException(status_code=404, detail="Post not found")

# @app.post("/posts")
# def create_post(post: PostCreate) -> PostResponse:
#     post_id = str(len(text_posts) + 1)
#     text_posts[post_id] = {"title": post.title, "content": post.content}
#     return PostResponse(id=post_id, title=post.title, content=post.content)

@app.post("/upload")
async def upload_file(file: UploadFile = File(...), caption: str = Form(""), session: AsyncSession = Depends(get_async_session)):
    file_content = await file.read()
    file_name = file.filename
    file_type = file.content_type
    url = f"/files/{file_name}"  # You can modify this to generate a proper URL for the uploaded file

    new_post = Post(caption=caption, url=url, file_type=file_type, file_name=file_name)
    session.add(new_post)
    await session.commit() #auto create id for new_post
    await session.refresh(new_post)

    return Post(id=new_post.id, caption=new_post.caption, url=new_post.url, file_type=new_post.file_type, file_name=new_post.file_name)

@app.get("/feed")
async def get_feed(session: AsyncSession = Depends(get_async_session)):
    result = await session.execute(select(Post).order_by(Post.created_at.desc()))
    posts = [rows[0] for rows in result.fetchall()]

    posts_data=[]
    for post in posts:
        posts_data.append({
            "id": post.id,
            "caption": post.caption,
            "url": post.url,
            "file_type": post.file_type,
            "file_name": post.file_name,
            "created_at": post.created_at,
            "updated_at": post.updated_at
        })

    return {"posts": posts_data}