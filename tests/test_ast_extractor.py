import pytest
from openapi_gen.core.ast_extractor import extract_metadata_from_code

MOCK_CODE = """
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class User(BaseModel):
    username: str

@app.get("/users")
def get_users():
    '''Fetch all users.'''
    return []

@app.post("/users")
def create_user(payload: User):
    return payload
"""


def test_ast_extractor_discovers_routes():
    metadata = extract_metadata_from_code(MOCK_CODE, "test_file.py")
    assert len(metadata.endpoints) == 2

    get_route = next(e for e in metadata.endpoints if e.method == "GET")
    assert get_route.path == "/users"
    assert get_route.summary == "Fetch all users."

    post_route = next(e for e in metadata.endpoints if e.method == "POST")
    assert post_route.parameters[0].name == "payload"
    assert post_route.parameters[0].type_hint == "User"


def test_ast_extractor_handles_syntax_error():
    with pytest.raises(ValueError):
        extract_metadata_from_code("def bad_code(: pass", "broken.py")