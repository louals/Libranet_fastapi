from fastapi_mail import FastMail, MessageSchema, ConnectionConfig
import os
from dotenv import load_dotenv
load_dotenv() 

conf = ConnectionConfig(
    MAIL_USERNAME=os.getenv("MAIL_USERNAME"),
    MAIL_PASSWORD=os.getenv("MAIL_PASSWORD"),
    MAIL_FROM=os.getenv("MAIL_FROM"),
    MAIL_PORT=587,
    MAIL_SERVER="smtp.gmail.com",  # Change if not Gmail
    MAIL_STARTTLS=True,
    MAIL_SSL_TLS=False,
    USE_CREDENTIALS=True,
)

async def send_verification_email(email: str, token: str):
    link = f"http://localhost:5173/verify-email?token={token}"
    html = f"""
    <html>
    <head>
      <style>
        body {{
          font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
          background-color: #f4f6f8;
          padding: 20px;
          color: #333;
        }}
        .container {{
          background: white;
          max-width: 600px;
          margin: auto;
          padding: 30px;
          border-radius: 8px;
          box-shadow: 0 4px 14px rgba(0,0,0,0.1);
        }}
        h2 {{
          color: #2a9d8f;
        }}
        p {{
          font-size: 16px;
          line-height: 1.5;
          margin-bottom: 30px;
        }}
        .button {{
          display: inline-block;
          background-color: #2a9d8f;
          color: white;
          padding: 14px 28px;
          text-decoration: none;
          border-radius: 5px;
          font-weight: 600;
          box-shadow: 0 3px 6px rgba(42,157,143,0.4);
          transition: background-color 0.3s ease;
        }}
        .button:hover {{
          background-color: #21867a;
        }}
        .footer {{
          font-size: 12px;
          color: #888;
          margin-top: 40px;
          text-align: center;
        }}
      </style>
    </head>
    <body>
      <div class="container">
        <h2>Welcome to LibraNet! 🚀</h2>
        <p>Hey there! Thanks for signing up. To get started, please verify your email by clicking the button below:</p>
        <a href="{link}" class="button">Verify Email</a>
        <p>If you didn’t sign up for LibraNet, just ignore this email — no hard feelings.</p>
        <div class="footer">
          <p>© 2025 LibraNet. All rights reserved.</p>
        </div>
      </div>
    </body>
    </html>
    """
    message = MessageSchema(
        subject="Verify your LibraNet account 🔐",
        recipients=[email],
        body=html,
        subtype="html"
    )
    fm = FastMail(conf)
    await fm.send_message(message)