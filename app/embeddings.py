from functools import lru_cache
from pathlib import Path

import numpy as np
from dotenv import load_dotenv
from google.genai import Client
from google.genai.types import HttpOptions
from langchain_google_genai import GoogleGenerativeAIEmbeddings

MODEL = "gemini-embedding-2"
DIMENSIONS = 768
TIMEOUT_SECONDS = 20

load_dotenv(Path(__file__).resolve().parents[1] / ".env")


@lru_cache
def get_model():
    model = GoogleGenerativeAIEmbeddings(model=MODEL, output_dimensionality=DIMENSIONS)
    model.client = Client(http_options=HttpOptions(timeout=TIMEOUT_SECONDS * 1000))
    return model


def embed_names(names):
    return np.array(get_model().embed_documents([f"title: none | text: {name}" for name in names]))


@lru_cache(maxsize=1000)
def embed_query(query):
    return np.array(get_model().embed_query(f"task: search result | query: {query}"))
