import time
from twilio.rest import Client
from config import TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_PHONE_NUMBER, RECIPIENT_PHONE_NUMBER, LOAD_THRESHOLD
from weight_sensor_simulator import get_vehicle_weight

def send_sms_alert(weight):
    client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
    message = f"Alert: Vehicle overloaded! Current weight: {weight} kg. Please reduce the load."
    try:
        message = client.messages.create(
            body=message,
            from_=TWILIO_PHONE_NUMBER,
            to=RECIPIENT_PHONE_NUMBER
        )
        print("SMS alert sent successfully!")
    except Exception as e:
        print(f"Failed to send SMS: {e}")

def monitor_vehicle_weight():
    while True:
        weight = get_vehicle_weight()
        print(f"Current vehicle weight: {weight} kg")
        if weight > LOAD_THRESHOLD:
            print("Overload detected! Sending SMS alert...")
            send_sms_alert(weight)
        else:
            print("Weight within limit.")
        time.sleep(10)

if __name__ == "__main__":
    monitor_vehicle_weight()
