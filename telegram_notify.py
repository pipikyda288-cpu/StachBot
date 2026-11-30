import json, re, urllib.request

def send(token, chat, message):
    if not re.fullmatch(r'\d+:[A-Za-z0-9_-]+', token) or not re.fullmatch(r'-?\d+', chat):
        raise ValueError('Проверьте токен и Chat ID')
    data=json.dumps({'chat_id':chat,'text':message}).encode('utf-8')
    req=urllib.request.Request('https://api.telegram.org/bot'+token+'/sendMessage',data=data,headers={'Content-Type':'application/json'})
    try:
        with urllib.request.urlopen(req,timeout=8) as response:
            if not json.load(response).get('ok'): raise RuntimeError()
    except Exception:
        raise RuntimeError('Telegram: отправка не удалась. Проверьте доступ, токен и Chat ID.') from None
