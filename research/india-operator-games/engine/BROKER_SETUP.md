# Broker data: what is used, and how to add a read-only key

*Research, not investment advice. Nothing here places, changes or cancels orders. You keep placing them by hand.*

## Already working, no key needed

`run_evening.py` fetches two public lists once a day (skip with `--offline`):

| List | Source | Replaces this broker-app check |
|---|---|---|
| Zerodha's intraday (MIS) list | `https://api.kite.trade/margins/equity` | "Your broker allows MIS selling on it" (and the leverage) |
| Fyers' F&O symbol master | `https://public.fyers.in/sym_details/NSE_FO.csv` | "No band because it is an F&O stock" |

Still from NSE files: the price band of non-F&O stocks (`sec_list.csv`) and the ASM / GSM / ESM lists.

## Next: a Fyers key for 1-minute candles (Task 3)

Your capital is at Zerodha, but Zerodha charges for historical data, while Fyers' API gives historical candles at no
extra cost. So Fyers is used **for data only**, read-only.

1. Log in at **myapi.fyers.in** (Fyers API dashboard) with your Fyers account. Do this yourself; never share your
   password or OTP.
2. **Create App.** Name: `research-readonly`. Redirect URL: `https://127.0.0.1/`. If it offers permissions, leave
   order placement off.
3. Copy the **App ID** (looks like `ABCD1234-100`) and the **Secret** into
   `research/india-operator-games/.env` (git-ignored):
   ```
   FYERS_APP_ID=ABCD1234-100
   FYERS_SECRET=xxxxxxxxxx
   ```
4. Tell Claude it's done. The data script will print a Fyers login link. You log in in your browser, and Fyers
   sends you to `https://127.0.0.1/?auth_code=…` (the page won't load; that's expected). Paste that address back
   into the terminal. The script turns it into a one-day read token saved in `private/` (git-ignored).

The menu names above are from memory of Fyers' dashboard. If a screen looks different, the three things needed are
the same: App ID, Secret and the redirect URL.
