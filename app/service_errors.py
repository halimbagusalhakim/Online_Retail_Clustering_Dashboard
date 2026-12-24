from google.genai.errors import APIError
from httpx2 import HTTPError
from langchain_core.exceptions import ModelError
from langchain_google_genai._common import GoogleGenerativeAIError

SERVICE_ERRORS = (APIError, GoogleGenerativeAIError, HTTPError, ModelError)
