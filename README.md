======================================================================
CHECKING AVAILABLE COINS & EXCHANGES
======================================================================


[COINSWITCHX]
----------------------------------------------------------------------
Available pairs: 372
ETH pairs: ['ETH/INR', 'ETHFI/INR']
Sample pairs: ['APT/INR', 'C98/INR', 'CHZ/INR', 'COQ/INR', 'JST/INR', 'MOBILE/INR', 'MOODENG/INR', 'OP/INR', '1MBABYDOGE/INR', 'CELR/INR']

[WAZIRX]
----------------------------------------------------------------------
[2025-11-03 07:58:47,210] ERROR in coinswitch: [ERROR] HTTP 422: {"message":"Exchange or coin not supported"}
Response: {'error': 'HTTP 422: {"message":"Exchange or coin not supported"}'}

[C2C1]
----------------------------------------------------------------------
Available pairs: 390
ETH pairs: ['ETH/BTC', 'ETH/USDT', 'ETH/USDC', 'ETHFI/USDT']
Sample pairs: ['ENJ/USDT', 'NKN/USDT', 'HMSTR/USDT', 'SUI/BTC', 'MAGIC/USDT', 'TURBO/USDT', 'RENDER/USDC', 'SKY/USDT', 'BICO/USDT', 'S/USDT'] 

[C2C2]
----------------------------------------------------------------------
Available pairs: 68
ETH pairs: ['ETH/USDT']
Sample pairs: ['ETH/USDT', 'GIGA/USDT', 'MOG/USDT', 'TOSHI/USDT', 'MYRIA/USDT', 'CKB/USDT', 'LIGHT/USDT', 'REN/USDT', 'GRASS/USDT', 'MYRO/USDT']

======================================================================
================ ENDPOINTS ========================
Base URL             https://coinswitch.co

Header	                Value
-------------------------------------------------
Content-Type	    application/json
X-AUTH-SIGNATURE	Singature that you need to generate at your end
X-AUTH-APIKEY	    API key provided by Coinswitch
-------------------------------------------------
Validate Keys:       GET            /trade/api/v2/validate/keys
Ping:                GET            /trade/api/v2/ping
Create Order:        POST           /trade/api/v2/order
Cancel Order:        DELETE         /trade/api/v2/order
Open Order:          GET            /trade/api/v2/orders
Close Order:         GET            /trade/api/v2/orders
Portfolio:           GET            /trade/api/v2/user/portfolio
Exchange Precision:  POST           /trade/api/v2/exchangePrecision
24hr all pairs:      GET            /trade/api/v2/24hr/all-pairs/ticker
24hr specific pair:  GET            /trade/api/v2/24hr/ticker
Depth:               GET            /trade/api/v2/depth
Trade:               GET            /trade/api/v2/trades

------------------- Crypto Requirements ----------------
pip install cryptography==40.0.2
pip install requests==2.27.1
pip install python-socketio==5.5.1
pip install websocket-client==1.2.3
--------------------------------------------------------