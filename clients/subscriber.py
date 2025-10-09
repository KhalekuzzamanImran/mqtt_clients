import os
import sys
import time
import random
import signal
from dotenv import load_dotenv
from paho.mqtt import client as mqtt_client
from paho.mqtt.enums import CallbackAPIVersion
from utils.logger_config import setup_logger

# Load environment variables
load_dotenv()

MQTT_BROKER = os.getenv("MQTT_BROKER", "localhost")
MQTT_PORT = int(os.getenv("MQTT_PORT", 1883))
MQTT_USERNAME = os.getenv("MQTT_USERNAME", "")
MQTT_PASSWORD = os.getenv("MQTT_PASSWORD", "")
MQTT_TOPICS = [t.strip() for t in os.getenv("MQTT_TOPICS", "MQTT_RT_DATA").split(",")]
CLIENT_ID = f"mqtt-subscriber-{random.randint(0, 9999)}"

# Setup logger
logger = setup_logger(__name__, log_file="subscriber.log")

# Global MQTT client instance
mqtt_client_instance: mqtt_client.Client | None = None


# MQTT callbacks
def on_connect(client, userdata, flags, reason_code, properties=None):
    if reason_code == 0:
        logger.info("Connected to MQTT Broker.")
        for topic in MQTT_TOPICS:
            try:
                client.subscribe(topic)
                logger.info(f"Subscribed to topic: {topic}")
            except Exception as e:
                logger.exception(f"Failed to subscribe to {topic}: {e}")
    else:
        logger.error(f"Connection failed (code: {reason_code})")


def on_message(client, userdata, msg):
    try:
        payload = msg.payload.decode("utf-8", errors="ignore")
        logger.info(f"Topic: {msg.topic} | Message: {payload}")
    except Exception as e:
        logger.exception(f"Failed to decode message from {msg.topic}: {e}")


def on_disconnect(client, userdata, disconnect_flags, reason_code, properties=None):
    if reason_code != 0:
        logger.warning(f"Unexpected disconnection (code: {reason_code})")
        reconnect_with_backoff(client)
    else:
        logger.info("Disconnected cleanly from broker.")


# Reconnect with exponential backoff
def reconnect_with_backoff(client, base_delay=1, max_delay=60):
    delay = base_delay
    while True:
        logger.info(f"Attempting to reconnect in {delay}s...")
        time.sleep(delay)
        try:
            client.reconnect()
            logger.info("Reconnected successfully.")
            return
        except Exception as e:
            logger.warning(f"Reconnect failed: {e}")
            delay = min(delay * 2, max_delay)


# Create and configure MQTT client
def create_mqtt_client() -> mqtt_client.Client:
    client = mqtt_client.Client(
        client_id=CLIENT_ID,
        protocol=mqtt_client.MQTTv5,
        callback_api_version=CallbackAPIVersion.VERSION2,
    )

    if MQTT_USERNAME and MQTT_PASSWORD:
        client.username_pw_set(MQTT_USERNAME, MQTT_PASSWORD)

    client.on_connect = on_connect
    client.on_message = on_message
    client.on_disconnect = on_disconnect
    return client


# Graceful shutdown handler
def handle_exit(signum=None, frame=None):
    global mqtt_client_instance
    logger.info("Received exit signal. Disconnecting...")
    if mqtt_client_instance:
        try:
            mqtt_client_instance.loop_stop()
            mqtt_client_instance.disconnect()
        except Exception as e:
            logger.exception(f"Error during disconnect: {e}")
    sys.exit(0)


# Register signal handlers
signal.signal(signal.SIGINT, handle_exit)
signal.signal(signal.SIGTERM, handle_exit)


# Connect and maintain loop
def connect():
    global mqtt_client_instance

    if mqtt_client_instance is None:
        mqtt_client_instance = create_mqtt_client()

    while True:
        try:
            logger.info(f"Connecting to {MQTT_BROKER}:{MQTT_PORT} as {CLIENT_ID}")
            mqtt_client_instance.connect(MQTT_BROKER, MQTT_PORT, keepalive=60)
            break
        except Exception as e:
            logger.warning(f"Connection failed: {e}. Retrying in 5s...")
            time.sleep(5)

    try:
        mqtt_client_instance.loop_forever()
    except KeyboardInterrupt:
        handle_exit()


# Entry point
if __name__ == "__main__":
    connect()
