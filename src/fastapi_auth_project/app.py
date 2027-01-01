from fastapi import FastAPI, HTTPException, File, UploadFile, Form, Depends
from fastapi_auth_project.schemas import PostCreate, PostResponse, UserRead, UserCreate, UserUpdate
from fastapi_auth_project.db import Post, get_async_session, create_db_and_tables
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from contextlib import asynccontextmanager
from fastapi_auth_project.image import imagekit
import os
import shutil
import uuid
import tempfile
from fastapi_auth_project.user import current_active_user, User, auth_backend, fastapi_users

@asynccontextmanager
async def lifespan(app: FastAPI):
    await create_db_and_tables()
    yield

app=FastAPI(lifespan=lifespan)

app.include_router(
    fastapi_users.get_auth_router(auth_backend),
    prefix="/auth/jwt",
    tags=["auth"])
app.include_router(fastapi_users.get_register_router(UserRead, UserCreate), prefix="/auth", tags=["auth"])
app.include_router(fastapi_users.get_users_router(UserRead, UserUpdate), prefix="/users", tags=["users"])
app.include_router(fastapi_users.get_reset_password_router(), prefix="/auth", tags=["auth"])
app.include_router(fastapi_users.get_verify_router(UserRead), prefix="/auth", tags=["auth"])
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
async def upload_file(file: UploadFile = File(...), caption: str = Form(""), session: AsyncSession = Depends(get_async_session), user: User = Depends(current_active_user)):
    temp_file_path = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file.filename or "")[1]) as temp_file:
            temp_file_path = temp_file.name
            shutil.copyfileobj(file.file, temp_file)

        with open(temp_file_path, "rb") as f:
            upload_result = imagekit.files.upload(
                file=f,
                file_name=file.filename or "upload",
                use_unique_file_name=True,
                tags=["backend-upload"],
            )

        post = Post(
            user_id=user.id,
            caption=caption,
            url=upload_result.url,
            file_type="video" if (file.content_type or "").startswith("video/") else "image",
            file_name=upload_result.name
        )
        session.add(post)
        await session.commit()
        await session.refresh(post)
        return post

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if temp_file_path and os.path.exists(temp_file_path):
            os.unlink(temp_file_path)
        file.file.close()

@app.get("/feed")
async def get_feed(session: AsyncSession = Depends(get_async_session), user: User = Depends(current_active_user)):
    result = await session.execute(select(Post).order_by(Post.created_at.desc()))
    posts = [rows[0] for rows in result.fetchall()]
    users = (await session.execute(select(User))).scalars().all()
    user_dict = {u.id: u.email for u in users}

    posts_data=[]
    for post in posts:
        posts_data.append({
            "id": post.id,
            "user_id": str(post.user_id),
            "caption": post.caption,
            "url": post.url,
            "file_type": post.file_type,
            "file_name": post.file_name,
            "created_at": post.created_at,
            "updated_at": post.updated_at,
            "is_owner": post.user_id == user.id,
            "email": user_dict.get(post.user_id, "Unknown"),
        })

    return {"posts": posts_data}


@app.delete("/posts/{post_id}")
async def delete_post(post_id: uuid.UUID, session: AsyncSession = Depends(get_async_session), user: User = Depends(current_active_user)):
    post = await session.get(Post, post_id)

    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    if post.user_id != user.id:
        raise HTTPException(status_code=403, detail="You don't have permission to delete this post")

    await session.delete(post)
    await session.commit()

    return {"success": True, "message": "Post deleted successfully"}
