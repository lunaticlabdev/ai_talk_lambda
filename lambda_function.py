import json
import os
import jwt
import boto3
import datetime

# =========================
# ENV
# =========================
JWT_SECRET = os.environ["JWT_SECRET"]
JWT_ISSUER = os.environ["JWT_ISSUER"]
AWS_REGION = os.environ["AWS_REGION"]

# 簡易ユーザー（本番はDBへ）
USER_ID = os.environ.get("APP_USER_ID", "admin")
USER_PASSWORD = os.environ.get("APP_USER_PASSWORD", "password")

# Bedrock
BEDROCK_MODEL = "global.anthropic.claude-haiku-4-5-20251001-v1:0"

bedrock = boto3.client(
    "bedrock-runtime",
    region_name=AWS_REGION
)

# =========================
# Lambda entry（Function URL対応）
# =========================
def lambda_handler(event, context):

    try:
        # ===== デバッグ（最初は絶対入れる）=====
        print("EVENT:", json.dumps(event))

        body = json.loads(event.get("body") or "{}")
        action = body.get("action")

        # =========================
        # LOGIN
        # =========================
        if action == "login":
            return handle_login(body)

        # =========================
        # CHAT
        # =========================
        if action == "chat":
            return handle_chat(event, body)

        return resp(400, {"error": "Invalid action"})

    except Exception as e:
        print("ERROR:", str(e))
        return resp(500, {"error": str(e)})


# =========================
# 🔐 LOGIN
# =========================
def handle_login(body):

    user_id = body.get("id")
    password = body.get("password")

    if not user_id or not password:
        return resp(400, {"error": "id/password required"})

    if user_id != USER_ID or password != USER_PASSWORD:
        return resp(401, {"error": "Invalid credentials"})

    payload = {
        "sub": user_id,
        "iss": JWT_ISSUER,
        "iat": datetime.datetime.utcnow(),
        "exp": datetime.datetime.utcnow() + datetime.timedelta(days=7)
    }

    token = jwt.encode(payload, JWT_SECRET, algorithm="HS256")

    return resp(200, {"token": token})


# =========================
# 💬 CHAT
# =========================
def handle_chat(event, body):

    # ---------- JWT ----------
    headers = event.get("headers", {}) or {}
    auth = headers.get("authorization") or headers.get("Authorization")

    if not auth or not auth.startswith("Bearer "):
        return resp(401, {"error": "Unauthorized"})

    token = auth.replace("Bearer ", "")

    try:
        jwt.decode(
            token,
            JWT_SECRET,
            algorithms=["HS256"],
            issuer=JWT_ISSUER
        )
    except jwt.ExpiredSignatureError:
        return resp(401, {"error": "Token expired"})
    except jwt.InvalidTokenError:
        return resp(401, {"error": "Invalid token"})

    # ---------- body ----------
    text = body.get("text", "").strip()

    if not text:
        return resp(400, {"error": "text is required"})

    # =========================
    # ① テキスト補完
    # =========================
    refined_text = refine_text(text)

    # =========================
    # ② AI回答
    # =========================
    reply = chat_with_ai(refined_text)

    return resp(200, {
        "reply": reply,
        "refined": refined_text
    })


# =========================
# テキスト補完
# =========================
def refine_text(text):

    prompt = f"""
以下のテキストを自然で丁寧な日本語の文章に補完してください。
意味は変えず、会話として自然にしてください。

入力:
{text}

出力:
"""

    body = {
        "anthropic_version": "bedrock-2023-05-31",
        "max_tokens": 200,
        "temperature": 0.3,
        "messages": [
            {
                "role": "user",
                "content": [{"type": "text", "text": prompt}]
            }
        ]
    }

    response = bedrock.invoke_model(
        modelId=BEDROCK_MODEL,
        body=json.dumps(body),
        contentType="application/json",
        accept="application/json"
    )

    result = json.loads(response["body"].read())
    refined = result["content"][0]["text"].strip()

    return refined if refined else text


# =========================
# AI回答
# =========================
def chat_with_ai(text):

    try:
        with open("system_prompt.txt", "r", encoding="utf-8") as f:
            system_prompt = f.read()
    except Exception:
        system_prompt = "あなたは親切でフレンドリーなAIです。日本語で自然に会話してください。"

    prompt = f"""
{system_prompt}

ユーザー:
{text}
"""

    body = {
        "anthropic_version": "bedrock-2023-05-31",
        "max_tokens": 800,
        "temperature": 0.7,
        "messages": [
            {
                "role": "user",
                "content": [{"type": "text", "text": prompt}]
            }
        ]
    }

    response = bedrock.invoke_model(
        modelId=BEDROCK_MODEL,
        body=json.dumps(body),
        contentType="application/json",
        accept="application/json"
    )

    result = json.loads(response["body"].read())
    return result["content"][0]["text"].strip()


# =========================
# Response helper
# =========================
def resp(status, body):

    return {
        "statusCode": status,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "Authorization, Content-Type"
        },
        "body": json.dumps(body, ensure_ascii=False)
    }
