# Hotel Booking Engine (MVP)

一个轻量、可运行的酒店预定引擎后端，基于 **FastAPI + SQLite + SQLAlchemy**。

## 功能

- 酒店管理：创建酒店、查询酒店列表
- 房型管理：创建房型、按酒店查询房型
- 可用量查询：按时间区间计算可用库存
- 预定下单：库存校验后创建订单
- 订单取消：取消后库存自动回补（通过状态和重算实现）

## 快速开始

### 1) 安装依赖

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2) 启动服务

```bash
uvicorn app.main:app --reload
```

默认地址：`http://127.0.0.1:8000`  
Swagger 文档：`http://127.0.0.1:8000/docs`
前端演示页面：`http://127.0.0.1:8000/`

## 核心接口示例

### 创建酒店

```bash
curl -X POST http://127.0.0.1:8000/hotels \
  -H "Content-Type: application/json" \
  -d '{"name":"杭州西湖店","city":"Hangzhou"}'
```

### 创建房型

```bash
curl -X POST http://127.0.0.1:8000/room-types \
  -H "Content-Type: application/json" \
  -d '{"hotel_id":1,"name":"Deluxe King","price_per_night":699,"total_rooms":20}'
```

### 查询可用库存

```bash
curl "http://127.0.0.1:8000/availability?room_type_id=1&check_in=2026-04-01&check_out=2026-04-03"
```

### 创建预定

```bash
curl -X POST http://127.0.0.1:8000/bookings \
  -H "Content-Type: application/json" \
  -d '{
    "room_type_id":1,
    "guest_name":"Alice",
    "check_in":"2026-04-01",
    "check_out":"2026-04-03",
    "rooms_booked":2
  }'
```

### 取消预定

```bash
curl -X POST http://127.0.0.1:8000/bookings/1/cancel
```

## 数据模型

- `Hotel`: 酒店
- `RoomType`: 房型（所属酒店、价格、总库存）
- `Booking`: 订单（入住离店日期、预定间数、状态）

库存计算规则：仅统计 `confirmed` 且时间重叠的订单。