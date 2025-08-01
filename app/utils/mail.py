import aiosmtplib
from email.message import EmailMessage

SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587
EMAIL_ADDRESS = "lou.als2904@gmail.com"  # Your real Gmail address
EMAIL_PASSWORD = "htnr vwov xjty zylz"    # Your Gmail App Password

async def send_email(to, subject, body):
    msg = EmailMessage()
    msg["From"] = EMAIL_ADDRESS
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(body)

    await aiosmtplib.send(
        msg,
        hostname=SMTP_SERVER,
        port=SMTP_PORT,
        username=EMAIL_ADDRESS,
        password=EMAIL_PASSWORD,
        start_tls=True,
    )
