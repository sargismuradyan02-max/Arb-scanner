import os
from decimal import Decimal
MIN_SPREAD=Decimal(os.getenv("MIN_SPREAD","1.2"))
MAX_SPREAD=Decimal(os.getenv("MAX_SPREAD","3"))
MAX_AGE=15
MAX_STEPS=4
MAX_MINUTES=90
DEPOSITS={"RUB:bank:RU":500000,"USD:cash:Yerevan":5000,"AMD:cash:Yerevan":400000}
ALLOWED_BANKS=set(filter(None,os.getenv("ALLOWED_BANKS","").split(",")))
ALLOWED_CASH_CRYPTO={"WeDo Armenia"}
TELEGRAM_TOKEN=os.getenv("TELEGRAM_TOKEN","")
TELEGRAM_CHAT=os.getenv("TELEGRAM_CHAT","")
MODE=os.getenv("MODE","ALL")
