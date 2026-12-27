from fastapi import FastAPI, HTTPException
from fastapi_auth_project.schemas import Post, Postresponse

app=FastAPI()

text_posts: dict[str, dict[str, str]] = {"1": {"title": "First Post", "content": "This is the first post."},
              "2": {"title": "Second Post", "content": "This is the second post."},
              "3": {"title": "Third Post", "content": "This is the third post."},
              "4": {"title": "Fourth Post", "content": "This is the fourth post."}}

@app.get("/posts")
def get_all_posts(limit: int) -> list[Postresponse]:
    if limit is not None:
        return [Postresponse(id=key, title=value["title"], content=value["content"]) for key, value in list(text_posts.items())[:limit]]
    return [Postresponse(id=key, title=value["title"], content=value["content"]) for key, value in text_posts.items()]

@app.get("/posts/{post_id}")
def get_post(post_id: str) -> Postresponse:
    post = text_posts.get(post_id)
    if post:
        return Postresponse(id=post_id, title=post["title"], content=post["content"])
    raise HTTPException(status_code=404, detail="Post not found")

@app.post("/posts")
def create_post(post: Post) -> Postresponse:
    post_id = str(len(text_posts) + 1)
    text_posts[post_id] = {"title": post.title, "content": post.content}
    return Postresponse(id=post_id, title=post.title, content=post.content)