"""App demo trên máy: mọi phép đọc snapshot thật, cùng `StatMarket` với prod (DEC-14, #371).

Chỉ `deploy/compose.demo.yml` chạy module này. Prod và local chạy `haido_api.main:app`.
"""

from haido_api.main import create_app
from haido_api.routes.market import load_sources

app = create_app(load_sources())
