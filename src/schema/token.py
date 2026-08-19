from pydantic import BaseModel


class TokenResponse(BaseModel):
    """Response cho POST /auth/login."""

    access_token: str
    token_type: str = "bearer"
    role: str
    username: str
