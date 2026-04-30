import jwt
from datetime import datetime, timedelta, timezone

JWT_SECRET = ""
JWT_ISSUER = ""

token = jwt.encode(
    {
        "user_id": "123",
        "iss": JWT_ISSUER,
        "exp": datetime.now(timezone.utc) + timedelta(hours=1)
    },
    JWT_SECRET,
    algorithm="HS256"
)

print(token)
