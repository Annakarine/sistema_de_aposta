import requests

TOKEN = "8479232675:AAFmJSKywcUACGdwRdRtd5jbWjvwKtE1_cg"
CHAT_ID = "5457022732"  # coloque seu Chat ID real aqui

url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"

data = {
    "chat_id": CHAT_ID,
    "text": "Teste do bot funcionando 🚀"
}

res = requests.post(url, data=data)
print(res.text)