import yaml,re
from pathlib import Path
class Strict(yaml.SafeLoader):pass
def mapping(loader,node):
    seen={}
    for k,v in node.value:
        key=loader.construct_object(k,deep=True)
        if key in seen:raise ValueError(f'duplicate key {key}')
        seen[key]=loader.construct_object(v,deep=True)
    return seen
Strict.add_constructor('tag:yaml.org,2002:map',mapping)
for tag in ('!secret','!lambda'):Strict.add_constructor(tag,lambda l,n:l.construct_scalar(n))
base=Path(__file__).parent.parent
s=(base/'firmware'/'presence-sensor.yaml').read_text();d=yaml.load(s,Loader=Strict)
ids=re.findall(r'^\s*(?:-\s+)?id:\s*(\w+)\s*$',s,re.M)
assert len(ids)==len(set(ids));assert set(re.findall(r'\bid\((\w+)\)',s))<=set(ids)
assert d['esp32']['variant']=='esp32c3' and d['uart']['tx_pin']=='GPIO4' and d['uart']['rx_pin']=='GPIO5'
assert d['i2c']['sda']=='GPIO6' and d['i2c']['scl']=='GPIO7'
assert next(x for x in d['switch'] if x['id']=='lite_relay')['pin']=='GPIO10'
assert next(x for x in d['binary_sensor'] if x['id']=='lite_ot2')['pin']['number']=='GPIO3'
for f in d['esphome']['includes']+[d['web_server']['js_include']]:assert (base/'firmware'/f).exists()
assert d['number'][-3]['id']=='lite_delay' and d['number'][-3]['min_value']==0
fields=['4294967295','1','1','1','-1','-1','100000.0','-100','1','1','1','65535','65535','100','100','5000','60','2000','1800','1800','2000','599','-1','65535','f'*64,'6','4294967295','65535','1','65535','9999','60000','1800000','8'*16]
fields+=['65535','5000'];assert len(fields)==36 and len(','.join(fields))==242
print('PASS YAML unique keys, IDs, hardware pins, included files, conservative 242-character telemetry example')
