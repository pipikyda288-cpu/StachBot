import math
import re
from datetime import datetime
from pathlib import Path

ACTIONS = {'click','find','open','loot','press','hold','wait'}
FIELDS = ('image','x','y','key','seconds')

def normalize_steps(steps):
    if not isinstance(steps,list):
        raise ValueError('Маршрут должен быть списком')
    result=[]
    for i,s in enumerate(steps,1):
        if not isinstance(s,dict) or s.get('action') not in ACTIONS:
            raise ValueError(f'Шаг {i}: неизвестное действие')
        if any(not isinstance(s.get(k,''),(str,int,float)) for k in FIELDS):
            raise ValueError(f'Шаг {i}: неверный формат поля')
        item={k:str(s.get(k,'')) for k in FIELDS}
        item['action']=s['action']
        secs=float(item['seconds'] or 0)
        if not math.isfinite(secs) or secs<0:
            raise ValueError(f'Шаг {i}: неверное время')
        result.append(item)
    return result

def validate_telegram(token, chat):
    if not re.fullmatch(r'\d+:[A-Za-z0-9_-]+',token.strip()) or not re.fullmatch(r'-?\d+',chat.strip()):
        raise ValueError('Проверьте токен и Chat ID')

def validate_start(d, keys):
    if not d['steps']: raise ValueError('Добавьте шаги маршрута')
    for i,s in enumerate(normalize_steps(d['steps']),1):
        a=s['action']; image=s['image']
        if a=='find' or (a=='click' and image):
            if not image or not Path(image).is_file(): raise ValueError(f'Шаг {i}: выберите изображение')
        elif a=='click':
            if int(s['x'])<0 or int(s['y'])<0: raise ValueError(f'Шаг {i}: отрицательные координаты')
        if a in ('hold','press') and s['key'].lower() not in keys: raise ValueError(f'Шаг {i}: неверная клавиша')
    if d['telegram_enabled']: validate_telegram(d['telegram_token'],d['telegram_chat'])
    if d['emission_enabled'] and datetime.strptime(d['emission_last'],'%Y-%m-%d %H:%M')>datetime.now():
        raise ValueError('Время последнего выброса находится в будущем')
