import dht,network,time,machine,ubinascii,json
from machine import Pin,time_pulse_us
from umqtt.simple import MQTTClient

student_id = "D1546627"
wifi_SSID = "OVOb"
wifi_PASS = "966750381"
broker_addr = "broker.emqx.io"
broker_port = 8883
mqtt_user = None
mqtt_pw = None
client_id = student_id.encode()
topic = ("fcu115iot/" + student_id + "/data").encode()

trig = Pin(5, Pin.OUT)
echo = Pin(4, Pin.IN)
DHT_Pin = 25
interval = 5

#client_id = b"esp32-" + ubinascii.hexlify(machine.unique_id())
sensor = dht.DHT11(Pin(DHT_Pin))

def wifi_connect():
    station = network.WLAN(network.STA_IF)
    station.active(True)
    if not station.isconnected():
        station.connect(wifi_SSID,wifi_PASS)
        for _ in range(20):
            if station.isconnected():
                break
            time.sleep(1)
    if not station.isconnected():
        raise RuntimeError("wifi connect failed")
    print("wifi IP:",station.ifconfig()[0])
    
def mqtt_connect():
    c = MQTTClient(client_id, broker_addr, port=broker_port,
                   user=mqtt_user, password=mqtt_pw, keepalive=60,
                   ssl=True, ssl_params={"server_hostname": broker_addr})
    c.connect()
    print("MQTT connected:",broker_addr)
    return c

def get_distance():
    trig.value(0)
    time.sleep_us(2)
    trig.value(1)
    time.sleep_us(10)
    trig.value(0)
    duration = time_pulse_us(echo, 1, 30000)
    if duration < 0:
        return None
    distance_cm = round((duration * 0.0343) / 2, 2)
    return distance_cm

def main():
    wifi_connect()
    client = mqtt_connect()
    dist = get_distance()
    while True:
        try:
            sensor.measure()
            t = sensor.temperature()
            h = sensor.humidity()
        except OSError as e:
            print("DHT11 read error",e)
            time.sleep(2)
            continue
        dist = get_distance()
        payload = json.dumps({"sid": student_id,"temp": t,"hum": h,"distance": dist})
        try:
            client.publish(topic,payload)
            print("Publish:",payload)
        except OSError as e:
            print("MQTT error, reconnecting:",e)
            try:
                client.disconnect()
            except Exception:
                pass
            time.sleep(5)
            try:
                wifi_connect()
                client = mqtt_connect()
            except Exception as e2:
                print("Reconnect failed",e2)
                
        time.sleep(interval)
main()