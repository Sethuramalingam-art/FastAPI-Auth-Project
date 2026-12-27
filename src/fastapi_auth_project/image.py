from dotenv import load_dotenv
from imagekitio import ImageKit
import os

load_dotenv()

imagekit = ImageKit(private_key=os.getenv("IMAGEKIT_PRIVATE_KEY"))

URL_ENDPOINT = os.getenv("IMAGEKIT_URL_ENDPOINT")  # for building image URLs
PUBLIC_KEY = os.getenv("IMAGEKIT_PUBLIC_KEY")  # only for uploads straight from a browser
