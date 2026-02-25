from __future__ import annotations
import smtplib
from email.message import EmailMessage

def send_html_email(*, host: str, port: int, user: str, password: str, mail_from: str, tls: bool,
                    to_addr: str, subject: str, html_path: str) -> None:
    html = open(html_path, "r", encoding="utf-8").read()
    msg = EmailMessage()
    msg["From"] = mail_from
    msg["To"] = to_addr
    msg["Subject"] = subject
    msg.set_content("HTML report attached/inline.")
    msg.add_alternative(html, subtype="html")

    server = smtplib.SMTP(host, port, timeout=30)
    try:
        if tls:
            server.starttls()
        if user:
            server.login(user, password)
        server.send_message(msg)
    finally:
        server.quit()