import time
from datetime import datetime
from config import LEAGUES, TOP_N_BETS, AUTO_SEND_INTERVAL_MINUTES, MIN_VALUE_THRESHOLD
from database import init_db, save_analysis
from odds_api import fetch_all_matches
from analysis import analyze_match, top_daily_bets
from telegram_bot import send_message, handle_user_messages


def build_daily_message(best_bets: list[dict]) -> str:
    if not best_bets:
        return "Hoje não encontrei apostas de valor nas ligas monitoradas."

    text = f"🔥 TOP {len(best_bets)} APOSTAS DO DIA ({datetime.now().strftime('%d/%m/%Y %H:%M')})\n\n"

    for idx, bet in enumerate(best_bets, start=1):
        max_value = max(bet["values"]["home"], bet["values"]["draw"], bet["values"]["away"])
        text += (
            f"{idx}. {bet['home_team']} x {bet['away_team']}\n"
            f"Liga: {bet['league']}\n"
            f"Sugestão: {bet['recommendation']}\n"
            f"Aposta segura: {bet['safe_bet']['market']}\n"
            f"Melhor casa: {bet['safe_bet']['bookmaker']}\n"
            f"Odd: {bet['safe_bet']['odd']}\n"
            f"Value: {round(max_value, 4)}\n\n"
        )

    return text


def run_cycle():
    matches = fetch_all_matches(LEAGUES)
    analyses = []

    for match in matches:
        result = analyze_match(match)
        analyses.append(result)

        max_market = max(
            [
                ("Vitória casa", result["best_odds"]["home"]["odd"], result["probabilities"]["home"], result["values"]["home"]),
                ("Empate", result["best_odds"]["draw"]["odd"], result["probabilities"]["draw"], result["values"]["draw"]),
                ("Vitória fora", result["best_odds"]["away"]["odd"], result["probabilities"]["away"], result["values"]["away"]),
            ],
            key=lambda x: x[3]
        )

        save_analysis(
            league=result["league"],
            home_team=result["home_team"],
            away_team=result["away_team"],
            bookmaker=result["safe_bet"]["bookmaker"],
            market=max_market[0],
            odd=max_market[1],
            probability=max_market[2],
            value=max_market[3],
            recommendation=result["recommendation"],
        )

    filtered = []
    for analysis in analyses:
        if max(analysis["values"]["home"], analysis["values"]["draw"], analysis["values"]["away"]) >= MIN_VALUE_THRESHOLD:
            filtered.append(analysis)

    best_bets = top_daily_bets(filtered, TOP_N_BETS)
    daily_message = build_daily_message(best_bets)
    send_message(daily_message)

    handle_user_messages(matches)


def main():
    init_db()
    print("Bot profissional 2.0 iniciado.")

    while True:
        try:
            run_cycle()
        except Exception as e:
            print("Erro no ciclo principal:", e)

        time.sleep(AUTO_SEND_INTERVAL_MINUTES * 60)


if __name__ == "__main__":
    main()