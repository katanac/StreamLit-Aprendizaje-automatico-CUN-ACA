
import MetaTrader5 as mt5

print("QUANTIX - TEST DE CONEXION MT5")
print("-" * 45)

if not mt5.initialize():
    print("ERROR:", mt5.last_error())
else:
    print("CONEXION MT5: CORRECTA")

    terminal = mt5.terminal_info()
    account = mt5.account_info()

    print("Terminal disponible:", terminal is not None)
    print("Cuenta conectada:", account is not None)

    if account:
        print("Servidor:", account.server)
        print("Moneda:", account.currency)

    symbols = mt5.symbols_get("*XAU*")

    print("\nSIMBOLOS DE ORO DISPONIBLES:")

    if symbols:
        for symbol in symbols:
            print("-", symbol.name)
    else:
        print("No se encontraron símbolos XAU")

    mt5.shutdown()

print("-" * 45)
