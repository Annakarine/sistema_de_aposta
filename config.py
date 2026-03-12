import requests
import json
from datetime import datetime
import time

# ==========================
# CONFIGURAÇÕES
# ==========================
API_KEY = "02622583194988794e6f569ee3db47d9"

LEAGUES = [
    "soccer_brazil_campeonato",
    "soccer_epl",
    "soccer_uefa_champs_league",
    "soccer_ger_bundesliga",
    "soccer_fra_ligue1",
    "soccer_por_primeira_liga"
]

TELEGRAM_BOT_TOKEN = "8479232675:AAFmJSKywcUACGdwRdRtd5jbWjvwKtE1_cg"
TELEGRAM_CHAT_ID = "5457022732"

ULTIMO_UPDATE_ID = 0  # para não processar mensagens antigas repetidas

# ==========================
# PEGAR JOGOS E ODDS
# ==========================
def pegar_jogos_odds(league):
    url = f"https://api.the-odds-api.com/v4/sports/{league}/odds/"
    params = {"regions":"eu","markets":"h2h","apiKey":API_KEY}
    try:
        res = requests.get(url, params=params, timeout=10)
        if res.status_code != 200:
            print(f"Erro na API ({league}): {res.status_code}")
            return [], {}
        dados = res.json()
    except Exception as e:
        print(f"Erro ao pegar dados da API ({league}): {e}")
        return [], {}

    jogos = []
    odds = {}
    for evento in dados:
        casa = evento.get("home_team")
        fora = evento.get("away_team")
        if not casa or not fora:
            continue
        jogos.append((casa, fora))
        try:
            mercado = evento["bookmakers"][0]["markets"][0]["outcomes"]
            odds[casa] = {"1":mercado[0]["price"], "X":mercado[1]["price"], "2":mercado[2]["price"]}
        except:
            odds[casa] = {"1":1.8,"X":3.2,"2":4.0}
    return jogos, odds

# ==========================
# CALCULAR VALUE BET
# ==========================
def calcular_value_bet(odds, prob_real):
    return {k: prob_real*odd - 1 for k, odd in odds.items()}

# ==========================
# ENVIAR TELEGRAM
# ==========================
def enviar_telegram(msg):
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    data = {"chat_id": TELEGRAM_CHAT_ID, "text": msg}
    try:
        res = requests.post(url, data=data, timeout=10)
        if res.status_code != 200:
            print("Erro ao enviar mensagem:", res.status_code, res.text)
    except Exception as e:
        print("Erro ao enviar mensagem no Telegram:", e)

# ==========================
# FORMA RECENTE SIMPLIFICADA
# ==========================
def forma_recente(time):
    return 10  # placeholder, futuramente pode usar resultados reais

# ==========================
# ANALISAR JOGOS
# ==========================
def analisar_jogos():
    mensagem = f"⚽ Melhores jogos do dia ({datetime.now().strftime('%d/%m/%Y')}):\n\n"
    jogos_enviados = False

    for league in LEAGUES:
        jogos, odds = pegar_jogos_odds(league)
        if not jogos:
            continue
        for casa, fora in jogos:
            pontos_casa = forma_recente(casa)
            pontos_fora = forma_recente(fora)
            prob_casa = 0.52
            odds_time = odds.get(casa, {"1":1.8,"X":3.2,"2":4.0})
            value = calcular_value_bet(odds_time, prob_casa)

            # envia só se houver value positivo
            if max(value.values()) > 0:
                mensagem += f"{casa} x {fora}\n"
                mensagem += f"Forma recente: {casa}={pontos_casa} | {fora}={pontos_fora}\n"
                mensagem += f"Chance vitória {casa}: {prob_casa*100:.0f}%\n"
                mensagem += f"Value Bet: {value}\n\n"
                jogos_enviados = True

    if not jogos_enviados:
        mensagem += "Nenhum jogo com value positivo hoje."
    print(mensagem)
    enviar_telegram(mensagem)
    with open("log_valuebets.txt","w",encoding="utf-8") as f:
        f.write(mensagem)

# ==========================
# CHECAR MENSAGENS TELEGRAM
# ==========================
def checar_mensagens_telegram():
    global ULTIMO_UPDATE_ID
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/getUpdates?timeout=10"
    try:
        res = requests.get(url, timeout=10)
        dados = res.json()
    except:
        return []

    mensagens = []
    for item in dados.get("result", []):
        update_id = item["update_id"]
        if update_id <= ULTIMO_UPDATE_ID:
            continue  # já processado
        ULTIMO_UPDATE_ID = update_id

        if "message" in item and "text" in item["message"]:
            text = item["message"]["text"]
            chat_id = item["message"]["chat"]["id"]
            mensagens.append((text, chat_id))
    return mensagens

# ==========================
# RESPONDER MENSAGENS
# ==========================
def responder_mensagens():
    mensagens = checar_mensagens_telegram()
    for text, chat_id in mensagens:
        if "x" in text.lower():
            times = [t.strip() for t in text.split("x")]
            if len(times) == 2:
                casa, fora = times
                odds_time = {"1":1.8,"X":3.2,"2":4.0}
                prob_casa = 0.52
                value = calcular_value_bet(odds_time, prob_casa)
                pontos_casa = forma_recente(casa)
                pontos_fora = forma_recente(fora)
                msg = f"{casa} x {fora}\nForma recente: {casa}={pontos_casa} | {fora}={pontos_fora}\nChance vitória {casa}: {prob_casa*100:.0f}%\nValue Bet: {value}"
                enviar_telegram(msg)

# ==========================
# LOOP PRINCIPAL 24H
# ==========================
def main():
    while True:
        try:
            analisar_jogos()
            responder_mensagens()
        except Exception as e:
            print("Erro no loop principal:", e)
        time.sleep(60*30)  # 30 minutos

if __name__ == "__main__":
    main()