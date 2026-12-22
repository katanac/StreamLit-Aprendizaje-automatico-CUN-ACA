
import MetaTrader5 as mt5
import pandas as pd

SYMBOL = "XAUUSD"

if not mt5.initialize():
    print("Error MT5:", mt5.last_error())
    raise SystemExit

try:
    info = mt5.symbol_info(SYMBOL)

    if info is None:
        print("Símbolo no encontrado")
        raise SystemExit

    if not info.visible:
        mt5.symbol_select(SYMBOL, True)

    print("SIMBOLO:", info.name)
    print("DIGITOS:", info.digits)
    print("POINT:", info.point)
    print("BID:", info.bid)
    print("ASK:", info.ask)
    print("SPREAD:", info.ask - info.bid)

    rates = mt5.copy_rates_from_pos(
        SYMBOL,
        mt5.TIMEFRAME_M5,
        1,
        10
    )

    if rates is None:
        print("Error al obtener velas:", mt5.last_error())
    else:
        df = pd.DataFrame(rates)
        df["time"] = pd.to_datetime(df["time"], unit="s", utc=True)

        print("\nULTIMAS 10 VELAS M5 CERRADAS")
        print(df[["time", "open", "high", "low", "close", "tick_volume"]])

finally:
    mt5.shutdown()
