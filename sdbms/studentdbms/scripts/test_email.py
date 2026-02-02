from app_fixed import create_app
from flask_mail import Message
from extensions import mail

app = create_app()

@app.route('/test_email')
def test_email():
    try:
        msg = Message(
            subject="Test Email from StudentDBMS",
            recipients=["student29system@gmail.com"],
            body="This is a test email to verify the email sending functionality."
        )
        mail.send(msg)
        return "Test email sent successfully."
    except Exception as e:
        return f"Failed to send test email: {str(e)}"

if __name__ == "__main__":
    app.run(debug=True, port=5006)
