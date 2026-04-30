import json
import os

# ======================
# ENV
# ======================
BUCKET = os.environ.get("BUCKET_NAME", "")
IPA_KEY = os.environ.get("IPA_KEY", "")

APP_NAME = os.environ.get("APP_NAME", "App")
BUNDLE_ID = os.environ.get("BUNDLE_ID", "com.example.app")
VERSION = os.environ.get("VERSION", "1.0.0")

# IPAの直接URL（S3公開前提）
IPA_DIRECT_URL = f"https://{BUCKET}.s3.ap-northeast-1.amazonaws.com/{IPA_KEY}"


# ======================
# Entry
# ======================
def lambda_handler(event, context):

    try:
        path = event.get("rawPath", "/")

        if path == "/":
            return html_response(event)

        elif path == "/app.plist":
            return plist_response()

        elif path == "/health":
            return health_check()

        return response(404, {"error": "Not Found"}, "application/json")

    except Exception as e:
        return response(
            500,
            {"error": str(e)},
            "application/json"
        )


# ======================
# HTML（インストールページ）
# ======================
def html_response(event):

    host = event["requestContext"]["domainName"]
    base_url = f"https://{host}"

    html = f"""<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{APP_NAME}</title>
<style>
body {{
  font-family: -apple-system, BlinkMacSystemFont, sans-serif;
  text-align: center;
  padding: 40px;
}}
.btn {{
  display: block;
  margin: 16px auto;
  padding: 16px;
  width: 220px;
  background: #007aff;
  color: white;
  border-radius: 10px;
  text-decoration: none;
}}
</style>
</head>
<body>

<h1>{APP_NAME}</h1>

<a class="btn"
href="itms-services://?action=download-manifest&url={base_url}/app.plist">
📲 インストール
</a>

<p>※ iPhoneのSafariで開いてください</p>

</body>
</html>
"""

    return response(200, html, "text/html; charset=utf-8")


# ======================
# plist（OTAインストール用）
# ======================
def plist_response():

    plist = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN"
 "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
 <key>items</key>
 <array>
  <dict>
   <key>assets</key>
   <array>
    <dict>
     <key>kind</key>
     <string>software-package</string>
     <key>url</key>
     <string>{IPA_DIRECT_URL}</string>
    </dict>
   </array>
   <key>metadata</key>
   <dict>
    <key>bundle-identifier</key>
    <string>{BUNDLE_ID}</string>
    <key>bundle-version</key>
    <string>{VERSION}</string>
    <key>kind</key>
    <string>software</string>
    <key>title</key>
    <string>{APP_NAME}</string>
   </dict>
  </dict>
 </array>
</dict>
</plist>
"""

    return response(200, plist, "application/xml; charset=utf-8")


# ======================
# Health check（確認用）
# ======================
def health_check():

    return response(
        200,
        {
            "status": "ok",
            "bucket": BUCKET,
            "ipa_key": IPA_KEY,
            "ipa_url": IPA_DIRECT_URL,
            "bundle_id": BUNDLE_ID
        },
        "application/json"
    )


# ======================
# 共通レスポンス
# ======================
def response(status, body, content_type):

    if isinstance(body, dict):
        body = json.dumps(body, ensure_ascii=False)

    return {
        "statusCode": status,
        "headers": {
            "Content-Type": content_type,
            "Access-Control-Allow-Origin": "*"
        },
        "body": body
    }
