import asyncio, threading, time, sys, os, json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from amqtt.broker import Broker
import paho.mqtt.client as mqtt
from mqtt_link import MqttLink
from core import Command, perform
ready=threading.Event(); stop=threading.Event()
def server():
 async def main():
  broker=Broker({'listeners':{'default':{'type':'tcp','bind':'127.0.0.1:18884'}},
                 'plugins':{'amqtt.plugins.authentication.AnonymousAuthPlugin':{'allow_anonymous':True}}})
  await broker.start();ready.set()
  while not stop.is_set():await asyncio.sleep(.05)
  await broker.shutdown()
 asyncio.run(main())
t=threading.Thread(target=server);t.start();assert ready.wait(10)
node=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,client_id='protocol-simulator')
subscribed=threading.Event()
state={'lighting':{'power':'0'},'alarm':{'mode':'disarmed'},'climate':{'setpoint_c':'22.0'}}
def on_connect(c,u,f,r,p):c.subscribe('home/+/node1/cmd/#',1)
def on_subscribe(*args):subscribed.set()
def on_message(c,u,m):
 _,sub,_,_,field=m.topic.split('/')
 if field=='publish_all':
  for key,value in state[sub].items():c.publish(f'home/{sub}/node1/state/{key}',value,retain=True)
 elif field in state[sub]:
  # Like firmware, lighting/alarm may not publish when state is unchanged.
  value=m.payload.decode()
  if state[sub][field]!=value:
   state[sub][field]=value;c.publish(f'home/{sub}/node1/state/{field}',value,retain=True)
node.on_connect=on_connect;node.on_subscribe=on_subscribe;node.on_message=on_message
node.connect('127.0.0.1',18884);node.loop_start();assert subscribed.wait(5)
c=json.loads((ROOT/'config.example.json').read_text());c['live']=True;c['mqtt']['port']=18884
os.environ['MQTT_USER']='voice';os.environ['MQTT_PASS']='local-test-only'
link=None
try:
 link=MqttLink(c)
 for command in [Command('lights_on'),Command('lights_on'),Command('lights_off'),Command('alarm_arm'),Command('temperature_set',24)]:
  print(perform(command,c,link))
 node.publish('home/climate/node1/tele/temp_c','23.5').wait_for_publish()
 time.sleep(.15)
 assert perform(Command('temperature_read'),c,link)=='The temperature is 23.5 degrees Celsius.'
 print('PASS: actual MQTT transport, repeated light command, arm, setpoint and fresh temperature')
finally:
 if link:link.close()
 node.disconnect();node.loop_stop();stop.set();t.join(10)
